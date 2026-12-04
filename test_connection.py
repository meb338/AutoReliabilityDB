from sqlalchemy import text
from db import engine

with engine.connect() as conn:
    version = conn.execute(
        text("SELECT version();")
    ).scalar()

    database = conn.execute(
        text("SELECT current_database();")
    ).scalar()

    print("Database connection successful!")
    print(f"Database: {database}")
    print(f"Version: {version}")