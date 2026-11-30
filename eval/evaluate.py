import logging
from pathlib import Path

from pydantic import TypeAdapter

from .schemas import ExpectedLabel

logger: logging.Logger = logging.getLogger(__name__)

from app.analysis.schemas import EmailAnalysisRead
from app.analysis.service import analysis_service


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


def evaluate(labels: list[ExpectedLabel], labels_by_ai: list[ExpectedLabel]) -> None:
    category_match_count: int = 0
    priority_match_count: int = 0
    for index, label in enumerate(labels):
        if label.category == labels_by_ai[index].category:
            category_match_count += 1
        if label.priority == labels_by_ai[index].priority:
            priority_match_count += 1

    print(f"Category accuracy: {category_match_count}/{len(labels)}")
    print(f"Priority accuracy: {priority_match_count}/{len(labels)}")


def main():
    labels: list[ExpectedLabel] = load_labels()
    labels_by_ai = load_labels_by_ai(labels)

    evaluate(labels, labels_by_ai)


if __name__ == "__main__":
    main()
