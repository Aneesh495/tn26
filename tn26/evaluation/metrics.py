"""Scoring rules, calibration metrics, and loss functions for electoral probabilistic forecasts."""
from typing import Dict, List, Optional
import numpy as np
from numbers import Integral, Real


def _probability_rows(values):
    values = np.asarray(values)
    if (values.ndim != 2 or not values.shape[0] or not values.shape[1]
            or values.dtype.kind not in "iuf"):
        raise ValueError("expected a nonempty real probability matrix")
    values = values.astype(float, copy=False)
    if (not np.isfinite(values).all() or np.any((values < 0) | (values > 1))
            or not np.allclose(values.sum(axis=1), 1.0, rtol=1e-6, atol=1e-8)):
        raise ValueError("each probability row must be finite, nonnegative and sum to one")
    return values


def _one_hot(values, shape):
    values = np.asarray(values)
    if (values.shape != shape or values.dtype.kind not in "biuf"
            or not np.all((values == 0) | (values == 1))
            or not np.all(values.sum(axis=1) == 1)):
        raise ValueError("actual outcomes must be matching one-hot rows")
    return values.astype(float, copy=False)


class ElectoralEvaluationMetrics:
    """Calculates proper scoring rules, Brier scores, and calibration diagnostics."""

    @staticmethod
    def multiclass_brier_score(probabilities: np.ndarray, one_hot_actual: np.ndarray) -> float:
        """Compute proper Brier Score:
        BS = (1 / N) * sum_i sum_k (p_{ik} - y_{ik})^2
        Lower is better; 0 indicates perfect probability calibration.
        """
        probabilities = _probability_rows(probabilities)
        one_hot_actual = _one_hot(one_hot_actual, probabilities.shape)
        n = probabilities.shape[0]
        diff = probabilities - one_hot_actual
        bs = np.sum(diff ** 2) / float(n)
        return round(float(bs), 4)

    @staticmethod
    def multiclass_log_loss(probabilities: np.ndarray, one_hot_actual: np.ndarray, eps: float = 1e-15) -> float:
        """Compute multiclass cross-entropy log-loss:
        Loss = - (1 / N) * sum_i sum_k y_{ik} * log(p_{ik})
        """
        probabilities = _probability_rows(probabilities)
        one_hot_actual = _one_hot(one_hot_actual, probabilities.shape)
        if (isinstance(eps, (bool, np.bool_)) or not isinstance(eps, Real)
                or not np.isfinite(eps) or not 0 < eps < .5):
            raise ValueError("epsilon must be finite and between zero and one half")
        n = probabilities.shape[0]
        clipped = np.clip(probabilities, eps, 1.0 - eps)
        loss = - np.sum(one_hot_actual * np.log(clipped)) / float(n)
        return round(float(loss), 4)

    @staticmethod
    def expected_calibration_error(
        probabilities: np.ndarray,
        actual_labels: np.ndarray,
        n_bins: int = 10,
    ) -> float:
        """Compute Expected Calibration Error (ECE) partitioning predicted confidences into bins."""
        probabilities = _probability_rows(probabilities)
        actual_labels = np.asarray(actual_labels)
        if (actual_labels.shape != (probabilities.shape[0],)
                or actual_labels.dtype.kind not in "iu"
                or np.any(actual_labels < 0) or np.any(actual_labels >= probabilities.shape[1])):
            raise ValueError("actual labels must be integer class indices, one per row")
        if isinstance(n_bins, (bool, np.bool_)) or not isinstance(n_bins, Integral) or n_bins < 1:
            raise ValueError("n_bins must be a positive integer")
        confidences = np.max(probabilities, axis=1)
        predictions = np.argmax(probabilities, axis=1)
        accuracies = (predictions == actual_labels)

        bin_boundaries = np.linspace(0.0, 1.0, n_bins + 1)
        ece = 0.0

        for i in range(n_bins):
            in_bin = (confidences > bin_boundaries[i]) & (confidences <= bin_boundaries[i + 1])
            prop_in_bin = np.mean(in_bin)
            if prop_in_bin > 0:
                accuracy_in_bin = np.mean(accuracies[in_bin])
                avg_confidence_in_bin = np.mean(confidences[in_bin])
                ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin

        return round(float(ece), 4)

    @staticmethod
    def mean_absolute_seat_error(predicted_seats: Dict[str, int], actual_seats: Dict[str, int]) -> float:
        """Average absolute seat error over parties in either tally."""
        parties = predicted_seats.keys() | actual_seats.keys()
        if not parties:
            raise ValueError("seat error requires at least one party")
        total_error = sum(abs(predicted_seats.get(p, 0) - actual_seats.get(p, 0)) for p in parties)
        return round(total_error / len(parties), 2)
