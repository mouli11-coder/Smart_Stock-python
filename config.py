from pathlib import Path
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DB_DIR = DATA / "database"
DB_PATH = DB_DIR / "smartstock.db"
BACKUP_DIR = DATA / "backups"
for folder in (DATA, DB_DIR, DATA / "imports", DATA / "exports", BACKUP_DIR):
    folder.mkdir(parents=True, exist_ok=True)
