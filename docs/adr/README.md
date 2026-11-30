# Architecture Decision Records

One file per decision, numbered in the order they were recorded. Each record is
written after the fact for the `llmops-rag-platform` repository and describes what
the code actually does, including the parts that are still rough. Statuses are
`Accepted` unless a later record supersedes them.

| Number | Title | Status |
| ------ | ----- | ------ |
| 0001 | [Chroma as a local vector store](0001-chroma-as-a-local-vector-store.md) | Accepted |
| 0002 | [Provider abstraction over an OpenAI-compatible client](0002-provider-abstraction-over-an-openai-compatible-client.md) | Accepted |
| 0003 | [Grounding answers in retrieved manual chunks](0003-grounding-answers-in-retrieved-manual-chunks.md) | Accepted |
| 0004 | [Keeping secrets out of git](0004-keeping-secrets-out-of-git.md) | Accepted |
| 0005 | [Testing strategy for a RAG service](0005-testing-strategy-for-a-rag-service.md) | Accepted |

These five records cover the choices that shape the service: where the vectors
live, how the model provider is selected, how answers are tied to the manual, how
credentials are handled, and what the tests can and cannot prove. They are
deliberately narrow — deployment topology, prompt wording and evaluation design
are treated as open work and are named as such where they come up. Records are
not amended to match later fixes; when a decision changes, a new record supersedes
the old one and the table gains a row.
