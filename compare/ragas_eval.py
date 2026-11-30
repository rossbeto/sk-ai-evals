"""The same idea in Ragas (`uv run --with ragas python compare/ragas_eval.py`). Not in make ci."""

from ragas import EvaluationDataset, evaluate
from ragas.metrics import Faithfulness

data = EvaluationDataset.from_list(
    [
        {
            "user_input": "Within how many days can I ask for a refund?",
            "response": "You can ask for a refund within 30 days of purchase.",
            "retrieved_contexts": ["Customers may request a refund within 30 days of purchase."],
        }
    ]
)
print(evaluate(data, metrics=[Faithfulness()]))
