# 0002. Provider abstraction over an OpenAI-compatible client

- Status: Accepted
- Date: 2026-11-28
- Deciders: Andreia Valente

## Context

The service must run in two places with the same code: on a laptop against a local
model, and against a hosted API. Both expose an OpenAI-compatible surface — Ollama
at `http://localhost:11434/v1` (key `ollama-local`, ignored by Ollama) and Groq at
`https://api.groq.com/openai/v1` behind `GROQ_API_KEY`. `config.py` maps
`ACTIVE_LLM_PROVIDER` to a four-key dict (`provider`, `model`, `base_url`,
`api_key`); `main.py` builds one `AsyncOpenAI` client from it at import time.

## Decision

One client library, one request shape, provider chosen by configuration.

- `ACTIVE_LLM_PROVIDER` defaults to `groq` and is lowercased; any value other than
  `groq`/`ollama` raises `ValueError`.
- The `groq` branch raises `ValueError` when `GROQ_API_KEY` is missing or empty,
  instead of failing later with an HTTP 401.
- Model ids live in `config.py`, one per provider, not in the environment.
- Validation happens at import, because `get_provider_settings()` is called at
  module scope in `main.py`: a missing key stops the process rather than serving
  500s.

The only provider-specific code is a startup print; chat completions, tool
schemas, tool calls and usage accounting stay in OpenAI wire format.

## Consequences

### Positive

- One SDK, one auth flow, one message format, one set of tool schemas.
- Switching provider is an environment change plus a restart, not a code change.
- `get_provider_settings` is pure over the environment: tests cover selection
  without a network call.
- Validation checks presence only, so no real key is needed to exercise the branches.

### Negative

- The compatible surface is the intersection of the two APIs, not their union.
  Anything native to Ollama or Groq but absent from OpenAI format is unavailable.
- Model names and capabilities differ, and the model id is code: swapping a model
  is a commit plus a redeploy.
- Each model must be re-tested for the same behaviours: valid tool-call JSON (the
  system prompt forbids raw XML and `<function>` tags because some local models
  emit them), presence of `usage` (cost logging is guarded by `hasattr`), the
  language-following instruction, and fit within its context window.

### Neutral

- The default provider is `groq`, so an empty environment fails on a missing key
  rather than silently using the local model; the Ollama key is a literal string
  required by the constructor, not a secret.

## Alternatives considered

- **One SDK per provider** (`groq` and `ollama` packages). Exposes the native API,
  but doubles auth, request construction and error handling, and the tool-calling
  loop would need two implementations.
- **A router such as LiteLLM.** Handles provider quirks and many models, at the
  cost of another dependency over an already uniform request shape.
- **An internal adapter interface.** Cleaner seams for tests, but one branch and
  three methods do not justify the extra types yet.

## References

- `config.py`
- `main.py`
- `tests/test_config.py`
- `.github/workflows/ci.yml`
