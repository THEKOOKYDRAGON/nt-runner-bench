#!/usr/bin/env python3
"""Validate workflow inputs and construct the build benchmark matrix."""
import json
import os
import sys

TARGETS = [
    ("node", "github/docs", "4810584fb4e8cbac9a162cda0bdcad0b35de0dea"),
    ("rust", "BurntSushi/ripgrep", "af60c2de9d85e7f3d81c78601669468cf02dabab"),
    ("cpp", "fmtlib/fmt", "9c5558403cd34cd812b3add6416bd9faec6f6fb6"),
    ("java", "spring-projects/spring-petclinic", "3be767b4d6ebde5e331302c546d31a3e6884737c"),
    ("go", "caddyserver/caddy", "63fe2f3ccfdd6c49650e3b7feb8528291bdd6023"),
]


# Immutable upstream revisions. The original five remain the default to keep
# existing runs and job counts unchanged unless additional targets are selected.
EXTRA_TARGETS = [
    ("node-website", "nodejs/nodejs.org", "5a995877ff897ef4c69e76f483dd6836f86b7f37"),
    ("node-ethereum", "ethereum/ethereum-org-website", "26880cd95bd4878d64705b57793fb338d5cab5fb"),
    ("rust-ruff", "astral-sh/ruff", "a9021780829f902e04e3ab0f1991c66e1f09c220"),
    ("rust-nushell", "nushell/nushell", "34843aa109ed922699c4a9d17d7747205d728177"),
    ("cpp-opencv", "opencv/opencv", "51dbdba9f5e4e3e5611e8025b24b26debf56d045"),
    ("cpp-duckdb", "duckdb/duckdb", "dcb7f0c7bbab3f71f5e589a5cc7b2313efc31695"),
    ("java-spring", "spring-projects/spring-boot", "f92bec5ab820fa1a8792bcae369f93748d67206e"),
    ("java-conductor", "conductor-oss/conductor", "3d53b1b3965d33d3d5fca41ba5aac81fb46be8b6"),
    ("go-prometheus", "prometheus/prometheus", "6aea7b8faf8afab2bc49c1466eb2978a8523ca48"),
    ("go-kubernetes", "kubernetes/kubernetes", "9480e9938fca1537028d590d2e266f0b73108c19"),
]
TOOLCHAINS = {
    "node": "26.0.0", "node-website": "26.13.0", "node-ethereum": "22.23.5",
    "rust": "1.85.1", "rust-ruff": "1.100.0", "rust-nushell": "1.99.1",
    "java": "17.0.15+6", "java-spring": "25", "java-conductor": "25",
    "go": "1.26.0", "go-prometheus": "1.26.10", "go-kubernetes": "1.27.0",
}
PNPM = {"node-website": "12.25.1", "node-ethereum": "10.12.4"}


def make_matrix(labels, repetitions, selected_targets=None):
    if not isinstance(labels, list) or not 1 <= len(labels) <= 10:
        raise ValueError("runner_labels must be an array containing 1 to 10 labels")
    if any(not isinstance(label, str) or not label.strip() or len(label) > 100 or any(ord(c) < 32 or ord(c) == 127 for c in label) for label in labels):
        raise ValueError("each runner label must be a non-empty string of at most 100 characters")
    if len(set(labels)) != len(labels):
        raise ValueError("runner labels must be distinct")
    if not 1 <= repetitions <= 10:
        raise ValueError("repetitions must be between 1 and 10")
    available = {entry[0]: entry for entry in TARGETS + EXTRA_TARGETS}
    if selected_targets is None:
        targets = TARGETS
    else:
        if (not isinstance(selected_targets, list) or not selected_targets
                or any(not isinstance(name, str) for name in selected_targets)):
            raise ValueError("targets must be a non-empty JSON array of target names")
        if len(set(selected_targets)) != len(selected_targets):
            raise ValueError("target names must be distinct")
        unknown = set(selected_targets) - set(available)
        if unknown:
            raise ValueError(f"unknown targets: {', '.join(sorted(unknown))}")
        targets = [available[name] for name in selected_targets]
    matrix_size = len(labels) * len(targets) * repetitions
    if matrix_size > 256:
        raise ValueError(
            f"{matrix_size} jobs per matrix exceeds GitHub's 256-job limit; "
            "reduce the number of runner labels or repetitions"
        )
    return {"include": [
        {"runner": label, "target": name, "language": name.split("-")[0], "repository": repo, "ref": ref, "toolchain": TOOLCHAINS.get(name, ""), "pnpm": PNPM.get(name, ""), "repeat": repeat}
        for label in labels for name, repo, ref in targets for repeat in range(1, repetitions + 1)
    ]}


if __name__ == "__main__":
    try:
        target_input = os.environ.get("TARGETS", "").strip()
        selection = json.loads(target_input) if target_input else None
        result = make_matrix(json.loads(os.environ["RUNNER_LABELS"]), int(os.environ["REPETITIONS"]), selection)
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write("matrix=" + json.dumps(result, separators=(",", ":")) + "\n")
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"Invalid benchmark configuration: {exc}", file=sys.stderr)
        sys.exit(1)
