"""M15 Certification Readiness API。單一 summary endpoint——`app/services/readiness.py`
已經把 domain/objective 明細都放進同一份回應裡，不需要拆成好幾支零碎的 API。
純 read-only：只查詢，不寫入任何學習資料。
"""

from fastapi import APIRouter

from app.db.connection import get_connection
from app.services import readiness

router = APIRouter(prefix="/api/readiness", tags=["readiness"])


@router.get("")
def get_readiness():
    conn = get_connection()
    try:
        return readiness.compute_readiness(conn).to_dict()
    finally:
        conn.close()
