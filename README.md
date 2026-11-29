# Finance API

The REST API behind the [Personal Finance app](https://finance-app-eight-beta-54.vercel.app). It serves users, transactions, budgets, savings pots and recurring bills from PostgreSQL.

**Live API:** https://finance-app-backend-tyt3.onrender.com
**Interactive docs (Swagger):** https://finance-app-backend-tyt3.onrender.com/docs

## Tech stack

| Layer | Choice |
| --- | --- |
| Language | Python 3.12+ |
| Framework | [FastAPI](https://fastapi.tiangolo.com/) |
| Server | Uvicorn |
| Database | PostgreSQL, accessed with [psycopg 3](https://www.psycopg.org/psycopg3/) (async connection pool, raw SQL) |
| Validation | Pydantic v2 |
| Package manager | [uv](https://docs.astral.sh/uv/) |
| Hosting | Render (API), Vercel (frontend) |

## Getting started

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A PostgreSQL database, local or hosted

### 1. Install dependencies

```bash
make install        # runs: uv sync
```

### 2. Configure the environment

Create a `.env` file in the project root:

```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

This is the only variable the app needs. Both the API and the migration scripts read it, and the app refuses to start if it's missing.

### 3. Set up the database

```bash
make migration      # applies every unapplied database/*.sql file, in order
make status         # shows the tables, row counts and applied migrations
```

### 4. Run the API

```bash
make dev            # http://localhost:8000, reloads on file changes
PORT=8001 make dev  # use a different port
```

Then open http://localhost:8000/docs to browse and try every endpoint.

## Make commands

| Command | What it does |
| --- | --- |
| `make install` | Install dependencies with `uv sync` |
| `make dev` | Start the API with auto-reload (default port 8000) |
| `make migration` / `make migrate` | Apply new SQL migrations |
| `make status` | Show tables, row counts and applied migrations |
| `make clean` | Delete `__pycache__` folders |

## API overview

All endpoints return JSON. Money values are returned as numbers, not strings.

> **Note:** There is no authentication yet. Endpoints take a `user_id` (in the path or as a `?user_id=` query parameter) to choose whose data to use. Once auth is added, this will come from the JWT instead.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check |
| **Users** | | |
| `GET` | `/users/` | List all users |
| `GET` | `/users/{user_id}` | Get one user, including their balance and avatar |
| **Transactions** | | |
| `GET` | `/transactions?user_id=&limit=` | A user's transactions, newest first. `limit` (1–200) is optional; leave it out to get the full history |
| **Budgets** | | |
| `GET` | `/budgets/{user_id}` | List a user's budgets |
| `POST` | `/budgets?user_id=` | Create a budget (one per category) |
| `PUT` | `/budgets/{budget_id}?user_id=` | Replace a budget |
| `DELETE` | `/budgets/{budget_id}?user_id=` | Delete a budget |
| **Pots** | | |
| `GET` | `/pots?user_id=` | List a user's savings pots |
| `POST` | `/pots?user_id=` | Create an empty pot (names are unique per user) |
| `PUT` | `/pots/{pot_id}?user_id=` | Rename a pot or change its target or theme |
| `DELETE` | `/pots/{pot_id}?user_id=` | Delete a pot and return its money to the balance |
| `POST` | `/pots/{pot_id}/deposit?user_id=` | Move money from the balance into a pot |
| `POST` | `/pots/{pot_id}/withdraw?user_id=` | Move money from a pot back to the balance |
| **Recurring bills** | | |
| `GET` | `/bills?user_id=` | A user's recurring bills, sorted by due day, each with a `paid` flag for the current month |
| **Counterparties** | | |
| `GET` | `/counterparties` | Every person or business that appears in transactions |

### Example request

```bash
curl -X POST "http://localhost:8000/budgets?user_id=2" \
  -H "Content-Type: application/json" \
  -d '{"category": "Groceries", "maximum_spend": 300, "theme": "#277C78"}'
```

### Error responses

| Status | When |
| --- | --- |
| `400` | Not enough money for a deposit or withdrawal |
| `404` | The user, budget or pot doesn't exist, or belongs to someone else |
| `409` | Duplicate: a budget for that category, or a pot with that name, already exists |
| `422` | Invalid input, such as a category that isn't allowed or a non-positive amount |

### Categories

Budgets, transactions and recurring bills share one fixed list of categories:
`Entertainment`, `Bills`, `Groceries`, `Dining Out`, `Transportation`, `Personal Care`, `Education`, `Lifestyle`, `Shopping`, `General`.

## How it works

- **Connection pool:** one async psycopg pool is opened when the app starts and closed when it stops ([api/main.py](api/main.py), [api/database.py](api/database.py)). Every request borrows a connection from it.
- **Raw SQL, no ORM:** each router writes its own parameterised SQL, and Pydantic models ([api/models.py](api/models.py)) define the shape of each response.
- **Database constraints do the validation:** unique, foreign-key and check constraints live in the schema. The routers turn those database errors into `409`, `404` or `422` responses.
- **Money moves are atomic:** deposits, withdrawals and pot deletion update the pot and the user's balance in a single transaction. The balance check is part of the `UPDATE` statement itself, so two quick clicks can't overdraw the account.
- **"Paid" status for bills:** a bill counts as paid if there's a transaction to the same counterparty since the start of the current month.

## Database migrations

Migrations are plain SQL files in [database/](database/), numbered so they run in order (`01_schema.sql`, `02_seed.sql`, …). [scripts/migrate.py](scripts/migrate.py) does the following:

1. Creates a `migration_log` table if it doesn't exist yet.
2. Runs each file that isn't in the log yet, each inside its own transaction.
3. Records the file in the log, so it never runs twice.

If a file fails, its changes are rolled back and the script stops.

**To change the schema,** add a new file with the next number, such as `14_add_something.sql`, then run `make migration`. Don't edit a file that has already been applied: it won't run again.

## Project structure

```
.
├── api/
│   ├── main.py            # App setup: CORS, lifespan (pool open/close), routers
│   ├── database.py        # Async PostgreSQL connection pool
│   ├── models.py          # Pydantic request/response models
│   └── routers/           # One file per resource
│       ├── users.py
│       ├── transactions.py
│       ├── budgets.py
│       ├── pots.py
│       ├── recurring_bills.py
│       └── counterparties.py
├── database/              # Numbered SQL migrations and seed data
├── scripts/
│   ├── migrate.py         # Applies the migrations
│   └── db_status.py       # Prints tables, row counts and applied migrations
├── Makefile
└── pyproject.toml
```

## CORS

Only the local Vite dev server (`http://localhost:5173`) and the deployed frontend are allowed to call the API. To allow another origin, add it to `allow_origins` in [api/main.py](api/main.py).

## Roadmap

- [ ] Authentication (JWT), replacing the `user_id` parameter
- [ ] Automated tests
