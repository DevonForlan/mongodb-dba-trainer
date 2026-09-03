"""M19A/M19C/M19D API：Unified Practical DBA Readiness + Personalized Next
Action Engine。純讀取既有資料，不寫入任何資料表。"""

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
