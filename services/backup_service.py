"""Local SQLite backup and restore helpers for SmartStock."""
from datetime import datetime
from pathlib import Path
import shutil
import sqlite3

from config import DB_PATH, BACKUP_DIR


def _timestamp():
    return datetime.now().strftime('%Y%m%d_%H%M%S')


def create_backup(label='manual'):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    safe_label = ''.join(ch if ch.isalnum() or ch in ('-', '_') else '_' for ch in label)[:24]
    backup_path = BACKUP_DIR / f"smartstock_{safe_label}_{_timestamp()}.db"
    # SQLite's backup API produces a consistent copy, even if the app has just written data.
    with sqlite3.connect(DB_PATH, timeout=20) as source:
        with sqlite3.connect(backup_path) as target:
            source.backup(target)
    if not is_valid_database(backup_path):
        backup_path.unlink(missing_ok=True)
        raise RuntimeError('The backup file failed its SQLite integrity check.')
    return backup_path


def is_valid_database(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        return False
    try:
        with sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro', uri=True) as conn:
            result = conn.execute('PRAGMA integrity_check').fetchone()
            tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        return bool(result and result[0] == 'ok' and any(row[0] == 'products' for row in tables))
    except sqlite3.Error:
        return False


def list_backups():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    return sorted(BACKUP_DIR.glob('smartstock_*.db'), key=lambda p: p.stat().st_mtime, reverse=True)


def restore_backup(backup_path):
    backup_path = Path(backup_path).resolve()
    if not is_valid_database(backup_path):
        raise ValueError('This is not a valid SmartStock database backup.')
    if backup_path == DB_PATH.resolve():
        raise ValueError('Choose a backup file, not the active database.')
    # Keep a recovery copy of the current database before replacing it.
    safety_copy = create_backup('before_restore')
    try:
        with sqlite3.connect(backup_path) as source, sqlite3.connect(DB_PATH) as target:
            source.backup(target)
    except Exception:
        # The safety copy remains available if restore fails.
        raise
    if not is_valid_database(DB_PATH):
        raise RuntimeError(f'Restore verification failed. Your previous data backup is: {safety_copy.name}')
    return safety_copy


def export_database(destination):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH, timeout=20) as source, sqlite3.connect(destination) as target:
        source.backup(target)
    if not is_valid_database(destination):
        destination.unlink(missing_ok=True)
        raise RuntimeError('Export verification failed.')
    return destination
