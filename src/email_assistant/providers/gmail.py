from __future__ import annotations

import base64
from email.message import EmailMessage as MimeEmailMessage
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from email_assistant.config import get_settings

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
]


class GmailProviderError(RuntimeError):
    pass


class GmailProvider:
    def __init__(self):
        self.settings = get_settings()

    def list_unread(self, limit: int = 10) -> list[dict[str, Any]]:
        service = self._service()
        response = (
            service.users()
            .messages()
            .list(userId="me", q="is:unread", maxResults=max(1, min(limit, 50)))
            .execute()
        )
        messages = response.get("messages", [])
        return [self._message_summary(service, item["id"]) for item in messages]

    def create_draft(self, to: str, subject: str, body: str) -> str:
        service = self._service()
        message = MimeEmailMessage()
        message["To"] = to
        message["Subject"] = subject
        message.set_content(body)
        encoded = base64.urlsafe_b64encode(message.as_bytes()).decode()
        draft = (
            service.users()
            .drafts()
            .create(userId="me", body={"message": {"raw": encoded}})
            .execute()
        )
        return draft["id"]

    def _service(self):
        credentials = self._credentials()
        return build("gmail", "v1", credentials=credentials)

    def _credentials(self):
        token_path = Path(self.settings.google_token_file)
        client_secret_path = Path(self.settings.google_client_secret_file)
        credentials = None

        if token_path.exists():
            credentials = Credentials.from_authorized_user_file(str(token_path), SCOPES)

        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())

        if not credentials or not credentials.valid:
            if not client_secret_path.exists():
                raise GmailProviderError(
                    "Missing Gmail OAuth client file. Create credentials/client_secret.json "
                    "or update GOOGLE_CLIENT_SECRET_FILE in .env."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_path), SCOPES)
            credentials = flow.run_local_server(port=0)
            token_path.parent.mkdir(parents=True, exist_ok=True)
            token_path.write_text(credentials.to_json(), encoding="utf-8")

        return credentials

    @staticmethod
    def _message_summary(service, message_id: str) -> dict[str, Any]:
        message = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="metadata")
            .execute()
        )
        raw_headers = message.get("payload", {}).get("headers", [])
        headers = {item["name"].lower(): item["value"] for item in raw_headers}
        return {
            "id": message_id,
            "from": headers.get("from", ""),
            "subject": headers.get("subject", ""),
            "snippet": message.get("snippet", ""),
        }
