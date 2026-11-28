PYTHONPATH := src
export PYTHONPATH

.PHONY: setup ingest eval serve test docker-up

setup:
	pip install -r requirements.txt

ingest:
	python -m arabic_rag.ingest

eval:
	python eval/run_eval.py

serve:
	uvicorn arabic_rag.api:app --host 0.0.0.0 --port 8000

test:
	pytest tests/ -q

docker-up:
	docker compose up --build
