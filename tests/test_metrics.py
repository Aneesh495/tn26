"""Scoring rules reject malformed samples rather than silently broadcasting."""
import unittest
import numpy as np

from tn26.evaluation.metrics import ElectoralEvaluationMetrics as Metrics


P = np.array([[0.8, 0.2], [0.3, 0.7]])
Y = np.array([[1, 0], [0, 1]])


class MetricTests(unittest.TestCase):
    def test_scores_known_values_and_malformed_targets(self):
        for score, expected in (
            (Metrics.multiclass_brier_score, .13),
            (Metrics.multiclass_log_loss, round(-np.log([.8, .7]).mean(), 4)),
        ):
            self.assertEqual(score(P, Y), expected)
            for bad in (Y[:1], np.array([[1, 1], [0, 1]]),
                        np.array([[.5, .5], [0, 1]]), np.array([[1, 0], [0, np.nan]]),
                        np.array([[True, False]])):
                with self.subTest(score=score.__name__, bad=bad), self.assertRaises(ValueError):
                    score(P, bad)

    def test_all_scores_reject_invalid_probability_rows(self):
        for p in (np.empty((0, 2)), np.array([.7, .3]),
                  np.array([[1.1, -.1], [.3, .7]]), np.array([[.8, .8], [.3, .7]]),
                  np.array([[np.nan, .2], [.3, .7]]), np.array([[.8+1j, .2], [.3, .7]])):
            for fn, target in ((Metrics.multiclass_brier_score, Y),
                               (Metrics.multiclass_log_loss, Y),
                               (Metrics.expected_calibration_error, np.array([0, 1]))):
                with self.subTest(p=p, score=fn.__name__), self.assertRaises(ValueError):
                    fn(p, target)

    def test_calibration_shape_bins_and_label_domain(self):
        self.assertEqual(Metrics.expected_calibration_error(P, np.array([0, 1])), .25)
        for labels in (np.array([0]), np.array([[0], [1]]), np.array([0, 2]),
                       np.array([0., 1.]), np.array([True, False])):
            with self.subTest(labels=labels), self.assertRaises(ValueError):
                Metrics.expected_calibration_error(P, labels)
        for bins in (0, -1, True, 2.5):
            with self.subTest(bins=bins), self.assertRaises(ValueError):
                Metrics.expected_calibration_error(P, np.array([0, 1]), bins)

    def test_log_loss_rejects_invalid_clipping(self):
        for epsilon in (0, -.01, .5, 1, np.nan, np.inf, True):
            with self.subTest(epsilon=epsilon), self.assertRaises(ValueError):
                Metrics.multiclass_log_loss(P, Y, epsilon)


if __name__ == "__main__":
    unittest.main()
