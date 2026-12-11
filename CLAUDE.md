# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Planning: a REST API (FastAPI + SQLAlchemy 2) behind an internal web app for team scheduling by **half-day** (who works, where, when) and tracking quotas on events (leave, remote work, training…). School project (Ynov, web services course). Some docs are in French; `doc/planning-api.md` is in English.

## Code comments

- New comments and docstrings are **always in English** (existing French ones are legacy; translate them when touching that code).
- Comment only what is strictly necessary: a non-obvious *why*, a constraint, a workaround. No docstrings or comments that restate the name or the code.

Early stage: the data model is written, the API is mostly designed on paper, but almost nothing is implemented. `main.py` is still the FastAPI hello-world, `routes/planning_route.py` only declares an empty router (not mounted), and `repositories/`, `schemas/`, `services/` are empty placeholder packages. There is no Alembic setup and no `tests/` directory yet (even though `pyproject.toml` configures pytest for `tests/` and ruff excludes `alembic/versions`).

## Commands

Everything Python lives in `server/` and is managed with **uv** (Python 3.13). Run from `server/`:

```bash
uv sync                                   # install deps (incl. dev group: ruff)
uv run fastapi dev src/server/main.py     # dev server on http://localhost:8000
uv run ruff check .                       # lint (E, F, I, UP, B; line length 100)
uv run ruff check --fix . && uv run ruff format .
```

`[tool.uv] package = false` with a `src/` layout means the `server` package is **not installed** in the venv: `import server...` fails unless `src` is on the path. Use `PYTHONPATH=src uv run python ...` for ad-hoc scripts. Quick model sanity check:

```bash
PYTHONPATH=src uv run python -c "import server.models as m; from sqlalchemy.orm import configure_mappers; from sqlalchemy.schema import CreateTable; from sqlalchemy.dialects import postgresql; configure_mappers(); [print(CreateTable(t).compile(dialect=postgresql.dialect())) for t in m.Base.metadata.sorted_tables]"
```

pytest is not a dependency yet; once tests exist under `server/tests/`, add it and run a single test with `uv run pytest tests/test_x.py::test_name`.

## Architecture

### Source of truth

**The SQLAlchemy models in `server/src/server/models/` are the source of truth.** `doc/planning-api.md` derives the API design from them (resource inventory, URI tree, endpoint table, response examples, problem types, open points) and states that when the two disagree, the models win and the doc must be fixed. When changing a model, update `doc/planning-api.md` (and `doc/schema.dbml`, a DBML mirror of the schema). `doc/recap-etapes-1-2.md` and `doc/brainstorming.md` are superseded archives. `server/openapi.yaml` is the formal spec, so far covering only `GET /teams/{id}`.

Intended layering (empty for now): `routes/` (FastAPI routers) → `services/` (business rules) → `repositories/` (DB access), with Pydantic models in `schemas/`.

### Domain model

Hierarchy: **1 organisation → 0..n teams → 0..n projects**. A team with no projects is implicitly its own single project (nothing stored).

- `Employee.role` (`super_admin` / `admin` / `member`) decides which FKs are filled, enforced by DB check `ck_employees_role_scope`: super-admin has no org/team; admin has an org, team optional; member has both.
- A composite FK `(team_id, organisation_id) → teams(id, organisation_id)` guarantees an employee's team belongs to their organisation (hence the extra unique constraint `uq_teams_id_organisation` on teams). `Employee.team_id` has no plain `ForeignKey`; relationships use explicit `primaryjoin`/`foreign_keys`.
- `EventEntry`: one per `(employee_id, date, period)` where period is `morning` / `afternoon`. Entries whose `Event.requires_approval` get a `Validation`; a rejection deletes the entry.
- `Rule`: quota per team, counting `remote_days` or `worked_days` per `month`/`year`, targeting the team, a project, or an employee type (consistency enforced by `ck_rules_target_consistency`). **Exceeding a quota is only a warning, never a block.**
- `Event` types are global (not scoped to an organisation); `SpecialEvent` (on-call, info…) is recorded per whole day in `SpecialEventEntry`, unique per `(employee_id, special_event_id, date)`, cumulative with and independent of the half-day `EventEntry`. Public holidays are computed with `jours-feries-france`, not stored.
- `Invitation`: super-admin invites an org admin; only `token_hash` is stored, 7-day TTL, `effective_status` reports `expired` without a DB write.

See section 7 "Open points" of `doc/planning-api.md` for undecided questions (first super-admin creation, sign-in, global events…).

### Model conventions (`models/base_model.py`)

- Every table uses `UUIDPrimaryKeyMixin`; most also use `TimestampMixin` (`created_at`/`updated_at`).
- Enums are `StrEnum` stored via `str_enum(cls, name)`: non-native VARCHAR(20) with a CHECK constraint, persisting `.value`.
- **PostgreSQL only**: no SQLite portability is kept. PostgreSQL features (regex checks, `timestamptz`) are fine.
- Timestamps are `DateTime(timezone=True)` (`timestamptz`); create them with `utc_now()`, never a naive `datetime.now()`.
- Deletion semantics are deliberate: organisations, teams with employees, and events in use are protected by `ondelete="RESTRICT"` + `passive_deletes="all"` (so the ORM doesn't null the FK); children like projects, rules, entries cascade. Services are expected to check first and map `IntegrityError` to the matching 409/422 problem type.
- Every new model must be imported and listed in `models/__init__.py`. Cross-model type hints go under `TYPE_CHECKING`.

### API conventions (from `doc/planning-api.md`)

- JSON properties in `camelCase`, paths in `kebab-case`, plural nouns, sub-resources at most 2 levels deep; business actions are resources (`/event-entries/{id}/validation`, `/invitations/{id}/acceptance`), never verbs or `PATCH` on a status.
- Errors are RFC 9457 `application/problem+json` with `type` like `/problems/not-found`; the full catalogue of problem types is in section 6 of the doc. Malformed JSON → 400 `malformed-body`, invalid field → 422 `invalid-body`, bad query param → 422 `invalid-filter`.
- Pagination `?page=&pageSize=` (max 100), responses `{items, page, pageSize, totalItems, totalPages}`; sorting `?sort=field` / `?sort=-field`.
- IDs are opaque strings; dates are ISO 8601 (Europe/Paris calendar), timestamps ISO 8601 UTC. Don't expose table columns as-is (e.g. `quota_limit` → `limit`, never `token_hash`).
- Auth via a `session` cookie; 403 `forbidden` when acting outside one's team/organisation/role.
