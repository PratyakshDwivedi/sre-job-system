import psycopg2
import time

conn = psycopg2.connect(
    host="localhost",
    port=5432,
    user="user",
    password="pass",
    database="jobs"
)

cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS test (
    id SERIAL PRIMARY KEY,
    data TEXT
);
""")
conn.commit()

i = 0

print("🔥 Starting load test...")

while True:
    cur.execute("INSERT INTO test (data) VALUES (%s);", (f"data-{i}",))
    conn.commit()

    print(f"Inserted row {i}")
    i += 1

    time.sleep(0.2)