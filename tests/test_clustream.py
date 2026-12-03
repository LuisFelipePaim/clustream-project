"""Testes matemáticos independentes do River e dos resultados de qualidade."""
import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from clustream import (MicroCluster, OnlineStandardizer, PyramidalTimeFrame,
                       CluStream, weighted_kmeans, nonnegative)


class MathematicalTests(unittest.TestCase):
    def test_manual_three_points(self):
        # (1,2), (3,4), (5,6), t=1,2,3: LS=(9,12), SS=(35,56).
        mc = MicroCluster.point(np.array([1., 2.]), 1)
        mc.insert(np.array([3., 4.]), 2)
        mc.insert(np.array([5., 6.]), 3)
        self.assertEqual(mc.n, 3)
        np.testing.assert_allclose(mc.ls, [9, 12])
        np.testing.assert_allclose(mc.ss, [35, 56])
        np.testing.assert_allclose(mc.center, [3, 4])
        np.testing.assert_allclose(mc.variance, [8/3, 8/3])
        self.assertAlmostEqual(mc.radius(), 2*np.sqrt(16/3))
        self.assertEqual((mc.lt, mc.st), (6, 14))
        self.assertAlmostEqual(mc.time_variance, 2/3)
        self.assertEqual(mc.relevance_stamp(50), 2)

    def test_add_subtract(self):
        a, b = MicroCluster.point(np.array([1., 2.]), 1, 1), MicroCluster.point(np.array([5., 6.]), 2, 2)
        merged = a.merge(b, 3)
        np.testing.assert_allclose(merged.center, [3, 4])
        np.testing.assert_allclose(merged.subtract(a).ls, b.ls)
        self.assertIsNone(a.subtract(a.copy()))
        with self.assertRaises(ValueError):
            a.subtract(merged)

    def test_affine(self):
        x = np.array([[1., 2.], [3., 7.], [4., 8.]])
        mc = MicroCluster.point(x[0], 1)
        for t, point in enumerate(x[1:], 2):
            mc.insert(point, t)
        mean, scale = x.mean(0), x.std(0)
        z = (x-mean)/scale
        cf = mc.affine(mean, scale)
        np.testing.assert_allclose(cf.ls, z.sum(0), atol=1e-14)
        np.testing.assert_allclose(cf.ss, (z*z).sum(0))

    def test_welford_constant(self):
        x = np.random.default_rng(42).normal(size=(100, 3))
        x[:, 0] = 5
        scaler = OnlineStandardizer()
        for point in x:
            scaler.update(point)
        np.testing.assert_allclose(scaler.mean, x.mean(0))
        np.testing.assert_allclose(scaler.scale[1:], x.std(0)[1:])
        self.assertEqual(scaler.scale[0], 1)

    def test_negative_variance(self):
        self.assertEqual(nonnegative(-1e-12), 0)
        with self.assertRaises(ArithmeticError):
            nonnegative(-1)

    def test_relevance_quantile(self):
        mc = MicroCluster(100, np.array([0.]), np.array([0.]), 5000, 260000)
        self.assertLess(mc.relevance_stamp(10), mc.time_mean)

    def test_weighted_mean(self):
        centers, loss = weighted_kmeans(np.array([[0.], [10.]]), np.array([9., 1.]), 1)
        np.testing.assert_allclose(centers, [[1.]])
        self.assertAlmostEqual(loss, 90)

    def test_weighted_equals_repeated(self):
        x, w = np.array([[0.], [1.], [10.], [11.]]), np.array([3, 1, 2, 4])
        c, _ = weighted_kmeans(x, w, 2)
        expected = [0.25, (2*10+4*11)/6]
        np.testing.assert_allclose(np.sort(c[:, 0]), expected)

    def test_empty_clusters_and_reproducibility(self):
        x, w = np.zeros((4, 2)), np.ones(4)
        a, loss = weighted_kmeans(x, w, 3)
        b, _ = weighted_kmeans(x, w, 3)
        np.testing.assert_array_equal(a, b)
        self.assertEqual(loss, 0)

    def test_pyramid_retention(self):
        pyramid = PyramidalTimeFrame(2, 2, 1)
        mc = MicroCluster.point(np.array([1.]), 1)
        for t in range(1, 65):
            pyramid.capture(t, [mc])
        self.assertEqual([t for t, _ in pyramid.levels[0]], [60, 61, 62, 63, 64])
        self.assertEqual([t for t, _ in pyramid.levels[1]], [56, 58, 60, 62, 64])
        self.assertTrue(all(len(level) <= 5 for level in pyramid.levels.values()))
        all_times = [t for t, _ in pyramid.snapshots()]
        self.assertEqual(len(all_times), len(set(all_times)))
        mc.insert(np.array([99.]), 65)
        self.assertEqual(pyramid.get_snapshot(64)[1][0].n, 1)
        self.assertEqual(pyramid.get_snapshot(60)[0], 60)
        self.assertEqual(pyramid.get_snapshot(0)[0], 0)

    def test_pyramid_original_paper_table(self):
        pyramid = PyramidalTimeFrame(2, 2, 1)
        for t in range(1, 56):
            pyramid.capture(t, [])
        self.assertEqual([t for t, _ in pyramid.snapshots()],
                         [16,24,32,36,40,44,46,48,50,51,52,53,54,55])
        self.assertIs(pyramid.levels[1][-1], pyramid.levels[0][-2])

    def test_horizon_same_id(self):
        model = CluStream(1, 2, macro_gap=10, snapshot_interval=1)
        model.learn_one(np.array([0.]))
        model.learn_one(np.array([10.]))
        model.learn_one(np.array([1.]))
        clusters, metadata = model.get_micro_clusters_for_horizon(1)
        self.assertEqual(sum(mc.n for mc in clusters), 1)
        np.testing.assert_allclose(clusters[0].ls, [1.])
        self.assertEqual(metadata['boundary_error'], 0)

    def test_horizon_merge(self):
        model = CluStream(1, 2, radius_factor=.01, macro_gap=10, snapshot_interval=1)
        for value in [0., 1., 100.]:
            model.learn_one(np.array([value]))
        self.assertEqual(model.counters['merges'], 1)
        clusters, _ = model.get_micro_clusters_for_horizon(1)
        self.assertEqual(sum(mc.n for mc in clusters), 1)
        np.testing.assert_allclose(clusters[0].ls, [100.])

    def test_horizon_merge_and_new_mass(self):
        model = CluStream(1, 2, radius_factor=.01, macro_gap=20, snapshot_interval=1)
        for value in [0., 1., 100., 101., 1000.]:
            model.learn_one(np.array([value]))
        clusters, _ = model.get_micro_clusters_for_horizon(3)
        self.assertEqual(sum(mc.n for mc in clusters), 3)
        self.assertAlmostEqual(sum(mc.ls[0] for mc in clusters), 1201.)

    def test_lineage_pruning_with_many_merges(self):
        points = np.random.default_rng(7).normal(size=(500, 2))
        model = CluStream(2, 5, radius_factor=.01, time_window=100000,
                          macro_gap=100, snapshot_interval=1)
        for point in points:
            model.learn_one(point)
        self.assertGreater(model.counters['merges'], 300)
        retained = {mc.uid for _, clusters in model.pyramid.snapshots() for mc in clusters}
        for mc in model.micro_clusters:
            self.assertTrue(mc.ancestors <= retained | {mc.uid})
        for horizon in [5, 50, 200, 400]:
            clusters, info = model.get_micro_clusters_for_horizon(horizon)
            selected = points[info['cut']:]
            self.assertEqual(sum(mc.n for mc in clusters), len(selected))
            np.testing.assert_allclose(sum(mc.ls for mc in clusters), selected.sum(0), atol=1e-10)
            np.testing.assert_allclose(sum(mc.ss for mc in clusters), (selected*selected).sum(0), atol=1e-10)

    def test_removal_and_loss_diagnostic(self):
        model = CluStream(1, 2, time_window=1, macro_gap=10, snapshot_interval=1)
        for value in [0., 1., 100.]:
            model.learn_one(np.array([value]))
        self.assertEqual(model.counters['removals'], 1)
        _, metadata = model.get_micro_clusters_for_horizon(1)
        self.assertFalse(metadata['exact_for_all_arrivals'])
        self.assertGreater(metadata['unmatched_historical_mass'], 0)

    def test_capacity_prediction_purity(self):
        model = CluStream(2, 10, macro_gap=100)
        self.assertIsNone(model.predict_one(np.zeros(2)))
        for point in np.random.default_rng(42).normal(size=(500, 2)):
            model.learn_one(point)
            self.assertLessEqual(len(model.micro_clusters), 10)
        before = copy.deepcopy(model.__dict__)
        result = model.predict_one(np.zeros(2))
        self.assertIn(result, [0, 1])
        self.assertEqual(model.counters, before['counters'])
        np.testing.assert_array_equal(model.centers, before['centers'])
        self.assertEqual(sum(mc.n for mc in model.micro_clusters), 500)

    def test_absorb_singleton(self):
        model = CluStream(1, 2, macro_gap=10)
        for x in [0., 10., 1.]:
            model.learn_one(np.array([x]))
        self.assertEqual(model.counters['absorptions'], 1)

    def test_geometry_raw(self):
        model = CluStream(2, 10, macro_gap=100, geometry='raw')
        points = np.random.default_rng(42).normal(size=(200, 2))*[1, 100]
        for point in points:
            model.learn_one(point)
        np.testing.assert_allclose(sum(mc.ls for mc in model.micro_clusters), points.sum(0))
        self.assertIsNotNone(model.predict_one(points[-1]))

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            CluStream(6, 2)
        model = CluStream(1, 2, macro_gap=10)
        with self.assertRaises(ValueError):
            model.learn_one(np.array([np.nan]))
        model.learn_one(np.array([0.]))
        with self.assertRaises(ValueError):
            model.learn_one(np.array([0.]), timestamp=1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
