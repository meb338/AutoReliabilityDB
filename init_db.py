
from pathlib import Path
from db import engine

BASE_DIR = Path(__file__).resolve().parent

sql_files = [
    BASE_DIR / "database" / "schema.sql",
    BASE_DIR / "database" / "triggers.sql",
]

connection = engine.raw_connection()

try:
    with connection.cursor() as cursor:
        for sql_file in sql_files:
            print(f"Executing {sql_file.name}...")

            sql = sql_file.read_text(encoding="utf-8")
            cursor.execute(sql)

            print(f"Successfully executed {sql_file.name}")

    connection.commit()
    print("\nDatabase initialized successfully!")

except Exception as e:
    connection.rollback()
    print(f"\nInitialization failed: {e}")
    raise

finally:
    connection.close()
