FROM python:3.12-slim-bookworm AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DASHBOARD_PROJECT_ROOT=/app \
    HOME=/home/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app

WORKDIR /app
COPY dashboard/requirements.txt /app/dashboard/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/dashboard/requirements.txt

COPY --chown=app:app dashboard/ /app/dashboard/
COPY --chown=app:app notebooks/ /app/notebooks/
RUN mkdir -p /app/data/raw /app/data/processed /app/prepared_data /app/models_artifacts \
    && chown -R app:app /app/data /app/prepared_data /app/models_artifacts

USER app
WORKDIR /app/dashboard
EXPOSE 8000 8501
CMD ["python", "-m", "streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
