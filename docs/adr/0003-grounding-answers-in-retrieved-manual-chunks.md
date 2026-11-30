# 0003. Grounding answers in retrieved manual chunks

- Status: Accepted
- Date: 2026-11-28
- Deciders: Andreia Valente

## Context

`POST /ask` answers questions about the SRE manual — short, private, mostly Portuguese,
and the only source of truth this service represents. A model answering from its
own weights can produce plausible advice that contradicts it, and the reader cannot
tell. Chunks carry an ingestion-time context prefix,
`[Context: Harness Platform Documentation]` from `ingest.py`.

## Decision

Ground the answer in retrieved chunks and keep the model inside the corpus.

1. **Retrieval is a tool, not a pre-step.** `search_sre_manual` is offered with
   `tool_choice="auto"` and described as covering "Harness, deployments, pipelines,
   CI/CD, and SRE rules". The model decides whether the question needs the manual.
2. **The tool result becomes context.** The server runs `collection.query` with
   `n_results=3`, joins chunks with `\n---\n` in a worker thread, and appends the
   text as a `role: "tool"` message carrying `tool_call_id`.
3. **The final answer is a second call conditioned on that message**, at
   `temperature=0.1`, with no tools — the manual text is the last thing the model
   sees before answering. The system prompt sets the frame: strict SRE assistant,
   valid JSON tool arguments, no raw XML or `<function>` tags, answer in the language the
   user wrote in.

## Consequences

### Positive

- Off-corpus invention is reduced: answers follow the manual text at low temperature.
- Retrieval is inspectable: the tool logs the query, and `tool_used` reports
  whether the corpus was consulted at all.
- The second call is a plain completion, so no provider-specific RAG feature is
  involved.

### Negative

- The constraint is soft: the system prompt has no explicit "answer only from the
  retrieved chunks; if they lack the answer, say so" clause, and nothing checks the
  answer against the returned text.
- Coverage is the corpus. With two chunks in `sre_manual`, `n_results=3` returns
  the whole manual for every query: ranking cannot discriminate.
- No citations reach the client. Chunk ids exist in the store (`chunk_<i>`,
  `<file>_chunk_<i>`) but are dropped by `search_sre_manual`, which returns one
  joined string.
- One retrieval round only: no score threshold, no re-query, no metadata filter.
- The blank-line split can cut a fact that spans two paragraphs in half.
- Answers follow the user's language, but the corpus is mostly Portuguese: an English question is answered in English from Portuguese chunks, so the translation is the model's work and one more place where a fact can drift.

### Neutral

- The `[Context: ...]` prefix labels the domain but is not a citation. When the
  model skips the tool, the first response is returned as-is and `tool_used` is
  `false`: recorded, not prevented.

## Alternatives considered

- **Always retrieve in a single call.** Embed the question, paste top-k chunks into
  the prompt, one completion. Impossible to skip retrieval, but pays context cost
  on unanswerable questions and removes the tool demo.
- **Retrieval as its own endpoint.** Return chunks and scores so the client builds
  the prompt. More transparent, but moves the grounding contract into every caller.
- **No RAG: fine-tune or rely on the base model.** Rejected: the manual is small,
  changes without notice, and should not be baked into weights.

## References

- `main.py`
- `ingest.py`
- `manual_sre.txt`
