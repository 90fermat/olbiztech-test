import csv, re, sqlite3, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DB = DATA / 'top_clients.db'
CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / 'transactions.csv'

# Identify same clients such as "123 - CLIENT_NAME" and "CLIENT_NAME" are treated as one client.
def canonical_client(name: str) -> tuple[str, str]:
    display = (name or '').strip()
    display = re.sub(r'^\s*[^-]+\s+-\s+', '', display).strip()
    display = re.sub(r'\s+', ' ', display)
    return display.casefold(), display


def main():
    if not CSV.exists():
        raise SystemExit(f'CSV not found: {CSV}')
    DATA.mkdir(exist_ok=True)
    if DB.exists(): DB.unlink()
    con = sqlite3.connect(DB)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('PRAGMA synchronous=NORMAL')
    con.execute('''CREATE TABLE transactions (
        id TEXT PRIMARY KEY, client_key TEXT NOT NULL, client_name TEXT NOT NULL,
        amount INTEGER NOT NULL, status TEXT NOT NULL, created_on TEXT NOT NULL,
        service_id TEXT, wallet TEXT, username TEXT
    )''')
    con.execute('CREATE INDEX idx_transactions_date_status ON transactions(status, created_on)')
    con.execute('CREATE INDEX idx_transactions_client ON transactions(client_key)')
    batch=[]; total=0
    with CSV.open('r', encoding='utf-8-sig', newline='') as f:
        reader=csv.DictReader(f, delimiter=';')
        required={'id','username','amount','status','created_on'}
        if not required.issubset(reader.fieldnames or []):
            raise SystemExit(f'Unexpected CSV columns. Required: {sorted(required)}')
        for row in reader:
            key, display=canonical_client(row.get('username',''))
            if not key: continue
            try: amount=int(float(row.get('amount') or 0))
            except ValueError: amount=0
            batch.append((row.get('id',''), key, display, amount, (row.get('status') or '').strip(),
                          (row.get('created_on') or '').strip(), row.get('service_id',''),
                          row.get('wallet',''), row.get('username','')))
            if len(batch)>=5000:
                con.executemany('INSERT OR REPLACE INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',batch)
                total+=len(batch); batch.clear()
    if batch:
        con.executemany('INSERT OR REPLACE INTO transactions VALUES (?,?,?,?,?,?,?,?,?)',batch); total+=len(batch)
    con.commit(); con.execute('PRAGMA optimize'); con.close()
    print(f'Imported {total:,} transactions into {DB}')

if __name__=='__main__': main()
