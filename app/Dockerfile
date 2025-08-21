ARG PYTHON_VERSION=3.13.5
FROM python:${PYTHON_VERSION}-slim as base

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set Streamlit environment variables to avoid the asyncio issues
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_ENABLE_CORS=false
ENV STREAMLIT_SERVER_ENABLE_XSRF_PROTECTION=false
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

# Create a non-privileged user that the app will run under.
ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/nonexistent" \
    --shell "/sbin/nologin" \
    --no-create-home \
    --uid "${UID}" \
    appuser

# Create .streamlit directory and set permissions
RUN mkdir -p /app/.streamlit && \
    chown -R appuser:appuser /app/.streamlit

# Download dependencies as a separate step to take advantage of Docker's caching.
RUN --mount=type=cache,target=/root/.cache/pip \
    --mount=type=bind,source=requirements.txt,target=requirements.txt \
    python -m pip install -r requirements.txt

# Copy the source code into the container.
COPY . .

# Create Streamlit config file to prevent the asyncio issues
RUN echo '[server]\n\
headless = true\n\
enableCORS = false\n\
enableXsrfProtection = false\n\
\n\
[browser]\n\
gatherUsageStats = false\n\
\n\
[global]\n\
developmentMode = false' > /app/.streamlit/config.toml

# Set ownership of all files to appuser
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 9000

CMD ["streamlit", "run", "main.py", "--server.port=9000", "--server.address=0.0.0.0", "--server.headless=true", "--browser.gatherUsageStats=false"]
