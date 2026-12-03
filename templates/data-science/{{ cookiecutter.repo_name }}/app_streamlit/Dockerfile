FROM python:{{ cookiecutter.minimum_python_version }}-slim-bookworm

# The installer requires curl (and certificates) to download the release archive
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Download the latest installer
ADD https://astral.sh/uv/install.sh /uv-installer.sh

# Run the installer then remove it
RUN sh /uv-installer.sh && rm /uv-installer.sh

# Ensure the installed binary is on the `PATH`
ENV PATH="/root/.local/bin/:$PATH"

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
