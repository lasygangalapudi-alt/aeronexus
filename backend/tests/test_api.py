"""Automated end-to-end verification tests for AeroNexus FastAPI backend."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from app.main import app


def run_tests() -> None:
    with TestClient(app) as client:
        # 1. Health & status
        r = client.get("/")
        assert r.status_code == 200, r.text
        print("[PASS] Health endpoint:", r.json()["db_mode"], "|", r.json()["llm_mode"])

        # 2. Login as Admin
        r = client.post("/api/auth/login", json={"email": "admin@aeronexus.aero", "password": "AeroAdmin@2026"})
        assert r.status_code == 200, r.text
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[PASS] Admin login authenticated")

        r = client.post("/api/settings/reset-demo-data", headers=headers)
        assert r.status_code == 200, r.text
        print("[PASS] Demo dataset reset to AI101 baseline before KPI checks")

        # 3. Dashboard metrics
        r = client.get("/api/dashboard/metrics", headers=headers)
        assert r.status_code == 200, r.text
        kpis = r.json()["kpis"]
        assert kpis["total_flights"] >= 10
        assert kpis["gate_conflicts"] >= 1
        print(f"[PASS] Dashboard KPIs: flights={kpis['total_flights']}, conflicts={kpis['gate_conflicts']}")

        # 4. Hard Crew Safety Constraint Check (CP-209 rest violation must be blocked with 409)
        r = client.post(
            "/api/crew/CP-209/assign",
            headers=headers,
            json={"flight_number": "AI101", "aircraft_type": "B787-8", "projected_flight_hours": 2.5},
        )
        assert r.status_code == 409, f"Expected 409 safety block, got {r.status_code}: {r.text}"
        print("[PASS] Crew safety constraint blocked CP-209 (rest/duty violation)")

        # 5. Hard Gate Compatibility Constraint Check (B787-8 widebody on narrowbody T3-G16 must be blocked)
        r = client.post(
            "/api/gates/T3-G16/assign",
            headers=headers,
            json={
                "flight_number": "AI101",
                "aircraft_type": "B787-8",
                "start_time": "2026-12-21T12:00:00+00:00",
                "end_time": "2026-12-21T13:30:00+00:00",
            },
        )
        assert r.status_code == 409, f"Expected 409 gate block, got {r.status_code}: {r.text}"
        print("[PASS] Gate compatibility constraint blocked B787-8 on narrowbody T3-G16")

        # 6. Run full 7-agent AI101 LangGraph Demo Scenario
        r = client.post("/api/disruptions/demo-ai101", headers=headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert len(data["agents"]) == 7, f"Expected 7 agents, got {len(data['agents'])}"
        plan = data["recovery_plan"]
        assert plan is not None and len(plan["recommendations"]) >= 3
        print(f"[PASS] 7-agent LangGraph AI101 workflow produced plan {plan['id']} ({len(plan['recommendations'])} recs)")

        # 7. Human-in-the-loop gate: execute before approve must fail (400), approve -> execute succeeds
        rec_id = plan["recommendations"][0]["id"]
        r_bad = client.post(
            f"/api/recovery-plans/{plan['id']}/recommendations/{rec_id}/action",
            headers=headers,
            json={"action": "execute"},
        )
        assert r_bad.status_code == 400, f"Expected 400 before approval, got {r_bad.status_code}"
        r_app = client.post(
            f"/api/recovery-plans/{plan['id']}/recommendations/{rec_id}/action",
            headers=headers,
            json={"action": "approve"},
        )
        assert r_app.status_code == 200
        r_exec = client.post(
            f"/api/recovery-plans/{plan['id']}/recommendations/{rec_id}/action",
            headers=headers,
            json={"action": "execute"},
        )
        assert r_exec.status_code == 200
        print("[PASS] Human-in-the-loop approval & execution enforced")

        # 8. PDF export works
        r_pdf = client.get(f"/api/recovery-plans/{plan['id']}/export/pdf", headers=headers)
        assert r_pdf.status_code == 200 and r_pdf.content.startswith(b"%PDF")
        print(f"[PASS] Recovery Plan PDF generated ({len(r_pdf.content)} bytes)")

        # 9. Audit Logs CSV & JSON export
        r_csv = client.get("/api/audit-logs/export/csv", headers=headers)
        assert r_csv.status_code == 200 and "Timestamp" in r_csv.text
        r_aud = client.get("/api/audit-logs", headers=headers)
        assert r_aud.status_code == 200 and r_aud.json()["total"] >= 10
        print(f"[PASS] Audit trail recorded {r_aud.json()['total']} events & CSV export verified")

        # 10. Reset back to clean seeded baseline for user demo
        r_rst = client.post("/api/settings/reset-demo-data", headers=headers)
        assert r_rst.status_code == 200
        print("[PASS] Demo dataset reset cleanly to baseline")

    print("\nALL AERONEXUS END-TO-END CHECKS PASSED!")


if __name__ == "__main__":
    run_tests()
