# Top Clients — standalone API + dashboard

A self-contained client-ranking application based on the supplied OlbizTech transaction export.

## What it does

- REST API: `GET /api/clients/top?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=10`
- Responsive dashboard with Today, Yesterday, Last week, Last 28 days and custom date ranges.
- Shows ranking, successful transaction value (XAF), transaction count, and period totals.
- Groups client labels such as `CLIENT_NAME` and `123 - CLIENT_NAME` as the same client. The prefix before a spaced hyphen (` - `) is treated as a client code; internal hyphens such as `GUY-SAT` are preserved.
- Includes a SQLite database created from the supplied transaction CSV, so the application runs without an external database server.

## Data interpretation

The supplied transactions export contains 163,174 rows. The `username` field is used as the client label, `amount` as transaction value, and `created_on` as transaction date. Only rows whose `status` is exactly `Success` are counted in the ranking and summary; failed, dropped, pending and other statuses are excluded. The period boundaries are inclusive calendar dates. The API filters `created_on` using a half-open timestamp interval internally so all times on the final date are included.

`Last week` is implemented as the previous 7 complete days (today excluded). `Last 28 days` is the previous 28 complete days (today excluded). Both are rolling windows, not the previous calendar week/month. The default timezone is `Africa/Douala` and can be changed with `APP_TIMEZONE`.

The separate `gateway_payer.csv` was supplied but the transaction export already contains the client label and transaction value needed for the requested ranking; it is retained in `data/` for traceability and is not required at runtime.

## Run on Debian / Ubuntu / Linux Mint

Python 3.10 or newer is required.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
unzip top-clients-solution.zip
cd top-clients-solution
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# The included SQLite database is ready to use.
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`. API documentation: `http://localhost:8000/docs`.

If you replace the source CSV, copy it to `data/transactions.csv` and rebuild the database:

```bash
python import_data.py
```

To import a CSV from another path:

```bash
python import_data.py /path/to/transactions.csv
```

## Run on Windows (PowerShell)

Install Python 3.10+ from python.org and ensure Python is on PATH.

```powershell
Expand-Archive .\top-clients-solution.zip -DestinationPath .
cd .\top-clients-solution
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open `http://localhost:8000`. If PowerShell blocks activation, run this once for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Configuration

Environment variables:

- `DATABASE_PATH`: optional path to SQLite database (default `data/top_clients.db`).
- `APP_TIMEZONE`: IANA timezone used for Today/Yesterday presets (default `Africa/Douala`).

Linux example:

```bash
APP_TIMEZONE=Africa/Douala uvicorn app.main:app --host 0.0.0.0 --port 8000
```

PowerShell example:

```powershell
$env:APP_TIMEZONE="Africa/Douala"
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API examples

```http
GET http://localhost:8000/api/clients/top?from=2026-12-01&to=2026-12-10&limit=10
GET http://localhost:8000/api/periods
GET http://localhost:8000/health
```

Response shape:

```json
{
  "period": {"from": "2026-12-01", "to": "2026-12-10", "inclusive": true},
  "metric": "sum of amount for successful transactions",
  "currency": "XAF",
  "summary": {"successful_transaction_count": 123, "successful_amount": 456789},
  "clients": [
    {"client_name": "Example Client", "total_amount": 123456, "transaction_count": 12}
  ]
}
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Postman

Import `postman_collection.json` into Postman. It includes the health check, period presets and top-client endpoint.

## Production note

For a public deployment, place the service behind HTTPS (for example Nginx or Caddy), restrict access as appropriate, and back up `data/top_clients.db`. The included server command is suitable for a standalone evaluation or internal deployment; for higher traffic, run multiple Uvicorn workers behind a reverse proxy.
