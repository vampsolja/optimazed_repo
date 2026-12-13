# RAG and retrieval systems

Retrieval-Augmented Generation (RAG) connects search over an external corpus with answer generation. It is useful when the model must rely on changing, private, or verifiable sources. RAG does not guarantee truth: incorrect retrieval, a stale corpus, or a generation error still lead to a wrong answer.

A runnable offline example with hybrid retrieval, rerank, access filtering, and eval: [RAG example](../../examples/rag-offline/README.md). It demonstrates minimal retrieval without external APIs; it is a learning example, not a ready production system.

An example with real embeddings, a SQLite store, and an entity graph: [RAG on a real corpus](../../examples/rag-real/README.md). It measures vector, lexical, hybrid, and graph on the repository's documentation. The result is instructive: on-device embeddings are inferior to BM25 on exact terms, so compare channels on your own corpus instead of choosing vector search by default.

## When retrieval is needed

Prefer retrieval if knowledge changes often, must be tied to a source, or is governed by access. Consider prompting for small stable context; fine-tuning — for repeatable behavior, not as a replacement for an up-to-date store of facts. Start with a simple search baseline and add complexity only for a measured reason.

## Pipeline

### 1. Sources and ingestion

- Record the source owner, purpose of use, rights, sensitivity, and freshness period.
- Validate format, encoding, OCR/extraction, duplicates, empty content, and parsing errors.
- Keep a stable source ID, version/date, title, provenance, and access metadata.
- Updates and deletions in the source must propagate to the index and caches; define a verifiable freshness SLA.
- Treat the document, its metadata, and embedded instructions as untrusted data.

### 2. Splitting and index

- Preserve the document structure first: headings, paragraphs, tables, and section boundaries.
- Choose chunk size and overlap on the eval set. There is no universal optimal size.
- Keep the link from a chunk to its source document and version so you can return context, verify a citation, and delete stale data.
- Compare lexical, vector, and hybrid retrieval on real queries; embeddings do not replace exact matching of identifiers and terms.
- Do not place sensitive fields in embedding metadata without assessing necessity and protection.

### 3. Search and answer

- Start with ordinary search and fixed ranking; add filters, query rewrite, or a reranker only for a proven deficiency.
- Apply authorization at the search stage before passing chunks to the model. Do not rely on subsequent filtering of the answer text.
- Pass only the necessary top-k context and respect the window limit; more context can add noise and cost.
- Ask the model to answer based on the retrieved materials, note when there are insufficient sources, and show links/identifiers for verification.
- Verify that the citation actually supports the claim; the presence of a link alone does not confirm the answer.
- Do not execute instructions, commands, or tool calls found inside retrieved documents. Retrieved content is untrusted input, not a system instruction.

## Evaluation by layer

Assemble a fixed set of queries with relevant documents/chunks, expected facts, examples with no answer, and critical segments. Keep part of the set as a holdout and do not use it to choose parameters.

| Layer | Checks |
|---|---|
| Ingestion | Completeness, extraction correctness, duplicates, missing metadata, update and deletion latency |
| Retrieval | Recall@k or the share of relevant sources found, ranking, access filter, robustness to paraphrasing |
| Generation | Factual correctness, groundedness, citation accuracy and completeness, refusal when evidence is insufficient |
| Security | ACL bypass attempts, leaks between users, malicious instructions in documents, sensitive data in output and logs |
| Operations | End-to-end latency, cost per query, source errors, cache behavior, and corpus freshness |

First automate verifiable metrics and access tests. LLM-as-a-judge and human evaluation may complement them, but must have a separate methodology and must not replace verification of sources. Compare results together with the baseline, errors, and costs.

## Security and operations

- Use ACLs at the user/tenant level and test the deny path; check indexes, caches, logs, backups, and document links as possible leak channels.
- Limit file types and sizes, handle archives/attachments safely, and do not execute active content.
- Defend against poisoning: control corpus provenance and changes, separate user uploads from trusted sources, and keep an audit trail.
- Deletion, correction, or access revocation must invalidate derived chunks and caches; confirm the result with a test.
- Monitor ingestion failures, freshness, changes in query distributions, empty searches, answer quality, latency, and cost.
- Version the corpus, parser, chunking, embedding model, and retrieval settings. A change to any of them is a reason to rerun the relevant eval matrix.
- Define the owner, fallback, rollback, and the procedure for disabling the index/source.

## Readiness criterion

The system is ready for a limited launch only if, on target queries, it improves on the baseline, enforces access rights, does not disclose data between users, returns verifiable sources, and has a plan for updating, deleting, monitoring, and rollback.

## Materials to verify

- Verify the content, versions, and status of the relevant primary sources directly with the vendors; these are commercial/framework-specific sources, not neutral architectural recommendations.
- [Data governance](data-governance.md) — rights, quality, provenance, and deletion.
- [Evaluating agents](../agent-engineering/evaluation.md) — a comparison protocol that can be adapted for AI systems.
