FROM python:3.11.13-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY factory/implementation-packs/knowledge-indexing-v1/requirements.txt ./requirements.txt
RUN pip install --requirement requirements.txt

COPY factory/implementation-packs/knowledge-indexing-v1/scripts/knowledge_factory.py ./knowledge_factory.py
COPY factory/implementation-packs/knowledge-indexing-v1/scripts/knowledge_worker.py ./knowledge_worker.py

RUN mkdir -p /model-cache && chown 1000:1000 /model-cache

EXPOSE 8090

ENTRYPOINT ["python", "/app/knowledge_worker.py"]
