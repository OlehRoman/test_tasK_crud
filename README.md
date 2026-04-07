# Travel Planner API

FastAPI application for managing travel projects and places with SQLite + SQLAlchemy.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`

Default basic auth credentials:

- Username: `admin`
- Password: `admin`

Override with env vars:

- `TRAVEL_API_USER`
- `TRAVEL_API_PASSWORD`

## Docker

```powershell
docker compose up --build
```

## Postman

Import: `postman/travel-planner.postman_collection.json`
