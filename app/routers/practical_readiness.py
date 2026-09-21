"""M19A/M19C/M19D API: Unified Practical DBA Readiness + Personalized Next
Action Engine. Read-only — doesn't write to any table."""

from fastapi import APIRouter

from app.db.connection import get_connection
from app.services import practical_readiness

router = APIRouter(prefix="/api/practical-readiness", tags=["practical-readiness"])


@router.get("")
def get_practical_readiness():
    conn = get_connection()
    try:
        report = practical_readiness.compute_practical_readiness(conn)
    finally:
        conn.close()
    report["recommendations"] = practical_readiness.build_recommendations(report)
    return report
