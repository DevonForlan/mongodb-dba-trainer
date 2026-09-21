"""M15 Certification Readiness API. A single summary endpoint —
`app/services/readiness.py` already packs domain/objective detail into one
response, so there's no need to split this into several small APIs.
Read-only: only queries, never writes any learning data.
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
