# Research pipeline: sources, status, and evidence

A research agent often fails not in synthesis but in collection: it confuses missing results with a source failure, drops deduplication, invents URLs, or draws a conclusion from one weak signal. Below is a minimal pipeline that makes evidence verifiable.

## 1. Preflight

Before querying, record:

- the question, boundaries, and period;
- which sources are mandatory and which are optional;
- available credentials and what must not be logged;
- the budget for time, queries, and cost;
- the result format and required citations;
- the "enough evidence" criterion and what counts as absence of data.

Preflight must not read secrets or perform live research. It checks configuration, planned writes, and available sources. If a credentialed source is needed, obtain explicit consent.

## 2. Sources and fanout

- Formulate several subqueries rather than one general one.
- For each source, record a status from the canonical set [QUALITY](../QUALITY.md#source-status): `ok`, `no-results`, `partial`, `rate-limited`, `auth-failed`, `timeout`, `schema-drift`, `unreachable`, `skipped-unconfigured`, `error`.
- `no-results` is a successful query with zero matches. The other statuses do not prove that data does not exist.
- Limit fanout and depth; do not start endless retries.
- Deduplicate by normalized URL or stable ID, not by title.
- For each item, keep the source, date, author/organization, and extracted excerpt.

## 3. Relevance and grounding

- First check that the item is really about the entity/topic, not merely that it contains a matching word.
- For names, companies, and products, use entity grounding: profile, official source, handle.
- Separate engagement from relevance: a popular post may be off-topic.
- For recency, use the publication date, not the indexing date.
- Do not turn a weak signal into a conclusion; if the evidence is below the threshold, say so honestly.
- Do not mix primary sources, retellings, and opinions without labeling.

## 4. Evidence and citations

- Every substantive claim must have a citation to a specific item.
- In authored Markdown documents, a citation is the verification date and the claim's scope; keep external addresses outside the repository.
- Do not reconstruct a URL by guesswork; if there is no URL, use a plain label.
- For a comment, keep its permalink in machine-readable output; in Markdown, reference the source ID.
- Keep the exact quote or excerpt; mark a translation as a translation.
- Do not present a search engine summary as a primary source.
- Remove duplicate source lists unless they are required; do not remove mandatory citations.
- For JSON/machine-readable output, provide a stable schema and do not add a prose wrapper.

## 5. Synthesis and uncertainty

- Separate fact, observation, evaluation, and recommendation.
- If sources conflict, show the conflict and do not pick the convenient version.
- If the evidence is insufficient, give a short honest answer, "there is not enough data", and list what was checked.
- Do not call a source "silent" if it is `partial` or `error`; state the real status.
- Do not add conclusions that do not follow from the collected items.
- Keep a reference to the evidence for later review.

## 6. Cache and follow-up

- Cache results with a TTL and a source version; do not reuse a stale answer without marking it.
- For follow-up, use existing findings unless the user asks for fresh research.
- A freshness check must explicitly update the date and source.
- When a source changes, invalidate the related conclusions, not just the text.

## 7. Security and privacy

- Do not log API keys, cookies, or full private pages.
- Browser cookies require explicit consent; do not read them in preflight.
- Do not send personal data or closed documents to an external provider without permission.
- Do not publish a research artifact if it may contain private data.
- Check redirects, URLs, and source reputation; treat pages as untrusted input.

## 8. Checklist

- [ ] The question, period, and sufficiency criterion are recorded.
- [ ] Sources and their statuses are recorded.
- [ ] `no-results` is separated from partial/error.
- [ ] Deduplication by stable ID/URL.
- [ ] Entity grounding and recency are checked.
- [ ] Citations point to a specific item.
- [ ] Contradictions and uncertainty are shown.
- [ ] Secrets and private data did not reach the output.
- [ ] Follow-up does not present old data as fresh.

Related material: [fact-verification skill](../../.opencode/skills/fact-verification/SKILL.md), [RAG and retrieval](../ai-engineering/rag-systems.md), [content quality](../QUALITY.md), [subagent workflow](subagent-workflow.md).
