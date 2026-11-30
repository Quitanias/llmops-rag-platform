# 0001. Chroma as a local vector store

- Status: Accepted
- Date: 2026-11-28
- Deciders: Andreia Valente

## Context

The service answers questions about an internal SRE manual. It needs a store that
keeps chunk text and embeddings on disk, is reachable from one FastAPI process,
and can be refreshed by re-running an ingest script. Embeddings are computed
in-process by `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`),
so the store never computes vectors itself.

The deployment target is one container started with `python main.py`; the only
consumers are `POST /ask` and `POST /upload_document`. There is no database server
and no operator. The corpus is small — the manual is two paragraphs, which ingestion
turns into two chunks — and the only read pattern is top-3 similarity search with no
metadata filter; `n_results=3` exceeds the corpus, so ranking is a no-op until it grows.

## Decision

Use Chroma in embedded, persistent mode: `chromadb.PersistentClient(path="./vector_db")`
with the `sre_manual` collection, created through `get_or_create_collection` with
the same `SentenceTransformerEmbeddingFunction` in `main.py` and `ingest.py`.

Only a handful of collection operations are used (`get_or_create_collection`,
`add`, `query`), which keeps the surface small enough that replacing the store is a
local edit rather than a rewrite. The index is a build artefact of `ingest.py` in
`./vector_db`: not baked into the image, not tracked by git, mounted or generated at
run time, so the manual text stays the source of truth.

## Consequences

### Positive

- Zero infrastructure: no service to deploy, no port to expose, no credentials.
- The index is one directory that can be copied, mounted or rebuilt.
- Writer and reader share one embedding function in one process: no version skew.

### Negative

- The backend is a local SQLite file plus HNSW segment files. Two processes writing
  the same directory — a second uvicorn worker, or `ingest.py` while the API serves
  — is unsupported, as `README.md` already warns.
- The index must exist before the service can answer. A fresh clone or a fresh
  container starts with an empty collection and `/ask` returns "No information found
  in the manual." until `python ingest.py` runs or `vector_db/` is mounted.
- The on-disk format is Chroma's own, so a `chromadb` upgrade can require rebuilding
  the index; rebuilding is cheap and is the supported upgrade path.
- The embedding model is fetched on first use and the image does not pre-fetch it,
  so a container without egress cannot serve its first request.
- It stops being the right call with more than one replica, concurrent ingestion, a
  corpus whose rebuilds stop being cheap, per-document access control, or a need to
  join vectors with relational data.

## Alternatives considered

- **Chroma in server mode.** Same collection API (`HttpClient` instead of
  `PersistentClient`), but adds a service, a volume and a network hop for a
  single-user demo; kept as the first migration step.
- **pgvector on Postgres.** One store for relational and vector data and proper
  concurrency, which the later AIOps project in this portfolio chose. Costs a
  Postgres instance, schema DDL and a rewritten query path; overkill for two chunks
  and one writer.
- **A FAISS index on disk.** Fast and dependency-light, but no document/ID store,
  no metadata and no persistence story out of the box.

## References

- `main.py`
- `ingest.py`
- `requirements.txt`
- `Dockerfile`
- `vector_db/`
