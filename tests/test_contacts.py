"""Tests for GooglePeopleAPI.congrats_list — pure function, no network."""
from datetime import date

from aibirthday.contacts import GooglePeopleAPI


def _today_birthday(year: int = 1985) -> dict:
    t = date.today()
    return {"year": year, "month": t.month, "day": t.day}


def _other_birthday() -> dict:
    t = date.today()
    # day tomorrow, rolls month if needed
    day = t.day + 1
    month = t.month
    if day > 28:
        day = 1
        month = (month % 12) + 1
    return {"year": 1990, "month": month, "day": day}


def test_congrats_list_matches_today_and_tag():
    api = GooglePeopleAPI()
    contacts = {
        "Alice Today": {
            "givenName": "Alice",
            "birthday": _today_birthday(),
            "email": "a@x.com",
            "notes": "<birthday_congrats> Yes </birthday_congrats> old friend",
        },
        "Bob No-Tag": {
            "givenName": "Bob",
            "birthday": _today_birthday(),
            "email": "b@x.com",
            "notes": "no tag here",
        },
        "Carol Not-Today": {
            "givenName": "Carol",
            "birthday": _other_birthday(),
            "email": "c@x.com",
            "notes": "<birthday_congrats> Yes </birthday_congrats>",
        },
        "Dan No-Birthday": {
            "givenName": "Dan",
            "birthday": None,
            "email": "d@x.com",
            "notes": "<birthday_congrats> Yes </birthday_congrats>",
        },
    }
    result = api.congrats_list(contacts)
    assert list(result.keys()) == ["Alice Today"]


def test_congrats_list_accepts_extra_whitespace_in_tag():
    api = GooglePeopleAPI()
    contacts = {
        "Eve": {
            "givenName": "Eve",
            "birthday": _today_birthday(),
            "email": "e@x.com",
            # The regex tolerates extra whitespace around 'Yes' but requires
            # the literal casing <birthday_congrats> Yes </birthday_congrats>.
            "notes": "<birthday_congrats>   Yes   </birthday_congrats>",
        }
    }
    assert list(api.congrats_list(contacts).keys()) == ["Eve"]
