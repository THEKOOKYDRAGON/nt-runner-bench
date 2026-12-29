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


def make_matrix(labels, repetitions):
    if not isinstance(labels, list) or not 1 <= len(labels) <= 5:
        raise ValueError("runner_labels must be an array containing 1 to 5 labels")
    if any(not isinstance(label, str) or not label.strip() or len(label) > 100 or any(ord(c) < 32 or ord(c) == 127 for c in label) for label in labels):
        raise ValueError("each runner label must be a non-empty string of at most 100 characters")
    if len(set(labels)) != len(labels):
        raise ValueError("runner labels must be distinct")
    if not 1 <= repetitions <= 10:
        raise ValueError("repetitions must be between 1 and 10")
    return {"include": [
        {"runner": label, "target": name, "repository": repo, "ref": ref, "repeat": repeat}
        for label in labels for name, repo, ref in TARGETS for repeat in range(1, repetitions + 1)
    ]}


if __name__ == "__main__":
    try:
        result = make_matrix(json.loads(os.environ["RUNNER_LABELS"]), int(os.environ["REPETITIONS"]))
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write("matrix=" + json.dumps(result, separators=(",", ":")) + "\n")
    except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"Invalid benchmark configuration: {exc}", file=sys.stderr)
        sys.exit(1)
