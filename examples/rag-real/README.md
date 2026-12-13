# RAG on a real corpus

A retrieval example with real embeddings, a persistent vector store and an entity graph. The corpus is the real `docs/ai-engineering` documentation, not synthetic documents. The Python part uses only the standard library; the local embedding provider runs on device via Apple `NLContextualEmbedding` and Swift.

This is a supplement to the [offline example](../rag-offline/README.md): that one shows minimal hybrid retrieval without embeddings, while this one shows a real model, a SQLite index and measurement on real queries.

## What is inside

- `embedder.swift` — on-device contextual embeddings: detects the script, averages token vectors, normalizes the result. No network is used.
- `embedders.py` — providers: Apple on-device and an OpenAI-compatible endpoint, configurable only through environment variables.
- `corpus.py` — splitting Markdown by headings and rule-based entity extraction.
- `store.py` — SQLite storage of vectors (`float32`), exact cosine search, BM25 with prefix truncation, English stopwords and an entity relation graph.
- `rag.py` — CLI: `index`, `query`, `eval`, `stats`.
- `eval_questions.json` — 14 questions about the real documentation.
- Tests — `tests/test_rag_real.py` in the repository root.

## Running

```bash
python3 examples/rag-real/rag.py index --corpus docs/ai-engineering --db work/rag-real.sqlite3
python3 examples/rag-real/rag.py query "How to defend against prompt injection?" --db work/rag-real.sqlite3 --mode hybrid
python3 examples/rag-real/rag.py eval --db work/rag-real.sqlite3
python3 examples/rag-real/rag.py stats --db work/rag-real.sqlite3
```

The index is created in `work/`, which is not committed. To rebuild it, add `--rebuild`. `query --json` and `eval --json` return machine-readable output.

Search modes:

| Mode | What it does |
|---|---|
| `vector` | cosine similarity over embeddings |
| `lexical` | BM25 over words with suffix truncation |
| `hybrid` | weighted combination of vector and lexical; the default mode |
| `graph` | hybrid plus a small boost for chunks connected to query entities |

`eval` exits with code 1 if `hybrid` has misses. The `--strict` flag requires zero misses for all modes.

## Measured result

Corpus: `docs/ai-engineering`, 251 chunks, 185 entities, 1016 relations. Embedding: 512 dimensions, Apple `NLContextualEmbedding`, macOS 14+, Apple Silicon. Measured on 12.12.2026 against 14 questions:

| Mode | hit@1 | hit@3 | MRR |
|---|---|---|---|
| vector | 0.07 | 0.29 | 0.17 |
| lexical | 0.71 | 1.00 | 0.84 |
| hybrid | 0.57 | 1.00 | 0.77 |
| graph | 0.64 | 1.00 | 0.80 |

The conclusion is honest: on English technical documentation with exact terms, BM25 is stronger than on-device embeddings. Hybrid keeps hit@3 at 1.00 but does not improve ranking over lexical, and `graph` recovers part of the gap. The vector channel suffers from averaging contextual vectors and from the model's weak suitability for retrieval; quality requires a specialized embedding provider. The numbers depend on the macOS model version and the corpus — re-check them after changes.

The graph is most useful for queries about specific APIs, identifiers and related terms; its boost is intentionally small so as not to override lexical and vector evidence.

## Architecture

1. `corpus.py` reads Markdown, keeps the heading path and splits text at section boundaries.
2. `embedders.py` obtains one normalized vector per chunk.
3. `store.py` writes vectors and metadata to SQLite and builds the `mentions` and `relations` tables.
4. `rag.py` searches for candidates, merges the channels and computes hit@k and MRR against the expected sources.

Entities are extracted from code spans, acronyms, CamelCase, Latin and Cyrillic phrases starting with capital letters, as well as frequent Cyrillic words and bigrams. This is statistics and regular expressions, not a trained NER: there is no entity resolution, coreference or entity typing.

## Limitations

- The local provider requires macOS 14+, Swift and Apple Silicon; on other platforms, use the remote provider.
- Search is exact (`O(n)` over chunks), without ANN. Large corpora need sqlite-vec, pgvector or a dedicated vector DB.
- There is no reranker, answer generation, ACL, PII filtering or corpus freshness control.
- The eval is small: 14 questions, one corpus. It is a check of the mechanics and a baseline, not a production benchmark.
- Rule-based entities and suffix truncation can be wrong; that is why the channels and modes are measured separately.
- Documents are treated as untrusted data. The example does not execute instructions from retrieved text and does not call tools based on its content.

## Remote provider

For quality, you can connect an OpenAI-compatible embeddings endpoint. Set `RAG_EMBEDDING_BASE_URL`, `RAG_EMBEDDING_MODEL` and `RAG_EMBEDDING_API_KEY`, then pass `--embedder remote` to `index`, `query` and `eval`. The base URL must use `https` or loopback `http`; keys are not stored in the repository. The index is bound to the model and dimensionality: after changing the provider, rebuild it with `--rebuild`.
