
from sqlalchemy import text
from db import engine

with engine.connect() as conn:

    tables = conn.execute(text("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """))

    print("DATABASE TABLES")
    print("=" * 40)

    for row in tables:
        print(row[0])

    triggers = conn.execute(text("""
        SELECT DISTINCT trigger_name, event_object_table
        FROM information_schema.triggers
        WHERE trigger_schema = 'public'
        ORDER BY trigger_name;
    """))

    print("\nDATABASE TRIGGERS")
    print("=" * 40)

    for row in triggers:
        print(f"{row[0]} -> {row[1]}")
