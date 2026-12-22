"""Authentication routes: login, register, current user."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.database.connection import clean_doc, db_manager
from app.models import COL_USERS, utc_now_iso
from app.schemas import LoginRequest, RegisterRequest, TokenResponse
from app.services.audit_service import record_audit
from app.utils.auth import create_access_token, get_current_user, hash_password, public_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest) -> dict:
    email = body.email.strip().lower()
    user = clean_doc(await db_manager.collection(COL_USERS).find_one({"email": email}))
    if not user or not verify_password(body.password, user.get("password_hash", "")):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(user)
    await record_audit(
        event="User Login",
        event_type="auth",
        actor=f"{user['name']} ({user['role']})",
        description=f"Authenticated session started for {user['email']}.",
        status="Success",
        severity="Info",
    )
    return {"access_token": token, "token_type": "bearer", "user": public_user(user)}


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest) -> dict:
    email = body.email.strip().lower()
    existing = await db_manager.collection(COL_USERS).find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    doc = {
        "id": f"usr-{uuid.uuid4().hex[:8]}",
        "email": email,
        "name": body.name.strip(),
        "role": body.role,
        "department": "Airport Operations Control Center",
        "password_hash": hash_password(body.password),
        "created_at": utc_now_iso(),
    }
    await db_manager.collection(COL_USERS).insert_one(doc)
    token = create_access_token(doc)
    await record_audit(
        event="User Registered",
        event_type="auth",
        actor=f"{doc['name']} ({doc['role']})",
        description=f"Created new {doc['role']} account for {doc['email']}.",
        status="Completed",
        severity="Info",
    )
    return {"access_token": token, "token_type": "bearer", "user": public_user(doc)}


@router.get("/me")
async def me(user: dict = Depends(get_current_user)) -> dict:
    return user
