import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build

from app.config import settings

from .gmail_parser import extract_body
from .schemas import EmailRead


class GmailEmailSource:
    def __init__(self):
        self._source = settings.google_source
        self._credentials = self.auth()
        self._service: Resource = build("gmail", "v1", credentials=self._credentials)

    def auth(self) -> Credentials:
        credentials: Credentials | None = None

        if os.path.exists("token.json"):
            credentials = Credentials.from_authorized_user_file(
                "token.json", self._source
            )
        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    "credentials.json", self._source
                )
                credentials = flow.run_local_server(port=0)

        with open("token.json", "w") as token:
            token.write(credentials.to_json())

        return credentials

    def _message_list(self, items: int) -> list[dict]:
        results = (
            self._service.users()
            .messages()
            .list(userId="me", labelIds=["INBOX"], maxResults=items)
            .execute()
        )
        return results.get("messages", [])

    def _get_message(self, message_id: str) -> dict:
        return (
            self._service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )

    def load(self, items: int = 10) -> list[EmailRead]:
        gmail_messages: list[dict] = self._message_list(items)
        emails: list[EmailRead] = []

        for index, message_ref in enumerate(gmail_messages, start=1):
            message = self._get_message(message_ref["id"])
            emails.append(
                EmailRead(
                    id=index,
                    sender=next(
                        mess["value"]
                        for mess in message["payload"]["headers"]
                        if mess["name"] == "From"
                    ),
                    subject=next(
                        mess["value"]
                        for mess in message["payload"]["headers"]
                        if mess["name"] == "Subject"
                    ),
                    body=extract_body(message["payload"]),
                    is_read=False,
                )
            )

        return emails
