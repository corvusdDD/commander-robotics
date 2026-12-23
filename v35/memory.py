import sqlite3
from datetime import datetime
from pathlib import Path


# Database location
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "commander_memory.db"


def initialize_database():

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS missions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT NOT NULL,
            status TEXT NOT NULL,
            result TEXT,
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


def save_mission(task, status, result):

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO missions
        (task, status, result, created_at)
        VALUES (?, ?, ?, ?)
    """, (
        task,
        status,
        result,
        datetime.now().isoformat(timespec="seconds")
    ))

    connection.commit()

    mission_id = cursor.lastrowid

    connection.close()

    return mission_id


def get_recent_missions(limit=10):

    if not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100.")

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, task, status, result, created_at
        FROM missions
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    records = cursor.fetchall()

    connection.close()

    return records

def get_mission_by_id(mission_id):
    if not isinstance(mission_id, int) or mission_id < 1:
        raise ValueError("mission_id must be a positive integer.")

    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, task, status, result, created_at
        FROM missions
        WHERE id = ?
    """, (mission_id,))

    record = cursor.fetchone()
    connection.close()

    return record
if __name__ == "__main__":

    initialize_database()

    print("================================")
    print("COMMANDER MISSION MEMORY")
    print("================================")

    mission_id = save_mission(
        "Test industrial robot task",
        "success",
        "Memory system test completed."
    )

    print("\nSaved mission ID:", mission_id)

    print("\nRecent mission history:")

    for mission in get_recent_missions():

        print("\nID:", mission[0])
        print("Task:", mission[1])
        print("Status:", mission[2])
        print("Result:", mission[3])
        print("Created:", mission[4])

    print("\nMEMORY TEST COMPLETE")