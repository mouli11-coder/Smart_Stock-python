# SmartStock Module 10 – Cloud Database & API

## What this module adds
- FastAPI REST backend with interactive Swagger docs at `/docs`.
- SQLAlchemy database layer.
- Product list/create, sales list, health and summary endpoints.
- Optional one-time starter sync for local SQLite products and sales.
- PostgreSQL support through the `DATABASE_URL` environment variable.

## Important architecture
The Tkinter desktop app continues using its local SQLite database for offline operation. The API is a separate backend process. Do not place the live SQLite database on a shared network folder. Multi-device access requires the API to be deployed securely and connected to PostgreSQL. This starter module does not yet automatically sync every desktop sale to the cloud; that integration is a later step after authentication and conflict handling are designed.

## Step 1 – Install dependencies
Open PowerShell in `SmartStock_Final` and run:

```powershell
python -m pip install -r requirements.txt
```

## Step 2 – Start the API locally (no PostgreSQL installation needed for first test)
The default development database is a separate SQLite file named `smartstock_cloud_demo.db`. It is only a local learning database, not the production cloud database.

```powershell
python -m uvicorn cloud_api.main:app --reload
```

Open `http://127.0.0.1:8000/docs` in your browser. Test `GET /health`, `GET /products`, `POST /products`, `GET /sales`, and `GET /summary`.

## Step 3 – Connect PostgreSQL later
1. Create a PostgreSQL database with a trusted provider or install PostgreSQL locally.
2. Copy `.env.example` to `.env` and set `DATABASE_URL` to the connection string supplied by your provider.
3. Install `python-dotenv` if using a `.env` file, and load it before importing `cloud_api.database` (or set the environment variable in PowerShell before starting the API).
4. Never commit `.env`, passwords, or database credentials to GitHub.
5. Restart the API and confirm `/health` reports `database: connected`.

PowerShell example for the current terminal session (replace placeholders):

```powershell
$env:DATABASE_URL = "postgresql+psycopg://USERNAME:PASSWORD@HOST:5432/DATABASE_NAME"
python -m uvicorn cloud_api.main:app --reload
```

## Optional one-time data copy
After the API points to the intended PostgreSQL database, take a backup and run:

```powershell
python -m cloud_api.sync_local_to_cloud
```

This starter copies products and sales headers only. It does not yet copy sale items, purchase history, suppliers, stock movements, or guarantee ongoing two-way synchronization. Check records before relying on the cloud copy.

## Safety notes
- Keep Module 9 backups before any migration or sync.
- Do not expose this starter API publicly without authentication, HTTPS, access controls, rate limiting, secrets management, and production deployment configuration. Authentication and authorization are planned for Module 11.
- Database schema migrations should be introduced before production changes; this starter uses `create_all` for initial learning.
