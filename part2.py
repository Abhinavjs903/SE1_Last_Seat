import csv
import heapq
import sys
from pathlib import Path

from part1 import load_trains, validate_request


def release_seats(hold_id, hold, occupied_seats):
    for seat in hold["seats"]:
        key = (hold["train_id"], seat)
        if occupied_seats.get(key) == hold_id:
            del occupied_seats[key]


def expire_due_holds(now, expiry_heap, holds, occupied_seats):
    # Heap entries: (expiry timestamp, unique sequence, hold request id).
    while expiry_heap and expiry_heap[0][0] <= now:
        _, _, hold_id = heapq.heappop(expiry_heap)
        hold = holds.get(hold_id)
        # Ignore stale entries for holds already confirmed/cancelled.
        if hold is not None and hold["status"] == "HELD":
            hold["status"] = "EXPIRED"
            release_seats(hold_id, hold, occupied_seats)


def process_requests(data_dir, out_dir):
    data_path = Path(data_dir)
    output_path = Path(out_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    trains = load_trains(data_path)
    holds = {}
    occupied_seats = {}
    expiry_heap = []
    seen_requests = set()
    results = []
    sequence = 0

    with (data_path / "requests.csv").open(
        "r", newline="", encoding="utf-8-sig"
    ) as source:
        for request in csv.DictReader(source):
            request_id = request["request_id"]
            if request_id in seen_requests:
                continue
            seen_requests.add(request_id)

            check = validate_request(request, trains)
            if check != "OK":
                continue

            sequence += 1
            current_time = int(request["time_s"])
            expire_due_holds(current_time, expiry_heap, holds, occupied_seats)

            # Do not strip action: the specification requires an exact value.
            action = request["action"]
            train_id = request["train_id"].strip()
            user_id = request["user_id"].strip()

            if action == "HOLD":
                seats = [seat.strip() for seat in request["seats"].split("|")]
                seat_keys = [(train_id, seat) for seat in seats]
                if any(key in occupied_seats for key in seat_keys):
                    result = "SEAT_TAKEN"
                else:
                    result = "HELD"
                    holds[request_id] = {
                        "user_id": user_id,
                        "train_id": train_id,
                        "seats": seats,
                        "created_at": current_time,
                        "status": "HELD",
                    }
                    for key in seat_keys:
                        occupied_seats[key] = request_id
                    heapq.heappush(
                        expiry_heap, (current_time + 300, sequence, request_id)
                    )

            else:  # CONFIRM or CANCEL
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
                    else:
                        result = "CANCELLED"
                else:  # CANCEL
                    if hold["status"] in ("HELD", "SOLD"):
                        release_seats(ref_id, hold, occupied_seats)
                        hold["status"] = "CANCELLED"
                        result = "CANCELLED"
                    elif hold["status"] == "EXPIRED":
                        result = "EXPIRED"
                    else:
                        result = "CANCELLED"

            results.append({"request_id": request_id, "result": result})

    with (output_path / "part2_results.csv").open(
        "w", newline="", encoding="utf-8"
    ) as destination:
        writer = csv.DictWriter(destination, fieldnames=["request_id", "result"])
        writer.writeheader()
        writer.writerows(results)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python part2.py DATA_DIR OUT_DIR")
    process_requests(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    main()
