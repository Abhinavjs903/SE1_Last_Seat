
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


def load_groups(data_dir):
    groups = []

    file_path = Path(data_dir) / "group_bookings.csv"

    with open(file_path, "r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            groups.append({
                "group_id": row["group_id"],
                "train_id": row["train_id"],
                "arrival_order": int(row["arrival_order"]),
                "size": int(row["size"])
            })

    return groups


def create_group_orderings(groups):
    strategies = []

    # Strategy 1: Largest groups first.
    strategies.append(
        sorted(groups, key=lambda g: (-g["size"], g["arrival_order"]))
    )

    # Strategy 2: Smallest groups first.
    strategies.append(
        sorted(groups, key=lambda g: (g["size"], g["arrival_order"]))
    )

    # Strategy 3: Original arrival order.
    strategies.append(
        sorted(groups, key=lambda g: g["arrival_order"])
    )

    # Strategy 4: Largest groups first, reverse arrival order for ties.
    strategies.append(
        sorted(groups, key=lambda g: (-g["size"], -g["arrival_order"]))
    )

    # Strategy 5: Largest groups first, group ID as tie-breaker.
    strategies.append(
        sorted(groups, key=lambda g: (-g["size"], g["group_id"]))
    )

    return strategies


def pack_groups(groups, coach_count, capacity, strategy, mode):
    bins = [[] for _ in range(coach_count)]
    remaining = [capacity] * coach_count

    for group in strategy:
        size = group["size"]

        # A group larger than one coach can never be seated.
        if size <= 0 or size > capacity:
            continue

        possible_bins = [
            i for i in range(coach_count)
            if remaining[i] >= size
        ]

        if not possible_bins:
            continue

        if mode == "best_fit":
            # Choose the coach with the least space left after placement.
            coach_index = min(
                possible_bins,
                key=lambda i: (remaining[i] - size, i)
            )
        else:
            # Choose the first coach with enough free seats.
            coach_index = possible_bins[0]

        bins[coach_index].append(group)
        remaining[coach_index] -= size

    return bins




def optimise_train(groups, train_details):
    coach_count = len(train_details["coaches"])
    capacity = train_details["seats_per_coach"]

    # Ignore groups that cannot fit in any coach.
    valid_groups = [
        group for group in groups
        if 0 < group["size"] <= capacity
    ]

    # For small inputs, search for the best feasible combination.
    if len(valid_groups) <= 22:
        ordered = sorted(
            valid_groups,
            key=lambda g: (-g["size"], g["arrival_order"], g["group_id"])
        )

        best_seats = 0
        best_count = 0
        best_assignment = []
        seen = {}

        def search(index, remaining, selected, seats_sold):
            nonlocal best_seats, best_count, best_assignment

            if (
                seats_sold > best_seats
                or (
                    seats_sold == best_seats
                    and len(selected) > best_count
                )
            ):
                best_seats = seats_sold
                best_count = len(selected)
                best_assignment = selected[:]

            if index == len(ordered):
                return

            # Even accepting every remaining group cannot beat
            # the current best result.
            remaining_total = sum(
                group["size"] for group in ordered[index:]
            )

            if seats_sold + remaining_total < best_seats:
                return

            state = (index, tuple(sorted(remaining, reverse=True)))
            previous_count = seen.get(state)

            if previous_count is not None and previous_count >= len(selected):
                return

            seen[state] = len(selected)

            group = ordered[index]
            size = group["size"]

            # Try placing this group in each feasible coach.
            tried_remaining = set()

            for coach_index in range(coach_count):
                free = remaining[coach_index]

                # Identical remaining capacities are equivalent.
                if free < size or free in tried_remaining:
                    continue

                tried_remaining.add(free)

                next_remaining = remaining[:]
                next_remaining[coach_index] -= size

                selected.append((group, coach_index))

                search(
                    index + 1,
                    next_remaining,
                    selected,
                    seats_sold + size
                )

                selected.pop()

            # Also explore rejecting this group.
            search(index + 1, remaining, selected, seats_sold)

        search(
            0,
            [capacity] * coach_count,
            [],
            0
        )

        bins = [[] for _ in range(coach_count)]

        for group, coach_index in best_assignment:
            bins[coach_index].append(group)

        return bins, best_seats

    # Larger inputs: use the multi-strategy heuristic.
    best_bins = None
    best_seats = -1

    for strategy in create_group_orderings(valid_groups):
        for mode in ("first_fit", "best_fit"):
            bins = pack_groups(
                valid_groups,
                coach_count,
                capacity,
                strategy,
                mode
            )

            seats_sold = sum(
                group["size"]
                for coach_groups in bins
                for group in coach_groups
            )

            if seats_sold > best_seats:
                best_seats = seats_sold
                best_bins = bins

    return best_bins, best_seats


def build_plan(groups, trains):
    groups_by_train = {}

    for group in groups:
        train_id = group["train_id"]

        if train_id not in trains:
            continue

        groups_by_train.setdefault(train_id, []).append(group)

    plan = []

    for train_id, train_groups in groups_by_train.items():
        train_details = trains[train_id]

        bins, seats_sold = optimise_train(
            train_groups,
            train_details
        )

        coaches = train_details["coaches"]

        for coach_index, coach_groups in enumerate(bins):
            first_seat = 1

            for group in coach_groups:
                plan.append({
                    "group_id": group["group_id"],
                    "train_id": train_id,
                    "coach": coaches[coach_index],
                    "first_seat": first_seat
                })

                first_seat += group["size"]

    return plan


def write_output(plan, output_dir):
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    file_path = output_path / "part4_plan.csv"

    fieldnames = [
        "group_id",
        "train_id",
        "coach",
        "first_seat"
    ]

    with open(file_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(plan)


def main():
    if len(sys.argv) != 3:
        print("Usage: python part4.py DATA_DIR OUTPUT_DIR")
        sys.exit(1)

    data_dir = sys.argv[1]
    output_dir = sys.argv[2]

    trains = load_trains(data_dir)
    groups = load_groups(data_dir)

    plan = build_plan(groups, trains)

    write_output(plan, output_dir)

    seats_sold = sum(
        group["size"]
        for group in groups
        if any(
            entry["group_id"] == group["group_id"]
            for entry in plan
        )
    )

    print(f"Part 4 completed. Output written to {output_dir}")
    print(f"Groups accepted: {len(plan)}")
    print(f"Seats sold: {seats_sold}")


if __name__ == "__main__":
    main()
