# Database migrations

Run from `backend/`.

```powershell
alembic upgrade head
alembic downgrade base
```

The initial migration is idempotent for the foundation table. This allows an existing local database created by earlier development-only startup behavior to be upgraded safely. Future schema changes must be delivered as new migrations. Application startup does not create or alter tables.
