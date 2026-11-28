"""Best-effort local JSONL telemetry. Never include full prompts or context."""
import json,os,warnings
from pathlib import Path
from datetime import datetime,timezone


def record(event):
    path=Path(os.environ.get('ARAG_TRACE_PATH','.traces/requests.jsonl'))
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        # Protect new trace files. Existing permissions are operator-managed.
        fd=os.open(path,os.O_CREAT|os.O_APPEND|os.O_WRONLY,0o600)
        with os.fdopen(fd,'a',encoding='utf-8') as f:
            f.write(json.dumps({'at':datetime.now(timezone.utc).isoformat(),**event},ensure_ascii=False)+'\n')
        return True
    except (OSError,TypeError,ValueError):
        # Operational signal without source paths, prompts, payload or error text.
        warnings.warn('RAG trace write failed; request execution is unaffected',RuntimeWarning)
        return False
