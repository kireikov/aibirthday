#!/usr/bin/env python3
"""
birthdayAgent.py — AI-powered birthday greeting card agent.

Multi-agent architecture
────────────────────────
  ContactFetcherAgent  — retrieves today's birthday contacts via Google People API
                         (only contacts tagged <birthday_congrats> Yes </birthday_congrats>)
  CardGeneratorAgent   — drafts personalized cards with Claude Opus 4.6
  ApprovalAgent        — presents each card for human approval before sending
  EmailSenderAgent     — delivers approved cards via Gmail API (gmailSender.py)
  ReportAgent          — writes a daily delivery report to disk

Environment variables (required)
──────────────────────────────────
  ANTHROPIC_API_KEY    Claude API key

Daily scheduling (macOS / Linux)
──────────────────────────────────
  Run once to register the job:

      crontab -e

  Add this line (adjust paths as needed):

      0 9 * * * /Library/Frameworks/Python.framework/Versions/3.13/bin/python3 \
          /Volumes/KINGSTON/VSCProjects/AIagents/birthdayAgent.py

  The script is interactive — it pauses for approval before sending each card,
  so your terminal must be open at run time (or run it manually each morning).
"""

import os
import re
from dataclasses import dataclass
from datetime import date
from typing import Optional

import anthropic

from .contacts import GooglePeopleAPI
from .mailer import GmailSender, get_credentials


# ── Data model ────────────────────────────────────────────────────────────────

@dataclass
class GreetingCard:
    recipient_name: str
    given_name: str
    email: str
    card_text: str = ""
    approved: bool = False
    sent: bool = False


# ── Sub-agents ────────────────────────────────────────────────────────────────

class ContactFetcherAgent:
    """
    Fetches all Google contacts and returns only those who:
      - have a birthday matching today (month + day)
      - have <birthday_congrats> Yes </birthday_congrats> in their notes
    """

    def __init__(self):
        self._api = GooglePeopleAPI()

    def fetch(self, credentials) -> dict:
        print("Fetching contacts from Google Contacts...")
        all_contacts = self._api.getcontactlist(credentials)
        return self._api.congrats_list(all_contacts)


class CardGeneratorAgent:
    """
    Generates a warm, personalized birthday greeting card for each contact
    using Claude Opus 4.6 with adaptive thinking.

    The <birthday_congrats> tag is stripped from the notes before they are
    passed to the model so it does not appear in the generated text.
    """

    _CONGRATS_TAG = re.compile(
        r"<birthday_congrats>\s*Yes\s*</birthday_congrats>", re.IGNORECASE
    )

    def __init__(self):
        self._client = anthropic.Anthropic()

    def generate(self, display_name: str, given_name: str, notes: Optional[str]) -> str:
        clean_notes = self._CONGRATS_TAG.sub("", notes or "").strip()

        context = f"Recipient full name: {display_name}. First name: {given_name}."
        if clean_notes:
            context += f" Personal notes from contact card: {clean_notes}"

        with self._client.messages.stream(
            model="claude-opus-4-6",
            max_tokens=1024,
            thinking={"type": "adaptive"},
            messages=[{
                "role": "user",
                "content": (
                    "Write a warm, sincere, personalized birthday greeting card.\n\n"
                    f"{context}\n\n"
                    "Guidelines:\n"
                    "- Address the recipient by their first name\n"
                    "- Keep it personal and heartfelt (3–5 sentences)\n"
                    "- Use any personal notes to make it specific to them\n"
                    "- Avoid generic filler phrases\n"
                    "- End with a warm closing (no signature line needed)"
                ),
            }],
        ) as stream:
            final = stream.get_final_message()

        return next(b.text for b in final.content if b.type == "text")


class ApprovalAgent:
    """
    Displays each generated greeting card and asks the user to approve or skip
    before it is sent. Execution blocks here until the user responds.
    """

    def request_approval(self, card: GreetingCard) -> bool:
        print("\n" + "═" * 64)
        print(f"  To : {card.recipient_name} <{card.email}>")
        print("─" * 64)
        print(card.card_text)
        print("═" * 64)
        while True:
            answer = input("  Send this card? [y/n]: ").strip().lower()
            if answer in ("y", "n"):
                return answer == "y"
            print("  Please enter y or n.")


class EmailSenderAgent:
    """
    Sends a GreetingCard via the Gmail API (gmailSender.GmailSender).
    """

    def __init__(self, credentials):
        self._gmail = GmailSender(credentials)

    def send(self, card: GreetingCard) -> bool:
        result = self._gmail.gmail_send_message(
            message_recipient=card.email,
            message_content=card.card_text,
        )
        return result is not None


class ReportAgent:
    """
    Generates a plain-text daily delivery report listing every processed card,
    its greeting text preview, and whether it was sent or skipped.
    Saves the report to a dated file alongside this script.
    """

    def generate(self, cards: list[GreetingCard], report_date: date) -> str:
        sent = [c for c in cards if c.sent]
        skipped = [c for c in cards if not c.sent]

        lines = [
            f"Birthday Greeting Report — {report_date.strftime('%B %d, %Y')}",
            "═" * 64,
            f"  Total birthday contacts today : {len(cards)}",
            f"  Cards sent                    : {len(sent)}",
            f"  Cards skipped / not approved  : {len(skipped)}",
            "",
        ]

        if sent:
            lines.append("Sent cards:")
            for card in sent:
                lines.append(f"  • {card.recipient_name} <{card.email}>")
                preview = card.card_text[:140].replace("\n", " ").strip()
                lines.append(f"    \"{preview}…\"")
                lines.append("")

        if skipped:
            lines.append("Skipped / not approved:")
            for card in skipped:
                lines.append(f"  • {card.recipient_name} <{card.email}>")

        return "\n".join(lines)

    def save(self, report: str, report_date: date) -> str:
        filename = f"birthday_report_{report_date.strftime('%Y-%m-%d')}.txt"
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
        with open(path, "w") as fh:
            fh.write(report)
        return path


# ── Orchestrator ──────────────────────────────────────────────────────────────

class BirthdayAgent:
    """
    Orchestrates the full daily birthday greeting workflow:

      1. ContactFetcherAgent  → get today's flagged birthday contacts
      2. CardGeneratorAgent   → draft a personalised greeting for each
      3. ApprovalAgent        → confirm each card with the user
      4. EmailSenderAgent     → deliver approved cards
      5. ReportAgent          → write and print the daily summary
    """

    def __init__(self):
        creds = get_credentials()

        self._contact_fetcher = ContactFetcherAgent()
        self._card_generator = CardGeneratorAgent()
        self._approval = ApprovalAgent()
        self._email_sender = EmailSenderAgent(creds)
        self._reporter = ReportAgent()
        self._creds = creds

    def run(self) -> None:
        today = date.today()
        print(f"\nBirthdayAgent — {today.strftime('%B %d, %Y')}")
        print("─" * 64)

        birthday_contacts = self._contact_fetcher.fetch(self._creds)

        if not birthday_contacts:
            print("No birthday contacts flagged for today. Nothing to do.")
            return

        print(f"Found {len(birthday_contacts)} birthday contact(s) for today.")

        cards: list[GreetingCard] = []

        for name, info in birthday_contacts.items():
            email = info.get("email")
            if not email:
                print(f"\nSkipping {name}: no email address on file.")
                continue

            given_name = info.get("givenName") or name.split()[0]
            notes = info.get("notes")

            # Step 1 — generate personalised card
            print(f"\nGenerating card for {name}...")
            card = GreetingCard(
                recipient_name=name,
                given_name=given_name,
                email=email,
                card_text=self._card_generator.generate(name, given_name, notes),
            )

            # Step 2 — ask user to approve before sending
            card.approved = self._approval.request_approval(card)

            # Step 3 — send if approved
            if card.approved:
                print(f"  Sending to {email}... ", end="", flush=True)
                card.sent = self._email_sender.send(card)
                print("sent." if card.sent else "FAILED.")
            else:
                print("  Skipped.")

            cards.append(card)

        # Step 4 — generate and save report
        if cards:
            report = self._reporter.generate(cards, today)
            report_path = self._reporter.save(report, today)
            print("\n" + "═" * 64)
            print(report)
            print(f"\nReport saved → {report_path}")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    BirthdayAgent().run()
