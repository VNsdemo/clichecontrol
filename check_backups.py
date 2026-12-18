import sqlite3
import os

backups = [
    'backups/admin-recovery-20261214-105031.db',
    'backups/cliche_next.pre-counter-update-20261211-113558.db',
    'backups/cliche_next.pre-schema-20261211-134520-299295.db',
    'backups/cliche_next.pre-schema-20261214-140414-514290.db',
    'backups/cliche_next.pre-sequence-fix-20261211-112417.db',
    'backups/pre-op-column-20261211-101141/cliche_next.db',
]

for b in backups:
    try:
        conn = sqlite3.connect(b)
        cursor = conn.cursor()
        cursor.execute('PRAGMA integrity_check')
        result = cursor.fetchone()[0]
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = len(cursor.fetchall())
        conn.close()
        size = os.path.getsize(b)
        print(f'{b}: {size} bytes | tables: {tables} | integrity: {result}')
    except Exception as e:
        print(f'{b}: ERROR - {e}')