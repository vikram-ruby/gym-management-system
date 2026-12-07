
import sqlite3
from pathlib import Path

# Connect to the Gym database
DB_PATH = Path(__file__).parent / "gym.db"

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

# Read and execute the SQL schema
schema_path = Path(__file__).parent / "schema.sql"

with open(schema_path, "r") as file:
    conn.executescript(file.read())

conn.commit()
conn.close()

print("Gym database created successfully!")
print("All 4 tables are ready.")
