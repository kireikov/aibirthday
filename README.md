# 🎂 aibirthday

> A daily multi-agent pipeline that drafts, approves, and sends personalised birthday greetings via Gmail using Claude Opus with adaptive thinking.
>
> Five agents, five jobs. Human-in-the-loop by design. The consent mechanism is a tag on the Google contact, not a daily confirmation.

---

## What it does

Every morning:

1. **ContactFetcherAgent** pulls today's birthdays from Google Contacts — but only those explicitly flagged with `<birthday_congrats> Yes </birthday_congrats>` in their notes.
2. **CardGeneratorAgent** drafts a personalised greeting with Claude Opus 4.6 + adaptive thinking, using any notes on the contact.
3. **ApprovalAgent** shows each draft in the terminal and asks `[y/n]`. You confirm or skip.
4. **EmailSenderAgent** sends approved cards from your Gmail.
5. **ReportAgent** writes a dated plain-text report of who got a card and who didn't.

Net: you never miss a birthday, but every message that goes out is still your call.

---

## Why the consent tag matters

The design alternative — "greet everyone with a birthday today" — fails quickly. Some contacts you don't actually want to greet. Some birthdays are wrong. Some recipients would find an AI greeting awkward.

Rather than ask you to confirm every contact every morning (which defeats the point), the tag moves the decision **to when you added the contact**. If you want to include someone, you add `<birthday_congrats> Yes </birthday_congrats>` to their notes in Google Contacts. The daily script just reads the flag.

This is a small detail that makes the system actually usable.

---

## Quick start

### Prerequisites
- Python 3.11+
- A Google Cloud project with **People API** and **Gmail API** enabled
- An Anthropic API key (Claude Opus 4.6)
- A Gmail address you want to send from

### 1. Clone and install
```bash
git clone https://github.com/kireikov/aibirthday.git
cd aibirthday
python -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env
```

Fill in `.env`:
```env
ANTHROPIC_API_KEY=sk-ant-...
SENDER_EMAIL=you@example.com
```

### 2. Google OAuth

1. Google Cloud Console → APIs & Services → Credentials → **Create OAuth client ID** (type: Desktop app).
2. Download the JSON and save it as `credentials.json` in the repo root.
3. Make sure both **People API** and **Gmail API** are enabled for the project.

### 3. Tag the contacts you want greeted

In Google Contacts, open anyone you want to send a card to and add this to their **Notes** field:

```
<birthday_congrats> Yes </birthday_congrats>
```

You can also add context Claude should use, e.g.:

```
<birthday_congrats> Yes </birthday_congrats>
Ex-colleague at Acme. Cyclist. Moved to Lisbon in 2025.
```

### 4. Run
```bash
aibirthday
```

First run triggers a browser OAuth flow (creates `token.json`). Subsequent runs are non-interactive except for the `[y/n]` approval prompts.

### 5. Schedule (optional)

`crontab -e` and add:
```
0 9 * * * cd /path/to/aibirthday && .venv/bin/python -m aibirthday
```

Note: the script is interactive on approval. Your terminal must be open for the scheduled run to complete. A non-interactive / Telegram-approval flow is on the roadmap.

---

## Project layout

```
aibirthday/
├── README.md  LICENSE  .env.example  .gitignore  pyproject.toml
├── .github/workflows/ci.yml
├── src/aibirthday/
│   ├── __init__.py
│   ├── __main__.py         # CLI entry
│   ├── agent.py            # 5 agents + BirthdayAgent orchestrator
│   ├── contacts.py         # Google People API adapter
│   └── mailer.py           # Gmail API sender
├── tests/                  # pytest suite (no network, no Google deps used)
└── docs/
    ├── architecture.md     # Full design walkthrough
    └── prompt-design.md    # The one-prompt design, annotated
```

---

## Design in one page

See [`docs/architecture.md`](docs/architecture.md) for the sequence diagram, agent responsibilities, failure-mode matrix, and the reasoning behind the consent tag.

See [`docs/prompt-design.md`](docs/prompt-design.md) for the annotated prompt — five rules ordered by how often they were broken in early runs, and why adaptive thinking beat flat-budget thinking.

---

## What's deliberately not here

- **No template bank.** Every card is generated fresh. Templates sound like templates.
- **No send-log idempotency.** Re-running in the same morning would prompt again (caught by human approval). Will be a five-line add if it starts mattering.
- **No Telegram / web approval UI.** Terminal is fine for a one-coffee morning ritual.
- **No multilingual detection.** Claude handles this from name/notes without extra code.

Roadmap items live in [`docs/architecture.md`](docs/architecture.md).

---

## About

Built by [Andrey Kireykov](https://github.com/kireikov) — product manager with 20 years of experience, building AI products end-to-end. Part of an AI-PM portfolio alongside [study-vault-template](https://github.com/kireikov/study-vault-template) and [airesearch](https://github.com/kireikov/airesearch).

## License

MIT — see [LICENSE](LICENSE).
