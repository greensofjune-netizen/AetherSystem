FROM python:3.12-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends docker.io \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY workers/isolated_validation_runner/requirements.txt ./runner/requirements.txt
RUN python -m pip install --no-cache-dir -r ./runner/requirements.txt

COPY workers/isolated_validation_runner/__init__.py ./runner/__init__.py
COPY workers/isolated_validation_runner/app.py ./runner/app.py
COPY workers/isolated_validation_runner/__main__.py ./runner/__main__.py
COPY src/aether_api/__init__.py ./src/aether_api/__init__.py
COPY src/aether_api/preview_worker.py ./src/aether_api/preview_worker.py
COPY src/aether_api/validation_sandbox.py ./src/aether_api/validation_sandbox.py
COPY workers/pipeline-worker/validation-runner ./workers/pipeline-worker/validation-runner

ENV PYTHONPATH=/app/src \
    AETHER_SANDBOX_ROOT=/var/lib/aether/sandboxes

EXPOSE 8090

CMD ["python", "-m", "runner"]