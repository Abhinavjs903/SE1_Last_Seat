
import csv
import sys
from pathlib import Path

COACH_LETTERS = "ABCDEFGHJK"


def load_trains(data_dir):
    trains = {}

    file_path = Path(data_dir) / "trains.csv"

    with open(file_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            train_id = row["train_id"]
            coach_count = int(row["coaches"])
            seats_per_coach = int(row["seats_per_coach"])

            if coach_count > len(COACH_LETTERS):
                raise ValueError(f"Too many coaches in train {train_id}")

            trains[train_id] = {
                "coaches": list(COACH_LETTERS[:coach_count]),
                "seats_per_coach": seats_per_coach
            }

    return trains


def count_lonely_seats(seat_map, start, size):
    seats_per_coach = len(seat_map)
    end = start + size - 1
    lonely = 0

    # Check the empty seat immediately to the left.
    if start > 0 and seat_map[start - 1] is None:
        if start - 2 < 0 or seat_map[start - 2] is not None:
            lonely += 1

    # Check the empty seat immediately to the right.
    if end < seats_per_coach - 1 and seat_map[end + 1] is None:
        if end + 2 >= seats_per_coach or seat_map[end + 2] is not None:
            lonely += 1

    return lonely


def find_best_block(train_seats, size):
    best_block = None
    best_score = None

    seats_per_coach = len(next(iter(train_seats.values())))

    for coach_index, (coach, seat_map) in enumerate(train_seats.items()):

        # Check every possible starting position.
        for start in range(seats_per_coach - size + 1):
            end = start + size

            # A block is valid only if every seat is empty.
            if any(seat_map[start:end]):
                continue

            lonely = count_lonely_seats(seat_map, start, size)

            centre_distance = abs(
                2 * start + size - seats_per_coach
            )

            # Lower score wins, following the assessment priority.
            score = (
                lonely,
                coach_index,
                centre_distance,
                start
            )

            if best_score is None or score < best_score:
                best_score = score
                best_block = (coach, start)

    return best_block


def seat_party(train_seats, party, seq):
    size = party["size"]

    block = find_best_block(train_seats, size)

    if block is None:
        return False

    coach, start = block
    seat_map = train_seats[coach]

    # Mark all allocated seats with this party's ID.
    for position in range(start, start + size):
        seat_map[position] = party["party_id"]

    party["status"] = "SEATED"
    party["first_seat"] = f"{coach}{start + 1}"
    party["seated_at_seq"] = seq
    party["coach"] = coach
    party["start"] = start

    return True


def release_party(train_seats, party):
    coach = party["coach"]
    start = party["start"]
    size = party["size"]

    seat_map = train_seats[coach]

    # Make the party's seats empty again.
    for position in range(start, start + size):
        seat_map[position] = None


def process_events(data_dir, trains):
    events_path = Path(data_dir) / "counter_queue.csv"

    # Create an empty seat map for every train and coach.
    seat_maps = {}

    for train_id, details in trains.items():
        seat_maps[train_id] = {
            coach: [None] * details["seats_per_coach"]
            for coach in details["coaches"]
        }

    # Each train has its own waiting line.
    waiting_lines = {
        train_id: [] for train_id in trains
    }

    # Stores the final information for every party.
    parties = {}

    with open(events_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        events = sorted(reader, key=lambda row: int(row["seq"]))

    for event in events:
        seq = int(event["seq"])
        train_id = event["train_id"]
        event_type = event["type"]
        party_id = event["party_id"]

        train_seats = seat_maps[train_id]
        waiting_line = waiting_lines[train_id]

        if event_type == "ARRIVE":
            size = int(event["size"])

            party = {
                "party_id": party_id,
                "train_id": train_id,
                "size": size,
                "status": "WAITING",
                "first_seat": "",
                "seated_at_seq": "",
                "coach": None,
                "start": None
            }

            parties[party_id] = party

            # Try to seat the arriving party immediately.
            if not seat_party(train_seats, party, seq):
                waiting_line.append(party_id)

        elif event_type == "LEAVE":
            party = parties.get(party_id)

            # Ignore a leave event for an unknown party.
            if party is None:
                continue

            if party["status"] == "WAITING":
                # A waiting party leaves the queue.
                waiting_line.remove(party_id)
                party["status"] = "LEFT"

            elif party["status"] == "SEATED":
                # Release seats occupied by the leaving party.
                release_party(train_seats, party)
                party["status"] = "LEFT"

                # Only after a seated party leaves, scan the queue.
                # Older parties are checked first, but a party
                # that does not fit does not block younger parties.
                for waiting_party_id in waiting_line[:]:
                    waiting_party = parties[waiting_party_id]

                    if seat_party(train_seats, waiting_party, seq):
                        waiting_line.remove(waiting_party_id)

    return parties


def write_output(parties, output_dir):
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / "part3_seating.csv"

    fieldnames = [
        "party_id",
        "status",
        "first_seat",
        "seated_at_seq"
    ]

    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)

        writer.writeheader()

        for party in parties.values():
            writer.writerow({
                "party_id": party["party_id"],
                "status": party["status"],
                "first_seat": party["first_seat"],
                "seated_at_seq": party["seated_at_seq"]
            })


def main():
    if len(sys.argv) != 3:
        print("Usage: python part3.py DATA_DIR OUTPUT_DIR")
        sys.exit(1)

    data_dir = sys.argv[1]
    output_dir = sys.argv[2]

    trains = load_trains(data_dir)

    parties = process_events(data_dir, trains)

    write_output(parties, output_dir)

    print(f"Part 3 completed. Output written to {output_dir}")


if __name__ == "__main__":
    main()
