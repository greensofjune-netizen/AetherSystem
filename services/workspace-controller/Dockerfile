FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt \
    && groupadd --system app \
    && useradd --system --gid app --home-dir /app app

COPY --chown=app:app controller ./controller
COPY --chown=app:app models ./models

USER app

EXPOSE 8000

CMD ["python", "-m", "uvicorn", "controller.main:app", "--host", "0.0.0.0", "--port", "8000"]