---
related: runbook.md
---
# Limits

## Timeouts

A vector index request is limited to two seconds. Answer generation is limited to 30 seconds. On timeout, one retry is performed.

## Data

Documents marked confidential are not indexed. Personal data is removed from requests before logs are written.

## Answer quality

The assistant does not answer when the best retrieved fragment is below the relevance threshold. In that case it asks for a more precise question instead of inventing an answer.
