---
name: viral-trend-analysis
description: Research what short-form video is currently doing well and turn it into a production brief. Use before scripting a viral or short-form video.
version: 0.1.0
---

# Viral Trend Analysis

Turn observations into a brief. The output is a set of patterns with evidence, not
a list of "hot sounds".

## Output shape

Write to `research/trends/<slug>.md`:

```markdown
# Trends — <topic> — <date>

## Observed patterns
- **Pattern** — what it is, how it appeared in the sources, how many sources.
  - Source: <url>
  - Confidence: high | medium | low

## Hook structures that recurred
## Caption/typography patterns
## Pacing (cuts per second, shot length)
## Audio patterns
## What did NOT work
## Open questions
```

Then convert to `projects/<slug>/brief.md` via the `video-production` skill.

## Rules

1. **Never fabricate metrics.** No invented view counts, engagement rates or "this
   got 2M views". Report only what a source shows, and cite it.
2. **Cite every observation** with a URL. An uncited claim is not a finding.
3. **Record negatives.** "This pattern appeared once across six samples" is more
   useful than a list of things that happened to be popular.
4. **Confidence labels.** With 2-3 sources, label medium at best. With one source
   that is your own guess, do not publish it as a trend.
5. **Prefer structural patterns** (hook shape, pacing, caption grammar) over
   topic-specific ones. A structural pattern survives a change of subject.

## Where to look

- The platform's own trending surfaces, saved as screenshots or notes with dates.
- Creator posts that are cited by other creators (secondary evidence).
- The project's own `research/performance/` directory — what worked in *our*
   previous videos is the strongest evidence we have. Check it first.

## From trends to a brief

A brief needs more than a trend. It needs:

1. **Target viewer** — who, and what they already know.
2. **Hook** — the first 3 seconds, stated as a concrete line or visual.
3. **Promise** — what the viewer gets by the end.
4. **Proof** — why they should believe it (source, demo, data).
5. **Format** — aspect, duration, platform.
6. **Pattern basis** — which trend findings this borrows, and their confidence.

If a finding is low-confidence, do not build the whole video on it.
