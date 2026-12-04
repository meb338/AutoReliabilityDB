
from pathlib import Path
from db import engine

sql_file = (
    Path(__file__).resolve().parent
    / "database"
    / "indexes.sql"
)

connection = engine.raw_connection()

try:

    with connection.cursor() as cursor:

        cursor.execute(
            sql_file.read_text(encoding="utf-8")
        )

    connection.commit()

    print("Additional indexes created successfully!")

except Exception as e:

    connection.rollback()
    print(f"Index creation failed: {e}")
    raise

finally:

    connection.close()
