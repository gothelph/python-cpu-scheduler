"""Compare FCFS, non-preemptive SJF and Round Robin scheduling."""
import argparse
import csv
import heapq
import io
import json
import sys
from collections import deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Job:
    id: str
    arrival: int
    burst: int


def read_jobs(text):
    reader = csv.reader(io.StringIO(text.lstrip("\ufeff")))
    if next(reader, None) != ["id", "arrival", "burst"]:
        raise ValueError("CSV header must be id,arrival,burst")
    jobs = []
    for row in reader:
        if not row:
            continue
        if len(row) != 3:
            raise ValueError("each CSV record needs three fields")
        jobs.append(Job(row[0].strip(), int(row[1]), int(row[2])))
        if len(jobs) > 1000:
            raise ValueError("at most 1000 jobs")
    validate_jobs(jobs)
    return jobs


def validate_jobs(jobs):
    if not 1 <= len(jobs) <= 1000:
        raise ValueError("provide 1..1000 jobs")
    names = set()
    for job in jobs:
        if not job.id or len(job.id) > 64 or job.id in names:
            raise ValueError("job IDs must be unique, nonempty and at most 64 characters")
        if type(job.arrival) is not int or type(job.burst) is not int:
            raise ValueError("arrival and burst must be integers")
        if not 0 <= job.arrival <= 1000000 or not 1 <= job.burst <= 100000:
            raise ValueError("arrival: 0..1000000; burst: 1..100000")
        names.add(job.id)
    if sum(job.burst for job in jobs) > 100000:
        raise ValueError("total burst limit: 100000")


def schedule(jobs, algorithm="rr", quantum=2):
    validate_jobs(jobs)
    if algorithm not in {"fcfs", "sjf", "rr"} or type(quantum) is not int or not 1 <= quantum <= 10000:
        raise ValueError("invalid algorithm or quantum (1..10000)")
    pending = sorted(range(len(jobs)), key=lambda i: (jobs[i].arrival, i))
    ready = [] if algorithm == "sjf" else deque()
    remaining = [job.burst for job in jobs]
    first = [None] * len(jobs)
    finish = [None] * len(jobs)
    timeline = []
    cursor = clock = completed = 0

    def enqueue(now):
        nonlocal cursor
        while cursor < len(pending) and jobs[pending[cursor]].arrival <= now:
            index = pending[cursor]
            if algorithm == "sjf":
                heapq.heappush(ready, (jobs[index].burst, jobs[index].arrival, index))
            else:
                ready.append(index)
            cursor += 1

    while completed < len(jobs):
        if not ready and cursor < len(pending) and clock < jobs[pending[cursor]].arrival:
            next_time = jobs[pending[cursor]].arrival
            timeline.append({"job": None, "start": clock, "end": next_time})
            clock = next_time
        enqueue(clock)
        index = heapq.heappop(ready)[2] if algorithm == "sjf" else ready.popleft()
        duration = min(remaining[index], quantum) if algorithm == "rr" else remaining[index]
        if first[index] is None:
            first[index] = clock
        timeline.append({"job": jobs[index].id, "start": clock, "end": clock + duration})
        clock += duration
        remaining[index] -= duration
        # New arrivals enter the RR queue before the interrupted job is requeued.
        enqueue(clock)
        if remaining[index]:
            ready.append(index)
        else:
            finish[index] = clock
            completed += 1
    metrics = []
    for index, job in enumerate(jobs):
        turnaround = finish[index] - job.arrival
        metrics.append({"id": job.id, "finish": finish[index], "turnaround": turnaround,
                        "waiting": turnaround - job.burst, "response": first[index] - job.arrival})
    return {"algorithm": algorithm, "quantum": quantum if algorithm == "rr" else None,
            "timeline": timeline, "jobs": metrics,
            "average_waiting": sum(row["waiting"] for row in metrics) / len(jobs),
            "average_turnaround": sum(row["turnaround"] for row in metrics) / len(jobs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--algorithm", choices=["rr", "fcfs", "sjf"], default="rr")
    parser.add_argument("--quantum", type=int, default=2)
    args = parser.parse_args()
    try:
        with args.file.open("rb") as source:
            data = source.read(2 * 1024 * 1024 + 1)
        if len(data) > 2 * 1024 * 1024:
            raise ValueError("input exceeds 2 MiB")
        result = schedule(read_jobs(data.decode("utf-8-sig")), args.algorithm, args.quantum)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
