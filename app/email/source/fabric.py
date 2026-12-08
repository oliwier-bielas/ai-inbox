import logging

from app.config import settings
from app.core.types import EmailSourceType
from app.email.schemas import EmailRead
from app.email.source.gmail.gmail_source import GmailEmailSource
from app.email.source.json.json_source import JSONEmailSource

logger: logging.Logger = logging.getLogger(__name__)


def create_email_source(kind: EmailSourceType) -> list[EmailRead]:
    if kind == "gmail":
        return GmailEmailSource(settings.gmail_max_results)
    elif kind == "json":
        return JSONEmailSource()
    else:
        logger.error(f"Could not create email source: unknown kind: {kind}")
        return []
