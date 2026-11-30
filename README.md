# ai-inbox

An email inbox API where an LLM reads each email and returns its **category**, **priority** and a one-sentence **summary** as validated, structured JSON.

Built with **FastAPI**, **Pydantic** and a local LLM served by **Ollama** through an OpenAI-compatible API.


## Example

`POST /emails/5/analyze`

```json
{
  "id": 5,
  "category": "invoice",
  "priority": "high",
  "summary": "Card payment for November GPU usage failed; update the payment method today to avoid deletion."
}

```

## Features

-   Load emails from a JSON source, skip invalid ones with a warning instead of crashing
-   List emails and get a single email by id
-   Analyze a single email with an LLM:
    -   structured output enforced with a JSON schema (`response_format`)
    -   the response is validated against a Pydantic model and retried once if invalid
    -   `502` if the model fails twice, `503` if the LLM server is unreachable
-   Consistent error responses through a single exception handler
-   Test suite with a mocked LLM
-   Evaluation script that measures category and priority accuracy against hand-labeled emails

## Architecture

The code is organized by feature. Each module owns its router, schemas, service and exceptions.

```
ai-inbox/
├── app/
│   ├── main.py                 # app setup, routers, exception handlers
│   ├── config.py               # settings loaded from .env (pydantic-settings)
│   ├── core/
│   │   ├── exceptions.py       # AppError hierarchy
│   │   └── exception_handlers.py
│   ├── email/
│   │   ├── router.py
│   │   ├── schemas.py
│   │   ├── service.py          # listing and lookup
│   │   ├── source.py           # JSON email source: loading and validation
│   │   └── exceptions.py
│   ├── analysis/
│   │   ├── router.py
│   │   ├── schemas.py          # LLM output schema and API response schema
│   │   ├── service.py          # builds the prompt and calls the LLM service
│   │   └── prompts.py          # system prompt
│   └── llm/
│       ├── client.py           # OpenAI-compatible client
│       ├── service.py          # generic LLM call with validation and retry
│       └── exceptions.py       # LLMResponseError (502), LLMUnavailableError (503)
├── eval/
│   ├── LABELING.md             # labeling guidelines
│   ├── expected.json           # hand-labeled emails
│   ├── evaluate.py             # evaluation script
│   └── results/                # one JSON per run + RESULTS.md
├── data/emails.json
├── tests/
└── .env.example

```

### Design decisions

-   **Services don't know about HTTP.** Services raise domain exceptions (e.g. `EmailNotFoundError`). One handler maps every `AppError` subclass to an HTTP response, so the same services can later be used by an AI agent or a script.
-   **The email source is separate from the email service.** Loading and validating raw data lives in `source.py`. A new source (e.g. Gmail) can be added without touching the API or the analysis.
-   **The LLM service is generic.** It takes a system prompt, a user prompt and a Pydantic model, and returns a validated instance of that model.
-   **LLM output is never trusted.** Every response is validated against a schema and retried once on failure.
-   **Prompt changes are measured, not guessed.** Every prompt change is evaluated against labeled data before it is kept (see [Evaluation](https://claude.ai/chat/b804f212-40d5-49ed-8360-60384d46c924?artifact=0ec081f1-8b5f-4a7b-b625-fb480a5145f2#evaluation)).

## Getting started

### Requirements

-   Python 3.12+
-   [Ollama](https://ollama.com/) with a small model, e.g. `qwen3:1.7b`

```bash
ollama pull qwen3:1.7b
ollama serve

```

### Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
fastapi dev app/main.py

```

### Configuration

Variable

Example

Description

`LLM_BASE_URL`

`http://localhost:11434/v1`

OpenAI-compatible API URL

`LLM_API_KEY`

`ollama`

API key (Ollama accepts any value)

`LLM_MODEL`

`qwen3:1.7b`

model name

The app refuses to start if a required variable is missing.

### Tests

```bash
pytest

```

The LLM is mocked, so tests run without Ollama.

## Evaluation

The analysis is evaluated against 18 hand-labeled emails (`eval/expected.json`), labeled according to `eval/LABELING.md` All emails are assumed to be received on Monday, 30 November 2026, so results are reproducible.

Run it from the project root:

```bash
python -m eval.evaluate --change "short-description-of-change"

```

Each run prints a summary with mistakes, saves a JSON file with scores, mistakes and the system prompt used to `eval/results/`, and appends a row to `eval/results/RESULTS.md`.


### Findings

-   **The reference date matters.** Without knowing "today", the model can't count days to a deadline.
-   **Format matters as much as content.** The same rules written as step-by-step decisions scored 11/18; written as descriptions, 8–9/18.
-   **More context hurt the small model.** Adding the sender or delimiters lowered priority accuracy.