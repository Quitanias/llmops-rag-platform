# 0005. Testing strategy for a RAG service

- Status: Accepted
- Date: 2026-11-28
- Deciders: Andreia Valente

## Context

The interesting parts resist unit testing: retrieval needs embeddings, answers need
a model, and answers are non-deterministic even at `temperature=0.1`. What can be
tested cheaply is what fails loudly — provider selection and configuration.

`tests/test_config.py` is the only test file, written against stdlib `unittest` and
run with `pytest`; `config.py` is imported through a `sys.path` insert.
`.github/workflows/ci.yml` runs `pytest -q`, builds the image, then runs
`python -c "import config"` inside it.

## Decision

Two layers, sized to what each can prove.

- **Configuration unit tests.** `get_provider_settings()` is a pure function of the
  environment, tested without network, model or Chroma: the `ollama` branch returns
  provider, base URL and placeholder key; the `groq` branch raises `ValueError` when
  `GROQ_API_KEY` is absent. Tests patch `os.environ` with `clear=True`, so a
  developer's `.env` (loaded with `override=False` at import) cannot change results.
- **Container build and import check in CI.** Every push to `main` and every pull
  request builds the image, so a dependency that will not resolve fails the job; the
  built image is then asked to import `config`, catching a module missing from `COPY`.

A golden set of question/expected-answer pairs is the next step, not an existing
asset: it does not exist today, so no claim is made about retrieval or answer quality.

## Consequences

### Positive

- A missing `GROQ_API_KEY` and the `ollama` branch are covered by two tests that run
  in milliseconds with no credentials.
- The build step proves the image builds from the current `requirements.txt`.

### Negative

- Retrieval quality is uncovered: no relevance judgement, no golden queries.
- Answer quality is uncovered: nothing asserts `/ask` is correct or grounded;
  `tool_used` is the only observable signal.
- The image check imports `config`, not `main`, and sends no request: a broken app or
  a dead port still passes. Green means "builds and imports", not "service answers".
- Dependencies are heavy (`chromadb`, `sentence-transformers`); the build is the only
  check that the set installs cleanly.
- Config tests assert literal model ids and URLs, so a model change breaks a test.

### Neutral

- No coverage threshold is enforced; on a file this size it would measure lines, not
  behaviour. `POST /upload_document` and the tool-calling loop have no tests at all.

## Alternatives considered

- **Only integration tests against a live model.** Highest fidelity, but slow, costs
  tokens, needs secrets in CI, and fails on provider outages rather than code.
- **Snapshot tests on exact answer strings.** Cheap to write and permanently red:
  any model or prompt change invalidates every snapshot while proving nothing.
- **An evaluation framework** (Ragas, TruLens, DeepEval). Right once a dataset
  exists, but the golden set comes first and the stack would dwarf the service.

## References

- `tests/test_config.py`
- `config.py`
- `main.py`
- `.github/workflows/ci.yml`
- `requirements.txt`
