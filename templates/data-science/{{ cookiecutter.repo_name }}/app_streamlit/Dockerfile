FROM python:{{ cookiecutter.minimum_python_version }}-slim-bookworm

# Use the tested uv release for locked installs.
COPY --from=ghcr.io/astral-sh/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af /uv /usr/local/bin/uv

# Set the working directory
WORKDIR /app

# Copy the relevant files into the image
COPY conf conf
COPY src src
COPY pyproject.toml uv.lock .python-version ./
COPY app_streamlit app_streamlit
COPY .streamlit .streamlit
COPY assets assets

# Sync the project into a new environment
RUN uv sync --locked --no-dev --extra streamlit

# Run the app
CMD [".venv/bin/streamlit", "run", "app_streamlit/app.py", "--server.address=0.0.0.0", "--server.port=8501"]
