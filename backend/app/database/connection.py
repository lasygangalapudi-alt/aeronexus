"""Unified async database layer for AeroNexus.

Uses real MongoDB via Motor (`AsyncIOMotorClient`) when MONGODB_URI is reachable.
If MongoDB is unreachable in local development, transparently falls back to a
persisted async JSON-backed collection store that implements the same subset of
MongoDB operations (`find`, `find_one`, `insert_one`, `update_one`, `delete_one`,
`count_documents`, `delete_many`, `insert_many`) and exposes `db_mode` so the UI
can clearly inform operators which backend is active.
"""
from __future__ import annotations

import asyncio
import copy
import json
import logging
import uuid
from pathlib import Path
from typing import Any, Optional

from app.config import settings
from app.models import ALL_COLLECTIONS

logger = logging.getLogger("aeronexus.db")


def _match_condition(val: Any, cond: Any) -> bool:
    if isinstance(cond, dict):
        for op, target in cond.items():
            if op == "$eq" and val != target:
                return False
            elif op == "$ne" and val == target:
                return False
            elif op == "$in" and val not in target:
                return False
            elif op == "$nin" and val in target:
                return False
            elif op == "$gte" and (val is None or val < target):
                return False
            elif op == "$lte" and (val is None or val > target):
                return False
            elif op == "$gt" and (val is None or val <= target):
                return False
            elif op == "$lt" and (val is None or val >= target):
                return False
            elif op == "$regex":
                if val is None:
                    return False
                if target.lower() not in str(val).lower():
                    return False
            elif op == "$options":
                continue
        return True
    return val == cond


def _matches(doc: dict[str, Any], query: Optional[dict[str, Any]]) -> bool:
    if not query:
        return True
    for k, v in query.items():
        if k == "$or":
            if not any(_matches(doc, sub) for sub in v):
                return False
            continue
        if k == "$and":
            if not all(_matches(doc, sub) for sub in v):
                return False
            continue
        if "." in k:
            cur: Any = doc
            for part in k.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    cur = None
                    break
            if not _match_condition(cur, v):
                return False
        else:
            if not _match_condition(doc.get(k), v):
                return False
    return True


def _apply_update(doc: dict[str, Any], update: dict[str, Any]) -> dict[str, Any]:
    if "$set" in update:
        for k, v in update["$set"].items():
            doc[k] = copy.deepcopy(v)
    if "$unset" in update:
        for k in update["$unset"].keys():
            doc.pop(k, None)
    if "$inc" in update:
        for k, v in update["$inc"].items():
            doc[k] = (doc.get(k) or 0) + v
    if "$push" in update:
        for k, v in update["$push"].items():
            arr = doc.setdefault(k, [])
            if isinstance(arr, list):
                arr.append(copy.deepcopy(v))
    return doc


class _LocalCursor:
    def __init__(self, docs: list[dict[str, Any]]):
        self._docs = docs
        self._sort_key: Optional[str] = None
        self._sort_dir: int = 1
        self._limit: Optional[int] = None

    def sort(self, key_or_list: Any, direction: int = 1) -> "_LocalCursor":
        if isinstance(key_or_list, list) and key_or_list:
            self._sort_key, self._sort_dir = key_or_list[0]
        elif isinstance(key_or_list, str):
            self._sort_key = key_or_list
            self._sort_dir = direction
        return self

    def limit(self, n: int) -> "_LocalCursor":
        self._limit = n
        return self

    async def to_list(self, length: Optional[int] = None) -> list[dict[str, Any]]:
        out = [copy.deepcopy(d) for d in self._docs]
        if self._sort_key:
            out.sort(
                key=lambda d: (d.get(self._sort_key) is None, str(d.get(self._sort_key, ""))),
                reverse=(self._sort_dir < 0),
            )
        lim = self._limit if self._limit is not None else length
        if lim is not None and lim > 0:
            out = out[:lim]
        return out


class _InsertResult:
    def __init__(self, inserted_id: str):
        self.inserted_id = inserted_id


class _UpdateResult:
    def __init__(self, matched_count: int, modified_count: int):
        self.matched_count = matched_count
        self.modified_count = modified_count


class _DeleteResult:
    def __init__(self, deleted_count: int):
        self.deleted_count = deleted_count


class LocalCollection:
    def __init__(self, name: str, store: "LocalDatabase"):
        self.name = name
        self._store = store

    def _rows(self) -> list[dict[str, Any]]:
        return self._store._data.setdefault(self.name, [])

    def find(self, query: Optional[dict[str, Any]] = None, projection: Any = None) -> _LocalCursor:
        matched = [d for d in self._rows() if _matches(d, query)]
        return _LocalCursor(matched)

    async def find_one(self, query: Optional[dict[str, Any]] = None, projection: Any = None) -> Optional[dict[str, Any]]:
        for d in self._rows():
            if _matches(d, query):
                return copy.deepcopy(d)
        return None

    async def insert_one(self, doc: dict[str, Any]) -> _InsertResult:
        item = copy.deepcopy(doc)
        item.setdefault("_id", item.get("id") or str(uuid.uuid4()))
        item.setdefault("id", item["_id"])
        self._rows().append(item)
        await self._store.persist()
        return _InsertResult(item["_id"])

    async def insert_many(self, docs: list[dict[str, Any]]) -> list[str]:
        ids = []
        for doc in docs:
            item = copy.deepcopy(doc)
            item.setdefault("_id", item.get("id") or str(uuid.uuid4()))
            item.setdefault("id", item["_id"])
            self._rows().append(item)
            ids.append(item["_id"])
        await self._store.persist()
        return ids

    async def update_one(self, query: dict[str, Any], update: dict[str, Any], upsert: bool = False) -> _UpdateResult:
        rows = self._rows()
        for d in rows:
            if _matches(d, query):
                _apply_update(d, update)
                await self._store.persist()
                return _UpdateResult(1, 1)
        if upsert:
            new_doc = {k: v for k, v in query.items() if not k.startswith("$")}
            _apply_update(new_doc, update)
            new_doc.setdefault("_id", new_doc.get("id") or str(uuid.uuid4()))
            new_doc.setdefault("id", new_doc["_id"])
            rows.append(new_doc)
            await self._store.persist()
            return _UpdateResult(0, 1)
        return _UpdateResult(0, 0)

    async def delete_one(self, query: dict[str, Any]) -> _DeleteResult:
        rows = self._rows()
        for idx, d in enumerate(rows):
            if _matches(d, query):
                rows.pop(idx)
                await self._store.persist()
                return _DeleteResult(1)
        return _DeleteResult(0)

    async def delete_many(self, query: Optional[dict[str, Any]] = None) -> _DeleteResult:
        rows = self._rows()
        if not query:
            count = len(rows)
            rows.clear()
            await self._store.persist()
            return _DeleteResult(count)
        kept = [d for d in rows if not _matches(d, query)]
        removed = len(rows) - len(kept)
        self._store._data[self.name] = kept
        await self._store.persist()
        return _DeleteResult(removed)

    async def count_documents(self, query: Optional[dict[str, Any]] = None) -> int:
        if not query:
            return len(self._rows())
        return sum(1 for d in self._rows() if _matches(d, query))

    async def create_index(self, *args: Any, **kwargs: Any) -> None:
        return None


class LocalDatabase:
    def __init__(self, path: Path):
        self.path = path
        self._data: dict[str, list[dict[str, Any]]] = {c: [] for c in ALL_COLLECTIONS}
        self._lock = asyncio.Lock()
        self._load()

    def _load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    for col in ALL_COLLECTIONS:
                        self._data[col] = raw.get(col, [])
            except Exception as exc:
                logger.warning("Failed to load local DB snapshot: %s", exc)

    async def persist(self) -> None:
        async with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            serialized = json.dumps(self._data, indent=2, default=str)
            tmp = self.path.with_suffix(".tmp")
            for attempt in range(4):
                try:
                    tmp.write_text(serialized, encoding="utf-8")
                    tmp.replace(self.path)
                    return
                except PermissionError:
                    await asyncio.sleep(0.05 * (attempt + 1))
            # Final fallback for OneDrive-synced folders where atomic replace may lock
            try:
                self.path.write_text(serialized, encoding="utf-8")
                if tmp.exists():
                    tmp.unlink(missing_ok=True)
            except Exception as exc:
                logger.warning("Local DB persist deferred (%s); data retained in memory.", exc)

    def __getitem__(self, name: str) -> LocalCollection:
        return LocalCollection(name, self)


class DatabaseManager:
    def __init__(self) -> None:
        self.client: Any = None
        self.db: Any = None
        self.mode: str = "uninitialized"
        self.uri_display: str = settings.mongodb_uri

    async def connect(self) -> None:
        # Attempt real MongoDB connection via Motor first
        try:
            from motor.motor_asyncio import AsyncIOMotorClient

            client = AsyncIOMotorClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=1500,
                connectTimeoutMS=1500,
            )
            await client.admin.command("ping")
            self.client = client
            self.db = client[settings.mongodb_db_name]
            self.mode = "mongodb"
            logger.info("Connected to MongoDB at %s (%s)", settings.mongodb_uri, settings.mongodb_db_name)
            await self._ensure_indexes()
            return
        except Exception as exc:
            logger.warning(
                "MongoDB unreachable (%s). Using persisted local JSON fallback at %s",
                exc.__class__.__name__,
                settings.fallback_db_path,
            )

        self.client = None
        self.db = LocalDatabase(settings.fallback_db_path)
        self.mode = "local_fallback"

    async def _ensure_indexes(self) -> None:
        try:
            await self.db["flights"].create_index("flight_number", unique=True)
            await self.db["gates"].create_index("gate_number", unique=True)
            await self.db["crew_members"].create_index("crew_id", unique=True)
            await self.db["baggage_records"].create_index("baggage_id", unique=True)
            await self.db["users"].create_index("email", unique=True)
            await self.db["disruptions"].create_index("id", unique=True)
            await self.db["recovery_plans"].create_index("id", unique=True)
            await self.db["audit_logs"].create_index("timestamp")
        except Exception as exc:
            logger.warning("Index creation warning: %s", exc)

    def collection(self, name: str) -> Any:
        if self.db is None:
            raise RuntimeError("Database not initialized")
        return self.db[name]

    async def close(self) -> None:
        if self.client is not None:
            self.client.close()


db_manager = DatabaseManager()


def clean_doc(doc: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
    if doc is None:
        return None
    out = dict(doc)
    if "_id" in out:
        out["id"] = str(out.get("id") or out["_id"])
        out["_id"] = str(out["_id"])
    return out


def clean_docs(docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [clean_doc(d) for d in docs if d is not None]  # type: ignore[misc]
