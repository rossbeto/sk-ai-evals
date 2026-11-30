"""The same idea in DeepEval (`uv run --with deepeval deepeval test run compare/deepeval_test.py`). Not in make ci."""

from deepeval import assert_test
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase


def test_refund_window() -> None:
    case = LLMTestCase(
        input="Within how many days can I ask for a refund?",
        actual_output="You can ask for a refund within 30 days of purchase.",
        retrieval_context=["Customers may request a refund within 30 days of purchase."],
    )
    assert_test(case, [FaithfulnessMetric(threshold=0.8)])
