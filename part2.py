
import csv
import sys
from pathlib import Path

from part1 import load_trains, validate_request


def release_seats(hold_id, hold, occupied_seats):
    for seat in hold["seats"]:
        key = (hold["train_id"], seat)

        if occupied_seats.get(key) == hold_id:
            del occupied_seats[key]


def expire_holds(current_time, holds, occupied_seats):
    for hold_id, hold in holds.items():
        if hold["status"] == "HELD":
            age = current_time - hold["created_at"]

            if age >= 300:
                hold["status"] = "EXPIRED"
                release_seats(hold_id, hold, occupied_seats)


def process_requests(data_dir, out_dir):
    trains = load_trains(Path(data_dir))

    holds = {}
    occupied_seats = {}
    seen_requests = set()
    results = []

    requests_path = Path(data_dir) / "requests.csv"

    with open(requests_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for request in reader:
            request_id = request["request_id"]

            if request_id in seen_requests:
                continue

            seen_requests.add(request_id)

            check = validate_request(request, trains)

            if check != "OK":
                continue

            current_time = int(request["time_s"])

            expire_holds(current_time, holds, occupied_seats)

            action = request["action"].strip()
            train_id = request["train_id"].strip()
            user_id = request["user_id"].strip()

            result = ""

            if action == "HOLD":
                seats = [
                    seat.strip()
                    for seat in request["seats"].split("|")
                ]

                seat_keys = [
                    (train_id, seat)
                    for seat in seats
                ]

                if any(key in occupied_seats for key in seat_keys):
                    result = "SEAT_TAKEN"
                else:
                    result = "HELD"

                    holds[request_id] = {
                        "user_id": user_id,
                        "train_id": train_id,
                        "seats": seats,
                        "created_at": current_time,
                        "status": "HELD"
                    }

                    for key in seat_keys:
                        occupied_seats[key] = request_id

            elif action in ("CONFIRM", "CANCEL"):
                ref_id = request["ref_request_id"].strip()
                hold = holds.get(ref_id)

                if hold is None or hold["train_id"] != train_id:
                    result = "NO_SUCH_HOLD"

                elif hold["user_id"] != user_id:
                    result = "NOT_YOURS"

                elif action == "CONFIRM":
                    if hold["status"] == "HELD":
                        hold["status"] = "SOLD"
                        result = "SOLD"

                    elif hold["status"] == "SOLD":
                        result = "ALREADY_SOLD"

                    elif hold["status"] == "EXPIRED":
                        result = "EXPIRED"

                    elif hold["status"] == "CANCELLED":
                        result = "CANCELLED"

                elif action == "CANCEL":
                    if hold["status"] in ("HELD", "SOLD"):
                        release_seats(ref_id, hold, occupied_seats)
                        hold["status"] = "CANCELLED"
                        result = "CANCELLED"

                    elif hold["status"] == "EXPIRED":
                        result = "EXPIRED"

                    elif hold["status"] == "CANCELLED":
                        result = "CANCELLED"

            results.append({
                "request_id": request_id,
                "result": result
            })

    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / "part2_results.csv"

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=["request_id", "result"]
        )

        writer.writeheader()
        writer.writerows(results)


def main():
    if len(sys.argv) != 3:
        print("Usage: python part2.py DATA_DIR OUT_DIR")
        return

    data_dir = sys.argv[1]
    out_dir = sys.argv[2]

    process_requests(data_dir, out_dir)


if __name__ == "__main__":
    main()
