
import csv
import sys
from pathlib import Path


COACH_LETTERS = "ABCDEFGHJK"


def load_trains(data_dir):
    trains = {}

    with open(data_dir / "trains.csv", "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            train_id = row["train_id"]
            coaches_count = int(row["coaches"])
            seats_per_coach = int(row["seats_per_coach"])

            trains[train_id] = {
                "coaches": COACH_LETTERS[:coaches_count],
                "seats_per_coach": seats_per_coach
            }

    return trains


def validate_request(request, trains):
    action = request["action"].strip()
    user_id = request["user_id"].strip()
    train_id = request["train_id"].strip()
    seats_text = request["seats"].strip()
    ref_request_id = request["ref_request_id"].strip()

    # Check 1: Validate action
    if action not in ("HOLD", "CONFIRM", "CANCEL"):
        return "BAD_ACTION"

    # Check 2: Validate required fields
    if not user_id or not train_id:
        return "MISSING_FIELD"

    if action == "HOLD" and not seats_text:
        return "MISSING_FIELD"

    if action in ("CONFIRM", "CANCEL") and not ref_request_id:
        return "MISSING_FIELD"

    # Check 3: Validate train
    if train_id not in trains:
        return "UNKNOWN_TRAIN"

    # HOLD requests need seat validation
    if action == "HOLD":
        seats = [seat.strip() for seat in seats_text.split("|")]

        # Check 4: Validate quantity and duplicate seats
        if len(seats) > 6 or len(set(seats)) != len(seats):
            return "BAD_QUANTITY"

        # Check 5: Validate individual seats
        train = trains[train_id]

        for seat in seats:
            if len(seat) < 2:
                return "BAD_SEAT"

            coach = seat[0]
            seat_number_text = seat[1:]

            if coach not in train["coaches"] or not seat_number_text.isdigit():
                return "BAD_SEAT"

            seat_number = int(seat_number_text)

            if not 1 <= seat_number <= train["seats_per_coach"]:
                return "BAD_SEAT"

    return "OK"


def main():
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("kit/data")
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("out")

    trains = load_trains(data_dir)
    seen_requests = set()
    results = []

    with open(data_dir / "requests.csv", "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for request in reader:
            request_id = request["request_id"]

            # Ignore retries: only the first request ID counts
            if request_id in seen_requests:
                continue

            seen_requests.add(request_id)

            check = validate_request(request, trains)

            results.append({
                "request_id": request_id,
                "check": check
            })

    out_dir.mkdir(parents=True, exist_ok=True)

    with open(out_dir / "part1_checks.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["request_id", "check"])
        writer.writeheader()
        writer.writerows(results)

    print(f"Part 1 complete: {len(results)} requests checked.")
    print(f"Output: {out_dir / 'part1_checks.csv'}")


if __name__ == "__main__":
    main()
