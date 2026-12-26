"""Tests that need no cluster:  python -m unittest discover tests"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agri.cluster import Cluster                      # noqa: E402
from agri.generate import generate                      # noqa: E402
from agri.pipeline import _location, same_results       # noqa: E402


def stream(script, text):
    result = subprocess.run([sys.executable, str(ROOT / "mapreduce" / script)], input=text,
                            capture_output=True, text=True, check=True)
    return result.stdout


class PipelineLogic(unittest.TestCase):
    def test_generator_is_repeatable_and_cleaning_matches_answer_key(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder, "a.csv"), Path(folder, "b.csv")
            key = generate(5000, a, Path(folder, "a.json"))
            generate(5000, b, Path(folder, "b.json"))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            clean = stream("clean_mapper.py", a.read_text()).splitlines()
            self.assertEqual(len(clean), 5000 - key["fault_rows"])
            self.assertEqual(len({line.split("\t")[0] for line in clean}), len(clean))

    def test_bad_lines_rejected_and_newest_sorts_first(self):
        row = "S1,Z01,2026-01-01 %s,30,20,25,50,6.5,0"
        text = "\n".join([row % "00:00:00", row % "01:00:00", "junk",
                          row.replace(",30,", ",-999,") % "02:00:00"]) + "\n"
        clean = [line.split("\t") for line in stream("clean_mapper.py", text).splitlines()]
        self.assertEqual(len(clean), 2)
        self.assertEqual(min(clean)[3], "2026-01-01 01:00:00")

    def test_map_reduce_average(self):
        line = "k\tZ01\tS1\t2026-01-01 00:00:00\t%s\t20\t%s\t50\t6.5\t0\n"
        mapped = stream("agg_mapper.py", line % (10, 30) + line % (20, 34))
        self.assertEqual(stream("agg_reducer.py", mapped).strip(), "Z01,2026-01-01,2,15.000,32.000")

    def test_failures_hidden_by_exit_code_zero_are_detected(self):
        cluster = Cluster(ROOT / "config.ini")
        self.assertIsNone(cluster.failure_in("Ended Job = job_1\nOK\nTime taken: 5 seconds\n"))
        self.assertIn("FAILED: SemanticException", cluster.failure_in("x\nFAILED: SemanticException [Error 10001]\n"))
        self.assertTrue(cluster.failure_in("INFO mapreduce.Job: Job job_1798_0006 failed with state FAILED due to"))

    def test_result_comparison(self):
        self.assertTrue(same_results([["a", "1.000"], ["b", "2"]], [["b", "2"], ["a", "1.001"]]))
        self.assertFalse(same_results([["a", "1"]], [["a", "2"]]))
        self.assertFalse(same_results([["a"]], []))

    def test_table_location_parsing(self):
        out = "LOCATION\n  'hdfs://localhost:9000/user/hive/warehouse/agri.db/orc_5000'\n"
        self.assertEqual(_location(out, "hdfs://localhost:9000"),
                         "/user/hive/warehouse/agri.db/orc_5000")


if __name__ == "__main__":
    unittest.main()
