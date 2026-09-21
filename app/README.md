# app/

The FastAPI application itself (M1–M4 implemented, see [`docs/milestones.md`](../docs/milestones.md)).

Actual structure:

```
app/
├── main.py              # FastAPI app entry point, mounts routers and static/
├── db/
│   ├── connection.py     # sqlite3 connection management
│   ├── init_db.py        # creates trainer.db from database/schema.sql
│   └── seed.py           # reads JSON from curriculum/ and questions/ and imports it into database/trainer.db
├── routers/
│   ├── topics.py          # GET /api/domains, /api/topics
│   ├── quiz.py             # POST /api/quiz/start, /answer, /finish
│   └── mistakes.py         # GET /api/mistakes, PATCH /api/mistakes/{id}
└── static/                # frontend HTML/CSS/JS: index.html (quiz), mistakes.html (mistake log)
```

Not yet implemented: `app/routers/questions.py` (a single-question detail API — question data is currently obtained through the quiz flow, so there's no standalone need for it yet), and progress-related APIs (planned after M5).

See [`docs/architecture.md`](../docs/architecture.md) for the architectural rationale.
