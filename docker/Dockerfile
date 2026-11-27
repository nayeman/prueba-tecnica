FROM python:3.13-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.8.15 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Solo dependencias de runtime: sin analytics, notebooks ni Gemini.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-default-groups --no-dev

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY src/ ./src/
COPY data/ ./data/
COPY output/ ./output/

EXPOSE 8501

CMD ["python", "-m", "uvicorn", "src.agent.app:app", \
     "--host", "0.0.0.0", "--port", "8501"]
