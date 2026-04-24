import os.path
import re
from datetime import date

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/contacts.readonly", "https://www.googleapis.com/auth/gmail.compose"]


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


class GooglePeopleAPI:
    """Module for fetching contact data from Google People API."""

    def getcontactlist(self, credentials):
        """
        Fetch contacts from Google Contacts and return as a dictionary.

        Args:
            credentials: A google.oauth2.credentials.Credentials object.
                         Use get_credentials() to obtain one.

        Returns:
            dict keyed by contact display name, each value containing:
                - givenName (str or None)
                - birthday  (dict with 'year'/'month'/'day' keys, or None)
                - email     (str or None)
                - notes     (str or None)

        Raises:
            HttpError: if the API request fails.
        """
        service = build(serviceName="people", version="v1", credentials=credentials)

        results = (
            service.people()
            .connections()
            .list(
                resourceName="people/me",
                pageSize=1000,
                personFields="names,birthdays,emailAddresses,biographies",
            )
            .execute()
        )

        contacts = {}

        for person in results.get("connections", []):
            names = person.get("names", [])
            if not names:
                continue

            display_name = names[0].get("displayName")
            if not display_name:
                continue

            birthdays = person.get("birthdays", [])
            emails = person.get("emailAddresses", [])
            notes = person.get("biographies", [])

            contacts[display_name] = {
                "givenName": names[0].get("givenName"),
                "birthday": birthdays[0].get("date") if birthdays else None,
                "email": emails[0].get("value") if emails else None,
                "notes": notes[0].get("value") if notes else None,
            }

        return contacts

    def congrats_list(self, contacts):
        """
        Filter contacts whose birthday is today and have '<birthday_congrats> Yes </birthday_congrats>' in their notes.

        Args:
            contacts: dict returned by getcontactlist().

        Returns:
            dict with the same structure as contacts, containing only matching entries.
        """
        today = date.today()
        result = {}

        for name, info in contacts.items():
            birthday = info.get("birthday")
            notes = info.get("notes") or ""

            if not birthday:
                continue

            bday_month = birthday.get("month")
            bday_day = birthday.get("day")
            if bday_month != today.month or bday_day != today.day:
                continue

            if re.search(r"<birthday_congrats>\s*Yes\s*</birthday_congrats>", notes):
                result[name] = info

        return result


if __name__ == "__main__":
    creds = get_credentials()
    api = GooglePeopleAPI()
    contact_list = api.getcontactlist(creds)
    congrats = api.congrats_list(contact_list)
    print(f"Birthday contacts for today ({date.today().strftime('%B %d')}):")
    for name, info in congrats.items():
        print(f"{name}: {info}")
