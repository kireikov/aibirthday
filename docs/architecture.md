# Architecture

AIbirthday is a small multi-agent pipeline. Each role is one class; each class has one job. Execution is synchronous and linear — no frameworks, no graphs, no schedulers-of-schedulers.

## Sequence

```
cron / manual                                           you
     │                                                   │
     ▼                                                   │
┌─────────────────┐   Google People API                  │
│ ContactFetcher  │ ──────────────────▶ contacts today   │
└─────────────────┘                           │          │
                                              ▼          │
                                  ┌─────────────────┐    │
                                  │ CardGenerator   │    │
                                  │  (Claude Opus   │    │
                                  │   + adaptive    │    │
                                  │   thinking)     │    │
                                  └────────┬────────┘    │
                                           │             │
                                           ▼             │
                                  ┌─────────────────┐    │
                                  │ ApprovalAgent   │◀───┤ y / n
                                  └────────┬────────┘
                                           │ (approved only)
                                           ▼
                                  ┌─────────────────┐
                                  │ EmailSender     │ ──▶ Gmail API
                                  └────────┬────────┘
                                           │
                                           ▼
                                  ┌─────────────────┐
                                  │ ReportAgent     │ ──▶ birthday_report_YYYY-MM-DD.txt
                                  └─────────────────┘
```

## The five agents

### ContactFetcherAgent
Wraps the Google People API. Returns only contacts where **today is their birthday** *and* their note field contains `<birthday_congrats> Yes </birthday_congrats>`. The tag is a deliberate **consent gate**: only people explicitly flagged in your address book get a greeting. This matters — birthday messages are socially high-stakes, and auto-blasting every contact is worse than forgetting.

### CardGeneratorAgent
Sends a single prompt to **Claude Opus 4.6 with `thinking={"type": "adaptive"}`**. The prompt injects the recipient's display name, given name, and any notes from the contact card (minus the consent tag, which is stripped). The model is told to:
- address by first name,
- keep it 3–5 sentences,
- use personal notes to make it specific,
- avoid generic filler,
- end with a warm closing (no signature line).

The adaptive thinking budget lets the model actually reason about a few-sentence greeting when the context is rich, and skip the reasoning on a one-line card.

### ApprovalAgent
A terminal prompt. Every drafted card is displayed and the script blocks on `[y/n]`. This is **non-optional** — there is no `--yes` flag. Birthday messages are the kind of thing that, when wrong, are memorably wrong; human-in-the-loop is the whole point.

### EmailSenderAgent
Wraps the Gmail API. Sends plain-text email from `SENDER_EMAIL` (read from `.env`), subject `"Automated message from AIbirthdayAgent"`, body = approved card text. Returns the Gmail message id on success.

### ReportAgent
At the end of every run, writes a dated plain-text report of who got a card and who was skipped. Stored alongside the script as `birthday_report_YYYY-MM-DD.txt` (gitignored; never committed).

## Why the `<birthday_congrats>` tag

The design alternative — "greet everyone with a birthday today" — fails quickly:
- You have contacts whose birthday you know but don't want to greet (clients, old acquaintances, people you met once).
- You have contacts with wrong birthdays.
- You have contacts who would find an AI-generated greeting awkward.

Rather than solve this with "confirm each contact every morning" (which defeats the point), the consent tag moves the decision **to the moment you added the contact**. It's a one-time, implicit consent marker. If I want to opt-in, I add the tag; if I change my mind, I remove it. The daily script just reads.

## Why synchronous CLI, not webhooks / async / queues

This is a personal utility. It runs once a day, processes a handful of contacts, needs a terminal for approval. Any async/queue architecture would be over-engineering.

## Failure modes and how we handle them

| Failure | Behaviour |
|---|---|
| Missing `ANTHROPIC_API_KEY` | `anthropic.Anthropic()` raises at CardGenerator step; run aborts. Intentional. |
| OAuth token expired | `get_credentials()` refreshes via refresh token; prompts browser flow only if refresh fails. |
| Contact has no email | Skipped with a log line; still counted in the report. |
| Claude returns malformed content | `.get_final_message()` still returns a structured message; we pull the first `text` block. If there is no text block, the `next(...)` call raises and the run halts — we prefer failing over sending a broken card. |
| Gmail API error | `HttpError` is caught inside `GmailSender.gmail_send_message`; prints the error, returns `None`, card marked `sent=False`, surfaced in report. |
| User says `n` to approval | Card marked `approved=False`, listed in "Skipped" section of report. |

## What this intentionally doesn't do

- **No template bank.** Every card is generated fresh. Templates sound like templates.
- **No send log / idempotency.** If you run twice the same morning, approved contacts get a second card. In practice this hasn't happened because the terminal approval would catch it. If it starts mattering, a JSON log keyed by `(date, contact_id)` is a five-line add.
- **No Telegram / web approval UI.** Stays out of production-tool territory. The point is one terminal, one coffee, one morning.
- **No multilingual detection.** The prompt tells Claude to match the recipient's language from notes/name; that works without extra code.
