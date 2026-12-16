FROM python:3.15-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    DATABASE_URL=sqlite:////tmp/aether-preview.db

WORKDIR /app

COPY src/aether_api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini ./alembic.ini
COPY MISSION.md THIRD_PARTY_NOTICES.md ACADEMIC_CREED.md SYSTEM_OPERATIONS.md ./
COPY src ./src

EXPOSE 8000

CMD sh -c "alembic upgrade head && uvicorn aether_api.api.live:app --host 0.0.0.0 --port 8000"
