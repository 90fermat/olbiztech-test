# Top Clients — standalone API + dashboard

A self-contained client-ranking application based on the supplied OlbizTech transaction export.

## What it does

- REST API: `GET /api/clients/top?from=YYYY-MM-DD&to=YYYY-MM-DD&limit=10`
- Responsive dashboard with Today, Yesterday, Last week, Last 28 days and custom date ranges.
- Shows ranking, successful transaction value (XAF), transaction count, and period totals.
- Groups client labels such as `CLIENT_NAME` and `123 - CLIENT_NAME` as the same client. 
- Includes a SQLite database created from the supplied transaction CSV, so the application runs without an external database server.

## Data interpretation

`Last week` is implemented as the previous 7 complete days (today excluded). 
`Last 28 days` is the previous 28 complete days (today excluded). 
Both are rolling windows, not the previous calendar week/month. The default timezone is `Africa/Douala` and can be changed with `APP_TIMEZONE` environnement variable.


## Run on Debian / Ubuntu / Linux Mint (not tested yet)

Python 3.10 or newer is required.
Ensure you checkout the code from github https://github.com/90fermat/olbiztech-test.git
Execute this on the root of the project

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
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
Ensure you checkout the code from github https://github.com/90fermat/olbiztech-test.git
Execute this on the root of the project

```powershell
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

