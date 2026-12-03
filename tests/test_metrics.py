"""Fixtures pequenos com valores analíticos de avaliação, sem ajuste de modelo."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from experiments import metrics


class MetricTests(unittest.TestCase):
    def test_perfect_partition_and_sse(self):
        x = np.array([[0.], [2.], [10.], [12.]])
        result = metrics(x, np.array(['a','a','b','b']), np.array([7,7,3,3]), np.arange(4))
        self.assertEqual(result['ari'], 1)
        self.assertEqual(result['purity'], 1)
        self.assertEqual(result['sse'], 4)
        self.assertGreater(result['silhouette'], 0)

    def test_purity_penalty_and_single_cluster(self):
        result = metrics(np.array([[0.], [2.], [10.], [12.]]),
                         np.array(['a','a','b','b']), np.zeros(4), np.arange(4))
        self.assertEqual(result['purity'], .5)
        self.assertEqual(result['ari'], 0)
        self.assertTrue(np.isnan(result['silhouette']))
        self.assertIn('indefinida', result['undefined_reason'])

    def test_unavailable_macro(self):
        result = metrics(np.array([[0.], [1.]]), np.array(['a','b']), [None,None], np.arange(2))
        self.assertTrue(np.isnan(result['ari']))
        self.assertIn('indisponíveis', result['undefined_reason'])


if __name__ == '__main__':
    unittest.main()
