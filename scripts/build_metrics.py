#!/usr/bin/env python3
"""Collect per-stage timings and summarize downloaded build artifacts."""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time


def results_dir():
    return Path(os.environ["BENCH_RESULTS_DIR"])


def append_stage(stage, seconds, outcome):
    with (results_dir() / "timings.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps({"stage": stage, "seconds": seconds, "outcome": outcome}) + "\n")


def main():
    command = sys.argv[1]
    if command == "mark":
        (results_dir() / (sys.argv[2] + ".start")).write_text(str(time.time_ns()))
    elif command == "finish":
        stage, outcome = sys.argv[2:4]
        start = results_dir() / (stage + ".start")
        if start.exists():
            append_stage(stage, (time.time_ns() - int(start.read_text())) / 1e9, outcome)
    elif command == "run":
        stage = sys.argv[2]
        started = time.monotonic()
        try:
            completed = subprocess.run(sys.argv[3:], check=False)
        except OSError:
            append_stage(stage, time.monotonic() - started, "failure")
            raise
        append_stage(stage, time.monotonic() - started, "success" if completed.returncode == 0 else "failure")
        sys.exit(completed.returncode)
    elif command == "metadata":
        data = {key.lower(): os.environ.get(key, "") for key in
                ("BENCH_TARGET", "BENCH_LABEL", "BENCH_REPEAT", "BENCH_MODE", "BENCH_REPOSITORY", "BENCH_REF")}
        data["actual_ref"] = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        (results_dir() / "metadata.json").write_text(json.dumps(data, indent=2) + "\n")
    elif command == "compare":
        compare(Path(sys.argv[2]))
    else:
        raise ValueError("unknown command")


def compare(root):
    samples = []
    for metadata in sorted(root.rglob("metadata.json")):
        data = json.loads(metadata.read_text())
        timings = metadata.with_name("timings.jsonl")
        data["stages"] = [json.loads(line) for line in timings.read_text().splitlines()] if timings.exists() else []
        samples.append(data)
    print("## Standard build performance\n")
    print("Stage times are seconds; `—` means no successful measurement. Cold runs seed the cache; warm runs require a cache hit. Failed or missing stages are excluded from medians.\n")
    print("| Target | Runner | Mode | Samples | Install | Build | Test | Cache restore | Cache save |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for group in sorted({(s["bench_target"], s["bench_label"], s["bench_mode"]) for s in samples}):
        group_samples = [s for s in samples if (s["bench_target"], s["bench_label"], s["bench_mode"]) == group]
        values = []
        for stage in ("install", "build", "test", "cache_restore", "cache_save"):
            numbers = [item["seconds"] for s in group_samples for item in s["stages"] if item["stage"] == stage and item["outcome"] == "success"]
            values.append(f"{statistics.median(numbers):.1f} (n={len(numbers)})" if numbers else "—")
        print(f"| {' | '.join(group)} | {len(group_samples)} | {' | '.join(values)} |")
    print("\nPartial samples and failed stages can be inspected in the metadata artifacts and job logs. Stage medians may have different sample counts; do not add them to obtain job runtime.")
    if not samples:
        print("\nNo metadata artifacts were available.")


if __name__ == "__main__":
    main()
