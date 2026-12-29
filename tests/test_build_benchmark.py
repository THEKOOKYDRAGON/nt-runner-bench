import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_matrix
import build_metrics


class BuildBenchmarkTests(unittest.TestCase):
    def test_matrix_pairs_every_target_with_every_runner_and_repetition(self):
        matrix = build_matrix.make_matrix(["monk-4", "avrea-4", "depot-4"], 2)["include"]
        self.assertEqual(len(matrix), 30)
        self.assertEqual(len({(x["runner"], x["target"], x["repeat"]) for x in matrix}), 30)
        self.assertTrue(all(len(x["ref"]) == 40 for x in matrix))
        for invalid in ([], ["same", "same"], ["runner\ninjected=value"]):
            with self.assertRaises(ValueError):
                build_matrix.make_matrix(invalid, 1)
        with self.assertRaises(ValueError):
            build_matrix.make_matrix(["runner"], 11)

    def test_seven_labels_and_matrix_limit(self):
        labels = [
            "blacksmith-4vcpu-ubuntu-2404", "blacksmith-32vcpu-ubuntu-2404",
            "ubuntu-latest", "depot-ubuntu-24.04-4", "depot-ubuntu-24.04-32",
            "monkci-ubuntu-24.04-4", "monkci-ubuntu-24.04-32",
        ]
        self.assertEqual(len(build_matrix.make_matrix(labels, 1)["include"]), 35)
        self.assertEqual(len(build_matrix.make_matrix(labels, 7)["include"]), 245)
        with self.assertRaisesRegex(ValueError, "256-job limit"):
            build_matrix.make_matrix(labels, 8)

    def test_expanded_targets_are_selectable_and_keep_distinct_metadata(self):
        names = [target[0] for target in build_matrix.TARGETS + build_matrix.EXTRA_TARGETS]
        labels = [f"runner-{i}" for i in range(7)]
        matrix = build_matrix.make_matrix(labels, 1, names)["include"]
        self.assertEqual(len(matrix), 105)
        self.assertEqual(len({(entry["runner"], entry["target"]) for entry in matrix}), 105)
        self.assertTrue(all(len(entry["ref"]) == 40 for entry in matrix))
        ruff = next(entry for entry in matrix if entry["target"] == "rust-ruff")
        self.assertEqual((ruff["language"], ruff["toolchain"]), ("rust", "1.100.0"))
        with self.assertRaisesRegex(ValueError, "256-job limit"):
            build_matrix.make_matrix(labels, 3, names)
        for selection in ([], ["does-not-exist"], ["node", "node"], [123]):
            with self.assertRaises(ValueError):
                build_matrix.make_matrix(["runner"], 1, selection)

    def test_timing_records_failures_and_comparison_excludes_failed_stage(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sample = root / "sample"
            sample.mkdir()
            (sample / "metadata.json").write_text(json.dumps({"bench_target": "rust", "bench_label": "runner", "bench_mode": "cold"}))
            env = dict(os.environ, BENCH_RESULTS_DIR=str(sample))
            script = str(ROOT / "scripts" / "build_metrics.py")
            subprocess.run([sys.executable, script, "run", "install", sys.executable, "-c", "pass"], env=env, check=True)
            failed = subprocess.run([sys.executable, script, "run", "build", sys.executable, "-c", "raise SystemExit(3)"], env=env)
            self.assertEqual(failed.returncode, 3)
            timings = [json.loads(line) for line in (sample / "timings.jsonl").read_text().splitlines()]
            self.assertEqual([x["outcome"] for x in timings], ["success", "failure"])
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                build_metrics.compare(root)
            self.assertIn("n=1", output.getvalue())
            self.assertIn("| — |", output.getvalue())


if __name__ == "__main__":
    unittest.main()
