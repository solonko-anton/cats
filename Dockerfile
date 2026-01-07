FROM python:3.14

# Installing dependecies
RUN apt-get update && apt-get install -y \
    curl

# Installing uv
COPY --from=ghcr.io/astral-sh/uv:0.9.18 /uv /uvx /bin/

ENV PATH="/root/.local/bin/:$PATH"

# Building project
WORKDIR /code

ENV UV_NO_DEV=1

COPY . /code

RUN uv sync --frozen --no-cache

CMD ["/code/.venv/bin/fastapi", "run", "app/main.py", "--port", "8000"]