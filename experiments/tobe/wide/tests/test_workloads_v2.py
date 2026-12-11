"""Run the semantic workload corpus as part of the reference regression suite."""
import unittest
from ..workloads_v2 import PROBLEMS, run_suite

class WorkloadCorpusTest(unittest.TestCase):
    def test_workload_corpus(self):
        self.assertGreaterEqual(len(PROBLEMS),124)
        self.assertEqual(len({p.name for p in PROBLEMS}),len(PROBLEMS))
        result=run_suite(cases=64)
        self.assertEqual(result['checked_inputs'],64 * len(PROBLEMS))
        self.assertEqual(result['baseline_inputs'],2112)
        rows={row['name']:row for row in result['rows']}
        for name, expected in [('W64 multiplication', (4,34)),
                               ('W64 quotient and remainder', (8,66))]:
            self.assertEqual((rows[name]['bytes'],rows[name]['baseline_bytes']),expected)
        for row in result['rows']:
            self.assertGreater(row['bytes'],0)
            if row['baseline_bytes'] is not None:
                self.assertLessEqual(row['bytes'],row['baseline_bytes'])
        self.assertGreaterEqual(len(result['opcode_coverage']),55)
