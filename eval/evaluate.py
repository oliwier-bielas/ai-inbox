import argparse
import logging
from datetime import datetime
from pathlib import Path

from pydantic import TypeAdapter

from app.analysis.prompts import SYSTEM_PROMPT
from app.analysis.schemas import EmailAnalysisRead
from app.analysis.service import analysis_service
from app.config import settings
from app.core.exceptions import AppError

from .schemas import Evaluation, ExpectedLabel, Mistake

logger: logging.Logger = logging.getLogger(__name__)


def load_labels() -> list[ExpectedLabel]:
    expected_label_path: Path = Path(__file__).parent / "expected.json"
    return TypeAdapter(list[ExpectedLabel]).validate_json(
        expected_label_path.read_text(encoding="utf-8")
    )


def load_labels_by_ai(labels: list[ExpectedLabel]) -> list[ExpectedLabel | None]:
    labels_by_ai: list[ExpectedLabel | None] = []
    for label in labels:
        try:
            analyzed_email: EmailAnalysisRead = analysis_service.analyze(label.id)
        except AppError as e:
            logger.warning("Email %s failed: %s", label.id, e.message)
            labels_by_ai.append(None)
            continue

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
    labels_by_ai: list[ExpectedLabel | None],
    args: argparse.Namespace,
) -> Evaluation:
    evaluation: Evaluation = Evaluation(
        created_at=datetime.now(),
        model=settings.llm_model,
        change=args.change,
        total=len(labels),
        category_correct=0,
        priority_correct=0,
        failed=0,
        system_prompt=SYSTEM_PROMPT,
        mistakes=[],
    )

    for index, label in enumerate(labels):
        label_by_ai = labels_by_ai[index]

        if label_by_ai is None:
            evaluation.failed += 1
            continue

        if label.category == label_by_ai.category:
            evaluation.category_correct += 1
        else:
            evaluation.mistakes.append(
                Mistake(
                    id=label.id,
                    subject=label.subject,
                    field="category",
                    expected=label.category,
                    predicted=label_by_ai.category,
                )
            )

        if label.priority == label_by_ai.priority:
            evaluation.priority_correct += 1
        else:
            evaluation.mistakes.append(
                Mistake(
                    id=label.id,
                    subject=label.subject,
                    field="priority",
                    expected=label.priority,
                    predicted=label_by_ai.priority,
                )
            )

    return evaluation


def save_evaluation_json(eval: Evaluation) -> None:
    destination_path: Path = Path(__file__).parent / "results"
    destination_path.mkdir(parents=True, exist_ok=True)
    model_name: str = eval.model.replace(":", "-")
    change_name: str = eval.change.replace(" ", "-")
    path: Path = (
        destination_path
        / f"{eval.created_at:%Y-%m-%d_%H-%M}_{model_name}_{change_name}.json"
    )
    path.write_text(eval.model_dump_json(indent=2), encoding="utf-8")


def score(correct: int, total: int) -> str:
    return f"{correct}/{total} ({correct / total:.0%})"


def save_evaluation_md(eval: Evaluation) -> None:
    destination_path: Path = Path(__file__).parent / "results" / "RESULTS.md"
    category: str = score(eval.category_correct, eval.total)
    priority: str = score(eval.priority_correct, eval.total)
    row: str = (
        f"| {eval.created_at:%Y-%m-%d} | {eval.model} | {eval.change} "
        f"| {category} | {priority} |\n"
    )

    with open(destination_path, "a", encoding="utf-8") as file:
        file.write(row)


def print_summary(evaluation: Evaluation) -> None:
    print(f"\nModel: {evaluation.model} | Change: {evaluation.change}")
    print(f"Category: {score(evaluation.category_correct, evaluation.total)}")
    print(f"Priority: {score(evaluation.priority_correct, evaluation.total)}")
    print(f"Failed:   {evaluation.failed}")

    print("\nMistakes:")
    for mistake in evaluation.mistakes:
        print(
            f"  #{mistake.id} {mistake.subject!r}: "
            f"{mistake.field} {mistake.expected} -> {mistake.predicted}"
        )


def parse_args() -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        description="Evaluate email analysis"
    )
    parser.add_argument("--change", default="baseline", help="what changed in this run")
    return parser.parse_args()


def main() -> None:
    args: argparse.Namespace = parse_args()
    labels: list[ExpectedLabel] = load_labels()
    labels_by_ai: list[ExpectedLabel] = load_labels_by_ai(labels)

    evaluation: Evaluation = evaluate(labels, labels_by_ai, args)
    print_summary(evaluation)
    save_evaluation_json(evaluation)
    save_evaluation_md(evaluation)


if __name__ == "__main__":
    main()
