from typing import Sequence

def mean_absolute_error(actual: Sequence[float], predicted: Sequence[float]) -> float:
    """Evaluate synthetic numeric labels without loading a model or dataset."""
    if len(actual) != len(predicted) or not actual:
        raise ValueError("Non-empty sequences of equal length are required")
    return sum(abs(a - p) for a, p in zip(actual, predicted)) / len(actual)
