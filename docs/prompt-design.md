# Prompt design

The full prompt is assembled in `CardGeneratorAgent.generate()`. It has no system-prompt layer, no few-shot exemplars, no chain-of-thought scaffolding — Claude Opus 4.6 with adaptive thinking handles the reasoning implicitly. The single user-turn prompt does all the work.

## The prompt, annotated

```
Write a warm, sincere, personalized birthday greeting card.
```
**1. Verb and register set upfront.** "warm, sincere, personalized" — three adjectives Claude actually honours. Drop any of them and output quality degrades (tested informally; dropping "personalized" was the most destructive).

```
Recipient full name: {display_name}. First name: {given_name}. [Personal notes: {clean_notes}]
```
**2. Context injection.** Notes come from the Google contact's "biography" field. The `<birthday_congrats> Yes </birthday_congrats>` marker is stripped before injection so it never appears in the output.

```
Guidelines:
- Address the recipient by their first name
- Keep it personal and heartfelt (3–5 sentences)
- Use any personal notes to make it specific to them
- Avoid generic filler phrases
- End with a warm closing (no signature line needed)
```
**3. Five rules, ordered by how often they were broken in early runs.**
1. Name handling first — Claude otherwise defaults to "Dear recipient".
2. Length budget — counters the model's tendency to ramble when given personal notes.
3. Explicit "use the notes" — without it, the model often wrote a generic card despite seeing the notes.
4. "Avoid generic filler" — directly targets "wishing you all the best / many happy returns" class phrases.
5. "No signature line" — the pipeline appends nothing; Claude otherwise invents a sender.

## Why no explicit language rule

Claude infers the recipient's language from display name + notes. Tested with Russian, English, and mixed-language notes; it picks the right language without a rule. Adding one made output slightly worse (the model over-explains the choice).

## Why adaptive thinking

`thinking={"type": "adaptive"}` tells Opus to spend reasoning tokens proportional to the task. For a bare-bones contact (just a name) this is near-zero; for one with rich notes ("loves cycling, ex-colleague, moved to Lisbon last year") the model actually reasons about which details to foreground before writing. Flat-budget thinking (`{"type": "enabled", "budget_tokens": N}`) was worse at both ends — wasteful when thin, cramped when rich.

## What I'd eval next

No formal eval harness exists yet. If I were building one for v0.2:

- Fixture of 20 representative contacts across language, relation type, and note richness.
- For each, three sampled generations.
- Score on:
  - Length compliance (3–5 sentences): binary
  - Language match: binary
  - Specificity: does the greeting reference anything from the notes? (Claude as a judge, rubric-scored)
  - Generic-phrase count: integer (regex-match against a watchlist)
- Store results per prompt revision; compare.

This is on the roadmap but not blocking v0.1 — the approval step is a manual eval gate.
