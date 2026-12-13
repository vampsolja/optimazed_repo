# Offline hybrid RAG example

A retrieval example without runtime dependencies: the Python standard library and local Markdown documents. It demonstrates hybrid search, rerank, access filtering, graph expansion over explicit links, and eval — without external APIs or embeddings.

## What is inside

- `rag.py` — corpus loading, lexical TF-IDF, character n-gram vector proxy, RRF fusion, rerank, graph expansion, answer extraction, and a CLI.
- `data/` — synthetic documents for the fictional "Swallow" system; one document is marked `access: internal`.
- `eval_questions.json` — 12 questions: answers, refusals, and access checks.
- `eval_rag.py` — recall@3, MRR, answer/refusal accuracy, and access violations.
- Tests — `tests/test_rag_example.py` and `tests/test_rag_eval.py` in the repository root.

The data is fictional. The corpus contains no real secrets, personal data, prices, or external addresses.

## Running

```bash
python3 examples/rag-offline/rag.py "What is the timeout for a vector index request?"
```

Output:

```text
A vector index request is limited to two seconds.

Sources:
- limits.md — Timeouts (score 1.000)
- runbook.md — Index degradation (score 0.798)
- architecture.md — Data flow (score 0.783)
```

Role, JSON, and a custom corpus:

```bash
python3 examples/rag-offline/rag.py --role public "What is the access code for the closed environment?"
python3 examples/rag-offline/rag.py --json "What should we do when the index degrades?"
python3 examples/rag-offline/rag.py --data path/to/markdown "Your question"
```

With `--role public`, documents marked `access: internal` are excluded from the candidates. The public answer may be less precise or missing, but internal text is never quoted.

If there are no matches, the example honestly answers "No answer found in the corpus" and returns exit code 1.

## Eval

```bash
python3 examples/rag-offline/eval_rag.py
```

Actual result on the synthetic set:

```text
Questions: 12  passed: 12  failed: 0
Recall@3: 1.00  MRR: 1.00  answer accuracy: 1.00  refusal accuracy: 1.00  access violations: 0
```

A question contains `id`, `question`, `role`, `expected_sources`, `answer_contains`, `expect_refused`, and an optional `forbidden_contains`. The harness checks whether the source is in the top 3, whether answer fragments are present, the expected refusal, the absence of forbidden strings, and the absence of internal sources for the `public` role. Exit 1 means a regression; exit 2 means a format error.

## How it works

1. Each `*.md` file is parsed into frontmatter (`access`, `related`) and sections by `##` headings.
2. Lexical channel: word-level TF-IDF with English stopwords and optional normalization of Russian word endings.
3. Vector channel: TF-IDF over character trigrams — a deterministic proxy, not trained embeddings.
4. Reciprocal Rank Fusion combines both rankings.
5. Rerank blends the fused score, query term coverage, and section-title match.
6. Graph expansion adds one hop over explicit `related:` links between documents.
7. The answer is a sentence from the best section; below the relevance threshold, no answer is returned.

## Security and limitations

- The role is checked before ranking and filters chunks; tests confirm that `public` returns no internal source and no access-code leak.
- The role is a CLI flag, not authentication; in production, permissions must come from a trusted context, not from the user request.
- Documents are treated as untrusted data. The example extracts text and does not execute instructions found in retrieved fragments.
- Character n-grams are not semantic embeddings: synonyms and paraphrases are handled worse; there is no trained model or external vector database.
- Graph expansion is one hop over explicit links, not entity GraphRAG with entity extraction.
- The answer is extracted, not generated: a human or a separate eval checks coherence and completeness.
- The corpus and 12 questions are small and synthetic; 1.00 does not transfer to real documents.
- There is no incremental index update, cache, or latency measurement; those are topics in the [RAG and retrieval guide](../../docs/ai-engineering/rag-systems.md).

## Verification

```bash
python3 -m unittest tests.test_rag_example tests.test_rag_eval -v
```

Back to the product: [AI SDLC Control Plane](../../docs/sdlc/README.md).
