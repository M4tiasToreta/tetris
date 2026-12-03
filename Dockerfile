# The game opens a desktop window, so it runs on the host (`uv run tetris`).
# This image is the headless dev/test environment.
FROM python:3.13-slim AS dev
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    SDL_VIDEODRIVER=dummy \
    SDL_AUDIODRIVER=dummy
WORKDIR /app
COPY pyproject.toml uv.lock* .python-version README.md ./
RUN uv sync --no-install-project --group dev
COPY . .
RUN uv sync --group dev
CMD ["uv", "run", "pytest"]
