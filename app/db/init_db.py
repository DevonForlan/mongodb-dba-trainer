"""建立 database/trainer.db，依 database/schema.sql 定義資料表。

執行：python -m app.db.init_db
"""

from pathlib import Path

from app.db.connection import DB_PATH, get_connection

SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent / "database" / "schema.sql"


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn = get_connection()
    try:
        conn.executescript(schema_sql)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"資料庫已初始化：{DB_PATH}")
