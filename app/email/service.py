from app.config import settings

from .exceptions import EmailNotFoundError
from .schemas import EmailRead
from .source.fabric import create_email_source
from .source.gmail.gmail_source import GmailEmailSource
from .source.json.json_source import JSONEmailSource


class EmailService:
    def __init__(self, source: JSONEmailSource | GmailEmailSource):
        self._emails: list[EmailRead] = source.load()

    def get_all(self) -> list[EmailRead]:
        return list(self._emails)

    def get_by_id(self, email_id: int) -> EmailRead:
        email: EmailRead | None = next(
            (email for email in self._emails if email.id == email_id), None
        )

        if email is None:
            raise EmailNotFoundError(email_id)

        return email


emails_service = EmailService(create_email_source(settings.email_source))
