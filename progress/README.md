# progress/

This is **not** the primary data store — the user's answer history, progress, and mistake log all live in `database/trainer.db` (see [`docs/data-model.md`](../docs/data-model.md)).

This directory holds periodic progress export snapshots or backups (e.g. `2026-08-25-snapshot.json`), which is useful for:

- Moving progress between machines without copying the entire SQLite file
- Keeping historical archives, so important data isn't lost even if the database schema changes later

The export feature is a post-V1 enhancement and hasn't been implemented yet.
