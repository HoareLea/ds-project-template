# ---------------------
# Base Stage
# ---------------------
FROM python:{{ cookiecutter.minimum_python_version }}-slim AS base

# Use the tested uv release for locked installs.
COPY --from=ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af /uv /usr/local/bin/uv

# Copy everything:
WORKDIR /app
COPY . .

# Create a venv and install dependencies
RUN uv sync --locked --no-dev --all-extras

# Place executables in the environment at the front of the path
ENV PATH="/app/.venv/bin:$PATH"

{% if cookiecutter.include_fastapi_app|lower in ['yes', 'y'] -%}
# ---------------------
# FastAPI Final
# ---------------------
# Create fast-api runtime
FROM base AS fastapi
CMD ["uvicorn", "app_fastapi.main:app", "--host", "0.0.0.0", "--port", "8000"]
{% endif -%}

{% if cookiecutter.include_streamlit_app|lower in ['yes', 'y'] -%}
# ---------------------
# Streamlit Final
# ---------------------
# Create streamlit runtime
FROM base AS streamlit
CMD ["streamlit", "run", "app_streamlit/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
{% endif -%}
