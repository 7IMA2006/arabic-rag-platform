"""External GoldP passage audit, NOT official answer-span EM/F1 evaluation."""
import argparse,hashlib,json
from pathlib import Path
import pandas as pd
from arabic_rag.extractive import quote,ABSTAIN

def main(source,output):
    df=pd.read_parquet(source);df=df[df.id.str.startswith('arabic-')]
    rows=[]
    for _,r in df.iterrows():
        answer,sources=quote(r.question,[{'text':r.context,'source':r.id,'score':1.0}])
        answered=answer!=ABSTAIN
        rows.append(dict(id=r.id,abstained=not answered,reference_span_in_quote=answered and any(a in answer for a in r.answers['text'])))
    answered=sum(not r['abstained'] for r in rows)
    result={'task':'TyDiQA-GoldP Arabic validation quote audit, not official span metrics','dataset_revision':'da78f23f9119363459acbaf46bf89426ff26c259','source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'total':len(rows),'answered_quotes':answered,'abstentions':len(rows)-answered,'quotes_containing_reference_span':sum(r['reference_span_in_quote'] for r in rows),'coverage':answered/len(rows),'caveat':'Gold passages only; no unanswerable questions, retrieval, human factuality judgment or official EM/F1. Containment is not correctness.','cases':rows}
    Path(output).write_text(json.dumps(result,indent=2));print({k:v for k,v in result.items() if k!='cases'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',default='evidence/tydiqa-quote-audit.json');a=p.parse_args();main(a.source,a.output)
