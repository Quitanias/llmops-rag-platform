# LLMOps RAG Platform

A small, self-hosted question-answering service over internal platform manuals. It combines a
local Chroma vector store with an OpenAI-compatible chat model — Groq in the cloud, or Ollama on
your machine — behind a FastAPI service with two endpoints and a test suite.

The service is an agent, not a single prompt: the model decides when to call a tool, the tool runs
locally, and the answer is generated from the tool's output. Today that tool is a semantic search
over the manual; the same loop would carry a runbook lookup, a metrics query or a ticket search.

## How it works

1. `ingest.py` chunks a plain-text manual and stores the chunks in `vector_db/` (Chroma), embedded
   with `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`, 384 dimensions).
2. `POST /ask` sends the question to the configured provider with a single tool available:
   `search_sre_manual`. If the model calls it, the retrieved chunks are appended to the
   conversation and the model writes the final answer from them.
3. Token usage is logged after each model call, which is enough to put a per-request cost estimate
   next to the service in a dashboard.
4. `POST /upload_document` adds a `.txt` file to the collection without a rebuild.

## Stack

| Concern | Choice |
|---|---|
| API | FastAPI + Uvicorn |
| Vector store | Chroma (persistent, embedded) |
| Embeddings | `sentence-transformers`, multilingual, run locally |
| Chat model | Any OpenAI-compatible endpoint: Groq (cloud) or Ollama (local) |
| Tests | `pytest` / `unittest` for provider configuration |
| Container | `python:3.12-slim`, non-root |

## Quick start

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env          # then edit if you use Groq
python ingest.py             # builds vector_db/ from manual_sre.txt
python main.py               # http://127.0.0.1:8000/docs
```

### Configuration

`.env` is gitignored; `.env.example` documents the two variables.

```env
ACTIVE_LLM_PROVIDER=ollama   # or "groq"
GROQ_API_KEY=                # required only when the provider is "groq"
```

With Ollama, pull the model configured in `config.py` first:

```bash
ollama run qwen2.5:1.5b
```

`config.py` validates the provider and raises on a missing key, so a misconfigured deployment
fails at startup instead of on the first question.

## API

### `POST /ask`

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How do I roll back a deployment?"}'
```

```json
{
  "question": "How do I roll back a deployment?",
  "tool_used": true,
  "answer": "..."
}
```

`tool_used` tells you whether the answer came from the manual or from the model's own knowledge.

### `POST /upload_document`

Multipart upload of a `.txt` file. The text is split on blank lines, chunked, embedded and added to
the `sre_manual` collection with ids derived from the filename.

```bash
curl -X POST http://127.0.0.1:8000/upload_document -F "file=@runbook.txt"
```

## Docker

The image contains the code and the manual, not the vector store: the index is a build artefact, so
it is mounted (or generated inside the container) rather than baked into the image.

```bash
docker build -t llmops-rag-platform .
docker run --rm -p 8000:8000 \
  -e ACTIVE_LLM_PROVIDER=groq -e GROQ_API_KEY \
  -v "$(pwd)/vector_db:/app/vector_db" \
  llmops-rag-platform
```

The container runs as uid 10001. When mounting `vector_db/`, make sure that uid can read it — and
write it if you use `/upload_document`. Files created by your local user are usually world-readable,
so reads work out of the box.

## Tests

```bash
pytest -q
```

`tests/test_config.py` covers the provider switch: the Ollama defaults, and the error raised when
`groq` is selected without a key. It does not evaluate retrieval or answer quality — see
`docs/adr/0005-testing-strategy-for-a-rag-service.md` for what is missing and why.

## Project layout

```
config.py            # provider selection and validation
main.py              # FastAPI app, agent loop, tools, endpoints
ingest.py            # manual -> chunks -> embeddings -> Chroma
manual_sre.txt       # the corpus (Portuguese/English platform manual)
tests/               # provider configuration tests
docs/adr/            # architecture decisions and their trade-offs
```

## Design decisions

`docs/adr/` records the choices behind the repo, including the honest ones: why Chroma and not a
server-side vector database, why the provider is abstracted behind an OpenAI-compatible client, and
how secrets ended up being handled (and mishandled) along the way.

## Known limitations

- No authentication, rate limiting, or request quotas; it is meant to sit behind a private network.
- Chroma is single-process: concurrent writers will conflict. Rebuild the index offline.
- No golden question/answer set, so retrieval quality changes are not measured yet.
- The corpus is a single manual file; there is no document-level provenance in the answers.

## License

MIT — see [LICENSE](LICENSE).
