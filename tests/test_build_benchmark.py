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
