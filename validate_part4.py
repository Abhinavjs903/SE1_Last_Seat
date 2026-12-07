
import csv
from pathlib import Path

base = Path("kit/example/input")
plan_file = Path("out_example/part4_plan.csv")

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

trains = {
    row["train_id"]: row
    for row in read_csv(base / "trains.csv")
}

groups = {
    row["group_id"]: row
    for row in read_csv(base / "group_bookings.csv")
}

plan = read_csv(plan_file)

coach_names = ["A", "B", "C", "D", "E", "F", "G", "H", "J", "K"]
occupied = set()
selected = set()
errors = []
total_seats = 0

for row in plan:
    gid = row["group_id"]
    tid = row["train_id"]
    coach = row["coach"]

    if gid not in groups:
        errors.append(f"Unknown group: {gid}")
        continue

    group = groups[gid]
    if gid in selected:
        errors.append(f"Duplicate group: {gid}")
        continue
    selected.add(gid)

    if group["train_id"] != tid:
        errors.append(f"Wrong train for {gid}")
        continue

    if tid not in trains:
        errors.append(f"Unknown train: {tid}")
        continue

    train = trains[tid]
    coach_count = int(train["coaches"])
    seats_per_coach = int(train["seats_per_coach"])
    size = int(group["size"])
    start = int(row["first_seat"])

    valid_coaches = coach_names[:coach_count]

    if coach not in valid_coaches:
        errors.append(f"Invalid coach {coach} for {gid}")
        continue

    if start < 1 or start + size - 1 > seats_per_coach:
        errors.append(f"Invalid seat range for {gid}")
        continue

    for seat in range(start, start + size):
        key = (tid, coach, seat)
        if key in occupied:
            errors.append(f"Overlap at {key}")
        occupied.add(key)

    total_seats += size

capacity = sum(
    int(t["coaches"]) * int(t["seats_per_coach"])
    for t in trains.values()
)

print("Groups placed:", len(selected))
print("Seats allocated:", total_seats)
print("Total capacity:", capacity)
print("Errors:", len(errors))

for error in errors:
    print("ERROR:", error)

if not errors and total_seats == capacity:
    print("PASS: Valid plan reaches absolute seat-capacity maximum.")
else:
    print("CHECK REQUIRED: Plan is not fully validated.")
