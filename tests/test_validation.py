import unittest
import numpy as np
import pandas as pd

from qc_voronoi.qc.spatial import compute_confusion_matrix
from qc_voronoi.qc.validation import (
    _accuracy_wrapper,
    _f1_wrapper,
    _precision_wrapper,
    _recall_wrapper,
    bootstrap_all_metrics,
    bootstrap_ci,
    mcnemar_test,
    permutation_test,
    split_temporal_partitions,
)


class TestBootstrapCI(unittest.TestCase):
    def test_perfect_prediction(self):
        y_true = np.array(["HQ"] * 20 + ["LQ"] * 20)
        y_pred = np.array(["HQ"] * 20 + ["LQ"] * 20)
        result = bootstrap_ci(y_true, y_pred, _f1_wrapper, n_iter=100, ci=0.95)
        self.assertAlmostEqual(result["mean"], 1.0, places=3)
        self.assertEqual(result["ci"], 0.95)

    def test_all_wrong_prediction(self):
        y_true = np.array(["HQ"] * 20 + ["LQ"] * 20)
        y_pred = np.array(["LQ"] * 20 + ["HQ"] * 20)
        result = bootstrap_ci(y_true, y_pred, _f1_wrapper, n_iter=100, ci=0.95)
        self.assertEqual(result["mean"], 0.0)


class TestBootstrapAllMetrics(unittest.TestCase):
    def test_all_metrics_returned(self):
        y_true = np.array(["HQ"] * 20 + ["LQ"] * 20)
        y_pred = np.array(["HQ"] * 20 + ["LQ"] * 20)
        result = bootstrap_all_metrics(y_true, y_pred, n_iter=100)
        for metric in ["f1", "precision", "recall", "accuracy"]:
            self.assertIn(metric, result)
            self.assertIn("mean", result[metric])


class TestMcNemarTest(unittest.TestCase):
    def test_no_difference(self):
        y_true = np.array(["HQ"] * 10 + ["LQ"] * 10)
        result = mcnemar_test(y_true, y_true, y_true)
        self.assertFalse(result["significant"])
        self.assertGreater(result["p_value"], 0.05)

    def test_significant_difference(self):
        y_true = np.array(["HQ"] * 10 + ["LQ"] * 10)
        y_pred_b = np.array(["LQ"] * 10 + ["HQ"] * 10)
        result = mcnemar_test(y_true, y_true, y_pred_b)
        self.assertTrue(result["significant"])
        self.assertLess(result["p_value"], 0.05)

    def test_no_discordant_pairs(self):
        y_true = np.array(["HQ", "LQ"])
        result = mcnemar_test(y_true, y_true, y_true)
        self.assertEqual(result["n_discordant"], 0)
        self.assertEqual(result["p_value"], 1.0)


class TestPermutationTest(unittest.TestCase):
    def test_perfect_model(self):
        y_true = np.array(["HQ"] * 10 + ["LQ"] * 10)
        result = permutation_test(y_true, y_true, n_perm=100)
        self.assertLess(result["p_value"], 0.05)
        self.assertTrue(result["significant"])


class TestTemporalPartitions(unittest.TestCase):
    def test_strict_split_2014_2023_vs_2024_2025(self):
        df = pd.DataFrame({"year": [2013, 2014, 2020, 2023, 2024, 2025], "val": range(6)})
        cal, test = split_temporal_partitions(df)
        self.assertEqual(sorted(cal["year"].tolist()), [2014, 2020, 2023])
        self.assertEqual(sorted(test["year"].tolist()), [2024, 2025])

    def test_overlap_raises(self):
        df = pd.DataFrame({"year": [2020, 2024]})
        with self.assertRaises(ValueError):
            split_temporal_partitions(df, cal_range=(2014, 2024), test_range=(2024, 2025))


class TestMetricWrappers(unittest.TestCase):
    def setUp(self):
        self.y_true = np.array(["HQ", "HQ", "LQ", "LQ"])
        self.y_pred = np.array(["HQ", "LQ", "HQ", "LQ"])

    def test_wrappers(self):
        self.assertGreater(_f1_wrapper(self.y_true, self.y_pred), 0)
        self.assertAlmostEqual(_precision_wrapper(self.y_true, self.y_pred), 0.5)
        self.assertAlmostEqual(_recall_wrapper(self.y_true, self.y_pred), 0.5)
        self.assertAlmostEqual(_accuracy_wrapper(self.y_true, self.y_pred), 0.5)
        cm = compute_confusion_matrix(self.y_pred.tolist(), self.y_true.tolist())
        self.assertEqual((cm.tp, cm.fp, cm.tn, cm.fn), (1, 1, 1, 1))
