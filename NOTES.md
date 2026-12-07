
# Engineering Notes — EverDrive Mobility Last Seat

## 1. Solution Overview

The solution is divided into four independent Python modules:

- `part1.py` — validates incoming booking requests and generates request checks.
- `part2.py` — processes timed holds and expirations.
- `part3.py` — processes seating events and manages seat allocation.
- `part4.py` — allocates groups to adjacent seats to maximise seats sold.

The Makefile runs all four modules:

```bash
make run DATA=./data OUT=./out
```

Each module reads the supplied CSV input and writes its corresponding output CSV.

## 2. Architecture

```mermaid
flowchart TD
    A[CSV Input Data] --> B[Makefile]
    B --> C[Part 1: Request Validation]
    B --> D[Part 2: Hold Processing]
    B --> E[Part 3: Seat Allocation]
    B --> F[Part 4: Group Allocation]

    C --> G[Output CSV Files]
    D --> G
    E --> G
    F --> G
```

The current solution is a local, file-based implementation. It does not depend on paid external services.

## 3. Concurrency and Double-Booking Prevention

The production demonstration uses SQLite transactions and a uniqueness constraint on the combination of `train_id` and `seat_id`.

The database prevents two successful holds from being created for the same seat.

The transaction uses `BEGIN IMMEDIATE` so competing writers are serialised before they perform the allocation.

### Concurrent test

The demonstration sends 50 concurrent attempts for the same seat.

Observed result:

- Attempts: 50
- Successful holds: 1
- Duplicate successful holds: 0

This demonstrates that only one competing transaction can successfully reserve the same seat in this local SQLite setup.

It is not a distributed multi-server test. A production deployment would need a shared transactional database or another atomic coordination mechanism used by every application server.

## 4. Server Restart and Hold Persistence

The production demonstration creates 4,000 additional holds, closes the database connections, and reopens the database.

Observed result:

| Check | Active holds | Occupied seats |
|---|---:|---:|
| Before reopening | 4,001 | 4,001 |
| After reopening | 4,001 | 4,001 |

The total includes the one successful concurrent hold and the 4,000 additional holds.

The records survive because they are stored in SQLite rather than only in process memory.

This test demonstrates persistence across connection closure and reopening. It does not simulate a full machine failure, database corruption, or a multi-server restart.

For production, I would use a durable shared database, backups, transaction logging, recovery procedures, and monitoring.

## 5. Part 2: Hold Expiration

The hold-processing implementation uses a minimum heap to track hold expiration times.

Each heap entry contains:

- Expiration time
- Sequence number
- Hold ID

The earliest expiration is processed first.

When a hold is released or otherwise becomes inactive, its heap entry can remain until it reaches the top. The implementation checks the current hold status before expiring it, so stale entries are ignored.

A min-heap provides:

- Insertion: `O(log H)`
- Earliest expiration lookup: `O(1)`
- Removal of the earliest entry: `O(log H)`

Here, `H` represents the number of entries in the heap.

This avoids repeatedly sorting all active holds to find the next expiration.

## 6. Part 3: Data Structures and Complexity

The seating implementation uses:

- Dictionaries for train and coach lookup.
- Seat occupancy lists for tracking individual seats.
- Party and allocation information for managing bookings.
- Event ordering for processing arrivals and departures.
- A waiting queue for parties that cannot immediately be allocated.

### Seat allocation

The `find_best_block` function searches coaches and possible starting positions for a suitable block of seats.

For a train with:

- `C` coaches
- `S` seats per coach

The search examines candidate starting positions in each coach.

Checking whether a candidate block is available uses a slice scan, which takes up to `O(S)` time.

There are up to `O(S)` candidate starting positions per coach.

Therefore, the worst-case block search is:

`O(C × S²)`

The implementation also scans the waiting queue, which can take `O(W)` time, where `W` is the number of waiting parties.

This is the complexity of the current implementation, not an optimised prefix-sum implementation.

### Performance considerations

As the number of coaches and seats increases, candidate block searching becomes more expensive.

Potential future improvements include:

- Maintaining free-seat intervals.
- Using prefix sums or another range-query structure.
- Indexing waiting parties by relevant allocation criteria.
- Avoiding repeated scans when occupancy has not changed.

These are potential optimisations, not features claimed to be implemented in the current solution.

## 7. Part 3: Performance Benchmark

The benchmark script `benchmark_part3.py` generates synthetic train and queue data and measures the execution time of `part3.py`.

The reported times are medians of three runs. They include Python startup and CSV input/output overhead.

### Benchmark A — Increasing total workload

| Trains | Parties per train | Total parties | Median time |
|---:|---:|---:|---:|
| 5 | 100 | 500 | 0.4040 s |
| 10 | 200 | 2,000 | 0.4213 s |
| 20 | 400 | 8,000 | 0.8804 s |

### Benchmark B — Increasing train count

| Trains | Parties per train | Total parties | Median time |
|---:|---:|---:|---:|
| 5 | 100 | 500 | 0.2757 s |
| 10 | 100 | 1,000 | 0.4076 s |
| 20 | 100 | 2,000 | 0.4186 s |
| 40 | 100 | 4,000 | 0.6452 s |

### Benchmark C — Fixed total of 20,000 parties

| Trains | Parties per train | Total parties | Median time |
|---:|---:|---:|---:|
| 5 | 4,000 | 20,000 | 1.2601 s |
| 10 | 2,000 | 20,000 | 1.2775 s |
| 20 | 1,000 | 20,000 | 1.4591 s |
| 40 | 500 | 20,000 | 1.2862 s |

### Benchmark methodology and limitations

The synthetic workloads use 10 coaches per train, 10 seats per coach, and parties of size one. They primarily test arrival and allocation behaviour, including failed allocation attempts after trains become full.

The tests do not cover every possible real-world event distribution, party size, or waiting-queue pattern.

The measurements are local single-process execution times. They do not establish performance at 12,000 trains or 40,000 requests per second.

The original full dataset Part 3 run completed in approximately 479.31 ms, including process startup and CSV I/O.

## 8. Part 4: Group Allocation Strategy

Part 4 aims to maximise the number of seats sold while placing each accepted group together in adjacent seats in one coach.

The implementation uses two approaches:

- Exact backtracking for smaller group sets (up to 22 groups).
- A heuristic allocation strategy for larger group sets.

The exact approach explores possible placements and can find an optimal solution within its supported search range, but its search cost can grow exponentially.

For larger inputs, the heuristic approach uses placement strategies such as first-fit and best-fit to find valid allocations more efficiently.

The heuristic is not guaranteed to find the globally optimal allocation for every unseen dataset.

### Validation results

For the supplied example dataset:

- Groups placed: 22
- Seats allocated: 64
- Total capacity: 64
- Validation errors: 0

For the full supplied dataset:

- Groups accepted: 792
- Seats sold: 3,434

The example validation checks group uniqueness, train assignment, coach validity, seat ranges, and overlapping allocations.

Reaching total seat capacity proves the maximum possible seat count for these supplied datasets. It does not prove that the heuristic is optimal for every possible input or that it maximises the number of groups when multiple plans sell the same number of seats.

## 9. Production Readiness and Scaling

The assessment describes a substantially larger system:

- 12,000 trains
- 5 million people
- Peak load of 40,000 requests per second

The current implementation is a local assessment solution, not a production-ready distributed booking platform.

For a production system, I would consider the following architecture:

```mermaid
flowchart TD
    A[Clients] --> B[Load Balancer]
    B --> C[Application Servers]
    C --> D[Shared Transactional Database]
    C --> E[Queue / Event Processing]
    E --> D
    D --> F[Monitoring and Audit Logs]
    D --> G[Backups and Recovery]
```

### Preventing double booking across servers

All application servers must use the same atomic reservation mechanism.

A database transaction with a unique constraint on the train and seat combination can ensure that only one transaction succeeds.

The losing request should receive a conflict response and retry or select another seat where appropriate.

### Handling server restarts

Reservation state must be stored durably outside individual application processes.

After a restart, application servers should reconstruct the required operational state from persistent records.

For temporary holds, expiration timestamps must also be persisted so that expired holds can be identified after recovery.

### Scaling seat allocation

The current implementation uses coach and seat scans. At much higher scale, I would investigate free-interval indexes, range-query structures, and partitioning by train.

The choice should be validated with realistic workloads before introducing additional complexity.

### Reliability and observability

A production system would also require:

- Database backups and recovery testing.
- Idempotency for retryable booking requests.
- Monitoring of allocation failures and transaction conflicts.
- Structured logs and audit trails.
- Load testing under concurrent traffic.
- Defined hold-expiration and recovery policies.

## 10. Limitations

The current solution has several limitations:

1. It is a local Python and CSV-based implementation.
2. The SQLite demonstration does not establish distributed multi-server behaviour.
3. Part 3 uses slice scanning rather than an indexed range-query structure.
4. Part 4's heuristic fallback is not guaranteed to be globally optimal.
5. Synthetic benchmarks do not prove the assessment's production-scale throughput target.

These limitations are important when interpreting the test results and considering future improvements.
