# Swallow architecture

Swallow is a synthetic internal assistant for answering questions about policies. All documents in this directory are fictional and do not describe a real system.

## Components

The gateway accepts a question, checks permissions, and calls the retriever and generator. The retriever uses a local index, and the generator builds an answer only from retrieved fragments.

## Data flow

Before indexing, a document is checked by its owner. The index contains the text, version identifier, and access label. Logs contain the request identifier and scores, but not the question text.

## Component failure

If the generator is unavailable, the gateway returns the retrieved fragments without a generated answer. If the retriever is unavailable, the assistant refuses and suggests contacting the on-call engineer.
