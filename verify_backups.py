import sqlite3
from pathlib import Path

backups = [
    'D:/ClicheControl_Backups/daily/cliche_next_daily_20261215_201625.db',
    'D:/ClicheControl_Backups/weekly/cliche_next_weekly_20261215_201629.db',
    'D:/ClicheControl_Backups/pre-migration/cliche_next_pre-migration_20261215_201632.db',
]

for b in backups:
    p = Path(b)
    print(f'=== {p.name} ===')
    print(f'Size: {p.stat().st_size:,} bytes')
    print(f'Exists: {p.exists()}')
    
    conn = sqlite3.connect(str(p), timeout=10)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        fk = conn.execute("PRAGMA foreign_key_check").fetchall()
        tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        print(f'Integrity: {integrity}')
        print(f'FK violations: {len(fk)}')
        print(f'Tables: {len(tables)}')
        
        for t in ['cliches', 'items', 'movements', 'folders']:
            try:
                count = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                print(f'  {t}: {count:,} rows')
            except:
                pass
    finally:
        conn.close()
    print()

# Verify they're independent (different inodes/timestamps)
import os
for b in backups:
    st = os.stat(b)
    print(f'{Path(b).name}: inode={st.st_ino}, mtime={st.st_mtime}')