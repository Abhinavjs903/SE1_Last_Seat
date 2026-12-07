
import csv
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

SCRIPT = Path(__file__).with_name("part3.py").resolve()

# (number of trains, parties arriving per train)
WORKLOADS = [
    (5, 4000),
    (10, 2000),
    (20, 1000),
    (40, 500),
]

REPEATS = 3


def create_dataset(folder, train_count, parties_per_train):
    data = folder / "data"
    output = folder / "out"
    data.mkdir()
    output.mkdir()

    with (data / "trains.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f)
        writer.writerow(["train_id", "coaches", "seats_per_coach"])

        for t in range(train_count):
            writer.writerow([f"TN{t:04}", 10, 10])

    with (data / "counter_queue.csv").open(
        "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.writer(f)
        writer.writerow(["seq", "train_id", "type", "party_id", "size"])

        seq = 0
        for t in range(train_count):
            train_id = f"TN{t:04}"

            for p in range(parties_per_train):
                seq += 1
                writer.writerow([
                    seq,
                    train_id,
                    "ARRIVE",
                    f"{train_id}-P{p:06}",
                    1,
                ])

    return data, output


def benchmark(train_count, parties_per_train):
    timings = []

    with tempfile.TemporaryDirectory(prefix="part3_benchmark_") as temp:
        folder = Path(temp)

        for _ in range(REPEATS):
            data, output = create_dataset(
                folder, train_count, parties_per_train
            )

            start = time.perf_counter()

            subprocess.run(
                [sys.executable, str(SCRIPT), str(data), str(output)],
                check=True,
                stdout=subprocess.DEVNULL,
            )

            timings.append(time.perf_counter() - start)

            # Each repetition needs fresh input/output directories.
            import shutil
            shutil.rmtree(data)
            shutil.rmtree(output)

    return statistics.median(timings)


print("PART 3 SYNTHETIC PERFORMANCE BENCHMARK")
print("-" * 65)
print(f"{'Trains':>8} {'Parties/train':>15} {'Total parties':>15} {'Median sec':>12}")

for trains, parties in WORKLOADS:
    elapsed = benchmark(trains, parties)
    total = trains * parties

    print(
        f"{trains:>8} {parties:>15} {total:>15} {elapsed:>12.4f}"
    )

print("-" * 65)
print("Median of", REPEATS, "runs. Includes Python startup and CSV I/O.")
