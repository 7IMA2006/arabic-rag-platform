FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home runner
COPY src ./src
COPY data/docs ./data/docs
COPY scripts/container_smoke.py ./scripts/container_smoke.py
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HF_HOME=/opt/hf ARAG_QDRANT_PATH=/tmp/qdrant ARAG_LLM_PROVIDER=extractive TOKENIZERS_PARALLELISM=false HF_HUB_DISABLE_TELEMETRY=1 DO_NOT_TRACK=true
# Cache the configured commit-pinned E5 weights, not a generated index.
RUN python -c 'from arabic_rag.embeddings import _model; _model()' && chmod -R a+rX /opt/hf
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
USER 10001
WORKDIR /tmp
EXPOSE 8000
# Empty runtime index is deliberate. Explicit /ingest requires API key.
CMD ["uvicorn", "arabic_rag.api:app", "--host", "0.0.0.0", "--port", "8000"]
