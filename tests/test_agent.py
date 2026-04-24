"""Tests for ReportAgent and ApprovalAgent — pure, no network."""
from datetime import date
from io import StringIO
from unittest.mock import patch

from aibirthday.agent import ApprovalAgent, GreetingCard, ReportAgent


def _card(name: str, sent: bool = True, approved: bool = True) -> GreetingCard:
    return GreetingCard(
        recipient_name=name,
        given_name=name.split()[0],
        email=f"{name.replace(' ', '').lower()}@example.com",
        card_text=f"Happy birthday, {name}! Wishing you a great year.",
        approved=approved,
        sent=sent,
    )


def test_report_counts_sent_vs_skipped():
    cards = [
        _card("Alice", sent=True),
        _card("Bob", sent=False, approved=False),
        _card("Carol", sent=True),
    ]
    report = ReportAgent().generate(cards, date(2026, 4, 24))
    assert "Total birthday contacts today : 3" in report
    assert "Cards sent                    : 2" in report
    assert "Cards skipped / not approved  : 1" in report
    assert "Alice" in report and "Carol" in report
    assert "Bob" in report  # appears under Skipped


def test_report_empty_when_no_cards():
    report = ReportAgent().generate([], date(2026, 4, 24))
    assert "Total birthday contacts today : 0" in report


def test_approval_approves_on_y():
    card = _card("Alice")
    with patch("builtins.input", side_effect=["y"]), patch("sys.stdout", new=StringIO()):
        assert ApprovalAgent().request_approval(card) is True


def test_approval_rejects_on_n():
    card = _card("Alice")
    with patch("builtins.input", side_effect=["n"]), patch("sys.stdout", new=StringIO()):
        assert ApprovalAgent().request_approval(card) is False


def test_approval_reprompts_on_garbage_then_approves():
    card = _card("Alice")
    with patch("builtins.input", side_effect=["wat", "?", "y"]), patch("sys.stdout", new=StringIO()):
        assert ApprovalAgent().request_approval(card) is True
