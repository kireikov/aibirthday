import os
import os.path
import base64

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from email.message import EmailMessage

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # pragma: no cover
    pass

SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose", 
    "https://www.googleapis.com/auth/contacts.readonly"
]

# Sender email is read from env so the code can be public without baking in
# a personal address. Set SENDER_EMAIL=you@example.com in .env (or export).
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "me")


def get_credentials(credentials_file="credentials.json", token_file="token.json"):
    """Load or refresh OAuth credentials, prompting login if needed."""
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_file, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_file, "w") as token:
            token.write(creds.to_json())
    return creds


class GmailSender:
    """Module for sending emails via the Gmail API."""

    def __init__(self, credentials):
        """
        Args:
            credentials: A google.oauth2.credentials.Credentials object.
                         Use get_credentials() to obtain one.
        """
        self._service = build("gmail", "v1", credentials=credentials)

    def gmail_send_message(self, message_recipient: str, message_content: str):
        """
        Send an email via Gmail API.

        Args:
            message_recipient: Recipient email address.
            message_content:   Plain-text body of the email.

        Returns:
            The sent Message resource dict (contains 'id'), or None on failure.

        Raises:
            HttpError: if the API request fails.
        """
        message = EmailMessage()
        message.set_content(message_content)
        message["To"] = message_recipient
        message["From"] = SENDER_EMAIL
        message["Subject"] = "Automated message from AIbirthdayAgent"

        encoded_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

        try:
            sent = (
                self._service.users()
                .messages()
                .send(userId="me", body={"raw": encoded_message})
                .execute()
            )
            print(f"Sent message Id: {sent['id']}")
            return sent
        except HttpError as error:
            print(f"An error occurred: {error}")
            return None


if __name__ == "__main__":
    ...