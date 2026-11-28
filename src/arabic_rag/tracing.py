"""Local append-only JSONL traces. Prompts and retrieved text are not logged."""
import json, os
from pathlib import Path
from datetime import datetime, timezone

def record(event):
    path=Path(os.environ.get('ARAG_TRACE_PATH','.traces/requests.jsonl'))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a',encoding='utf-8') as f:
        f.write(json.dumps({'at':datetime.now(timezone.utc).isoformat(),**event},ensure_ascii=False)+'\n')
