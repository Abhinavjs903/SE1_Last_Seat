"""Local demonstration of atomic seat ownership and durable holds.

This is a correctness/durability demo, not a distributed 40,000-RPS benchmark.
"""
import concurrent.futures
import sqlite3
import tempfile
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS holds (
    hold_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    train_id TEXT NOT NULL,
    status TEXT NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS occupied_seats (
    train_id TEXT NOT NULL,
    seat_id TEXT NOT NULL,
    hold_id TEXT NOT NULL REFERENCES holds(hold_id),
    PRIMARY KEY (train_id, seat_id)
);
"""


def connect(path):
    db = sqlite3.connect(path, timeout=15)
    db.execute("PRAGMA busy_timeout = 15000")
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path):
    db = connect(path)
    db.execute("PRAGMA journal_mode = WAL")
    db.executescript(SCHEMA)
    db.commit()
    db.close()


def attempt_hold(path, hold_id, seat_id, barrier=None):
    if barrier:
        barrier.wait()
    db = connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "INSERT INTO holds VALUES (?, ?, 'TRAIN-1', 'HELD', 9999999999)",
            (hold_id, hold_id),
        )
        db.execute(
            "INSERT INTO occupied_seats VALUES ('TRAIN-1', ?, ?)",
            (seat_id, hold_id),
        )
        db.commit()
        return True
    except sqlite3.IntegrityError:
        db.rollback()
        return False
    finally:
        db.close()


def count_state(path):
    db = connect(path)
    result = (
        db.execute("SELECT COUNT(*) FROM holds WHERE status='HELD'").fetchone()[0],
        db.execute("SELECT COUNT(*) FROM occupied_seats").fetchone()[0],
    )
    db.close()
    return result


def main():
    with tempfile.TemporaryDirectory(prefix="last_seat_demo_") as folder:
        path = Path(folder) / "reservations.sqlite3"
        initialize(path)

        clients = 50
        barrier = threading.Barrier(clients)
        with concurrent.futures.ThreadPoolExecutor(max_workers=clients) as pool:
            jobs = [
                pool.submit(attempt_hold, path, f"RACE-{i}", "A1", barrier)
                for i in range(clients)
            ]
            winners = sum(job.result() for job in jobs)

        print(f"Same-seat attempts: {clients}; successful holds: {winners}")
        assert winners == 1, "Expected exactly one winner for the same seat"

        for i in range(4000):
            assert attempt_hold(path, f"RESTART-{i}", f"B{i + 1}")

        before = count_state(path)
        # All connections are closed between reads: persisted DB is reopened.
        after = count_state(path)
        print(f"Before reopen (active holds, occupied seats): {before}")
        print(f"After reopen  (active holds, occupied seats): {after}")
        assert after == before == (4001, 4001)
        print("PASS: one concurrent winner; 4,000 additional holds persisted.")


if __name__ == "__main__":
    main()
