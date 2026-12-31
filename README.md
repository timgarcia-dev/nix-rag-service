# nix-rag-service

[![CI](https://github.com/timgarcia-dev/nix-rag-service/actions/workflows/ci.yml/badge.svg)](https://github.com/timgarcia-dev/nix-rag-service/actions/workflows/ci.yml)

A tested, containerized **FastAPI** local RAG service built inside a reproducible **Nix Flake** sandbox on **NixOS (`aarch64`)**, backed by **ChromaDB** and **Ollama** (with macOS Metal GPU bridge support).

## Features

- **REST API (`FastAPI`):** `/health`, `/index`, and `/ask` endpoints with Pydantic validation
- **Reproducible Dev Environment:** Declarative dependencies via `flake.nix`, `direnv`, and `uv`
- **Automated CI (`GitHub Actions`):** Runs `ruff` linting and `pytest` unit tests on every push
- **Container-Ready:** Includes a multi-stage `Dockerfile` using `uv`

## Quick Start

```bash
# Enter Nix Flake environment
direnv allow

# Run linter & unit tests
ruff check .
uv run pytest -v

# Start the API server
uv run uvicorn app:app --reload --port 8000
```
