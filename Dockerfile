FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HF_HOME=/app/.cache

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# config.py is imported by main.py; without it the container dies on import.
COPY config.py main.py ingest.py manual_sre.txt ./

RUN useradd -m -u 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

# The vector store is not baked into the image: mount ./vector_db at /app/vector_db
# or build the index inside the container with `python ingest.py`.
CMD ["python", "main.py"]
