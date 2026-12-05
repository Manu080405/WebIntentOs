from sqlalchemy import text
from app.database import engine

tables = ["workflows", "executions", "workflow_steps", "audit_logs"]

with engine.connect() as connection:
    for table in tables:
        count = connection.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar_one()
        print(f"{table}: {count} records")
