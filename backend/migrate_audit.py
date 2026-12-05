
import sqlite3

connection = sqlite3.connect("webintentos.db")

columns = [
    row[1]
    for row in connection.execute("PRAGMA table_info(audit_logs)")
]

if "execution_id" not in columns:
    connection.execute("""
        ALTER TABLE audit_logs
        ADD COLUMN execution_id INTEGER
        REFERENCES executions(id)
    """)
    print("Added execution_id to audit_logs.")
else:
    print("execution_id already exists. No migration needed.")

connection.commit()
connection.close()
