from __future__ import annotations
import os, re, sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv('DATABASE_PATH', BASE_DIR / 'data' / 'top_clients.db'))
APP_TIMEZONE = os.getenv('APP_TIMEZONE', 'Africa/Douala')
app = FastAPI(title='Top Clients API', version='1.0.0', description='Ranks clients by successful transaction amount for a selected date range.')
app.mount('/static', StaticFiles(directory=BASE_DIR / 'app' / 'static'), name='static')


def get_db():
    if not DB_PATH.exists():
        raise HTTPException(status_code=503, detail='Database not found. Run: python import_data.py')
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def local_today() -> date:
    try:
        return datetime.now(ZoneInfo(APP_TIMEZONE)).date()
    except Exception:
        return datetime.now().date()


def parse_date(value: str, label: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise HTTPException(status_code=422, detail=f'{label} must use YYYY-MM-DD format')


@app.get('/', response_class=HTMLResponse)
def home():
    return (BASE_DIR / 'app' / 'static' / 'index.html').read_text(encoding='utf-8')


@app.get('/health')
def health():
    conn = get_db()
    try:
        count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
        return {'status': 'ok', 'database': 'connected', 'transactions': count, 'timezone': APP_TIMEZONE}
    finally:
        conn.close()


@app.get('/api/clients/top')
def top_clients(
    start_date: str = Query(..., alias='from', description='Inclusive start date, YYYY-MM-DD'),
    end_date: str = Query(..., alias='to', description='Inclusive end date, YYYY-MM-DD'),
    limit: int = Query(10, ge=1, le=100),
):
    start = parse_date(start_date, 'from')
    end = parse_date(end_date, 'to')
    if start > end:
        raise HTTPException(status_code=422, detail='from must be on or before to')
    # Half-open interval prevents missing transactions with a time component on the end date.
    start_ts = start.isoformat() + ' 00:00:00'
    end_exclusive = (end + timedelta(days=1)).isoformat() + ' 00:00:00'
    conn = get_db()
    try:
        rows = conn.execute('''
            SELECT MIN(client_name) AS client_name,
                   SUM(amount) AS total_amount,
                   COUNT(*) AS transaction_count
            FROM transactions
            WHERE status = 'Success'
              AND created_on >= ? AND created_on < ?
            GROUP BY client_key
            ORDER BY total_amount DESC, transaction_count DESC, client_name COLLATE NOCASE ASC
            LIMIT ?
        ''', (start_ts, end_exclusive, limit)).fetchall()
        total_amount = conn.execute('''
            SELECT COALESCE(SUM(amount), 0) FROM transactions
            WHERE status='Success' AND created_on >= ? AND created_on < ?
        ''', (start_ts, end_exclusive)).fetchone()[0]
        total_count = conn.execute('''
            SELECT COUNT(*) FROM transactions
            WHERE status='Success' AND created_on >= ? AND created_on < ?
        ''', (start_ts, end_exclusive)).fetchone()[0]
        unique_clients = conn.execute('''
            SELECT COUNT(DISTINCT client_key) FROM transactions
            WHERE status='Success' AND created_on >= ? AND created_on < ?
        ''', (start_ts, end_exclusive)).fetchone()[0]
        return {
            'period': {'from': start.isoformat(), 'to': end.isoformat(), 'inclusive': True},
            'metric': 'sum of amount for successful transactions',
            'currency': 'XAF',
            'summary': {'successful_transaction_count': total_count, 'successful_amount': total_amount, 'unique_clients_count': unique_clients},
            'clients': [dict(r) for r in rows],
        }
    finally:
        conn.close()


@app.get('/api/periods')
def periods():
    today = local_today()
    yesterday = today - timedelta(days=1)
    # Rolling previous 7 days and previous 28 days; today is excluded.
    return {
        'today': {'from': today.isoformat(), 'to': today.isoformat()},
        'yesterday': {'from': yesterday.isoformat(), 'to': yesterday.isoformat()},
        'last_week': {'from': (today - timedelta(days=7)).isoformat(), 'to': yesterday.isoformat()},
        'last_28_days': {'from': (today - timedelta(days=28)).isoformat(), 'to': yesterday.isoformat()},
        'today_date': today.isoformat(),
        'timezone': APP_TIMEZONE,
    }
