"""Run the semantic workload corpus as part of the reference regression suite."""
import unittest
from ..workloads_v2 import PROBLEMS, run_suite

class WorkloadCorpusTest(unittest.TestCase):
    def test_workload_corpus(self):
        self.assertEqual(len(PROBLEMS),110)
        self.assertEqual(len({p.name for p in PROBLEMS}),110)
        result=run_suite(cases=64)
        self.assertEqual(result['checked_inputs'],7040)
        self.assertEqual(result['baseline_inputs'],1984)
        for row in result['rows']:
            self.assertGreater(row['bytes'],0)
            if row['baseline_bytes'] is not None:
                self.assertLessEqual(row['bytes'],row['baseline_bytes'])
        self.assertGreaterEqual(len(result['opcode_coverage']),55)
