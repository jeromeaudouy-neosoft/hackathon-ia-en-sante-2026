# Backend quality bar

Gate: `.venv/bin/ruff check .`, `.venv/bin/ruff format --check .`, `.venv/bin/pytest`
(all run by `bash scripts/check.sh`). Tests use SQLite; no database needed.

### Structure

- New features live in a package per domain (`service/` for the floor plan, admission,
  alerts, events, documents; `risque_chute/` for the model), each with its `APIRouter`,
  Pydantic schemas and plain functions; `main.py` only wires routers, the database and
  the lifespan.
- Route handlers are thin: validate (Pydantic), call a plain function, return a schema.
  Business rules (who gets an alert, which bed is free) live in plain functions testable
  without HTTP.
- Every request body and response has a Pydantic model; no raw `dict` in or out of a
  route. Field names are exposed in camelCase to the frontend through aliases, as in
  `main.py:PatientOut`.

### Data

- No migrations exist: never add a column to an existing table. New data goes in a new
  table (created by `create_all`) or in the episode JSON (`CONTEXTE.md`).
- Changing JSON stored in a column means assigning a new object (copy, modify, assign),
  as `main.py:create_assessment` does; in-place mutation is not persisted.
- `seed_demo` and `POST /api/demo/reset` cover every table.

### Model

- The encoding exists in three places and `scikit-learn` stays at 1.9.1; the choice lists
  in `risque_chute/choix.py` match `frontend/src/lib/choix.ts` (`CONTEXTE.md`, "Règles à
  respecter").

### Quality

- Type hints on every function signature.
- Each route has at least one pytest test for its success path and one for each error
  status it can return.
- Errors are `HTTPException` with a French `detail` message for the user.
- No secrets or URLs with credentials in code; configuration comes from environment
  variables with development defaults, documented in `backend/.env.example`.
- Ruff owns formatting and import order.
