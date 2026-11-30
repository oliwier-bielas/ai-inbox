import logging
from pathlib import Path

from pydantic import TypeAdapter

from .schemas import Evaluation, ExpectedLabel

logger: logging.Logger = logging.getLogger(__name__)

import argparse
from datetime import datetime

from app.analysis.schemas import EmailAnalysisRead
from app.analysis.service import analysis_service
from app.config import settings


def load_labels() -> list[ExpectedLabel]:
    expected_label_path: Path = Path(__file__).parent / "expected.json"
    return TypeAdapter(list[ExpectedLabel]).validate_json(
        expected_label_path.read_text()
    )


def load_labels_by_ai(labels: list[ExpectedLabel]) -> list[ExpectedLabel]:
    labels_by_ai: list[ExpectedLabel] = []
    for label in labels:
        analyzed_email: EmailAnalysisRead = analysis_service.analyze(label.id)

        labels_by_ai.append(
            ExpectedLabel(
                id=analyzed_email.id,
                subject=label.subject,
                category=analyzed_email.category,
                priority=analyzed_email.priority,
            )
        )

    return labels_by_ai


def evaluate(
    labels: list[ExpectedLabel],
    labels_by_ai: list[ExpectedLabel],
    args: argparse.Namespace,
) -> Evaluation:
    evaluation: Evaluation = Evaluation(
        created_at=datetime.now(),
        model=settings.llm_model,
        change=args.change,
        total=len(labels),
        category_correct=0,
        priority_correct=0,
    )

    for index, label in enumerate(labels):
        if label.category == labels_by_ai[index].category:
            evaluation.category_correct += 1
        if label.priority == labels_by_ai[index].priority:
            evaluation.priority_correct += 1

    evaluation.model = settings.llm_model
    return evaluation


def save_evaluation_json(eval: Evaluation) -> None:
    destination_path: Path = Path(__file__).parent / "results"
    destination_path.mkdir(parents=True, exist_ok=True)
    model_name = eval.model.replace(":", "-")
    change_name = eval.change.replace(" ", "-")
    path = (
        destination_path
        / f"{eval.created_at:%Y-%m-%d_%H-%M}_{model_name}_{change_name}.json"
    )
    path.write_text(eval.model_dump_json(indent=2), encoding="utf-8")


def save_evaluation_md(eval: Evaluation) -> None:
    destination_path: Path = Path(__file__).parent / "results" / "RESULTS.md"
    category = f"{eval.category_correct}/{eval.total} ({eval.category_correct / eval.total:.0%})"
    priority = f"{eval.priority_correct}/{eval.total} ({eval.priority_correct / eval.total:.0%})"
    row = (
        f"| {eval.created_at:%Y-%m-%d} | {eval.model} | {eval.change} "
        f"| {category} | {priority} |\n"
    )

    with open(destination_path, "a", encoding="utf-8") as file:
        file.write(row)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate email analysis")
    parser.add_argument("--change", default="baseline", help="what changed in this run")
    return parser.parse_args()


def main():
    args: argparse.Namespace = parse_args()
    labels: list[ExpectedLabel] = load_labels()
    labels_by_ai: list[ExpectedLabel] = load_labels_by_ai(labels)

    evaluation: Evaluation = evaluate(labels, labels_by_ai, args)

    save_evaluation_json(evaluation)
    save_evaluation_md(evaluation)


if __name__ == "__main__":
    main()
