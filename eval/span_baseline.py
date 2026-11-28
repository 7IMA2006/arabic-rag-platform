"""Pinned extractive model on GoldP validation. No retrieval or promotion."""
import argparse,hashlib,json,time
from pathlib import Path
import pandas as pd
import torch
from transformers import AutoTokenizer,AutoModelForQuestionAnswering
MODEL='deepset/xlm-roberta-base-squad2'
REVISION='a5fab9908c8d856e8c583fd41ba6d92444e46477'

def main(source,output,limit):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    frame=pd.read_parquet(source);frame=frame[frame.id.str.startswith('arabic-')].sort_values('id')
    if limit:frame=frame.iloc[:limit]
    torch.set_num_threads(4)
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REVISION)
    model=AutoModelForQuestionAnswering.from_pretrained(MODEL,revision=REVISION)
    model.eval()
    predictions={};times=[];records=[]
    for i,(_,row) in enumerate(frame.iterrows()):
        start=time.monotonic()
        enc=tokenizer(row.question,row.context,max_length=384,truncation='only_second',stride=128,return_overflowing_tokens=True,return_offsets_mapping=True,padding=True,return_tensors='pt')
        best=(-float('inf'),0,0);null=float('inf')
        with torch.inference_mode():
            logits=model(input_ids=enc['input_ids'],attention_mask=enc['attention_mask'])
        for window in range(len(enc['input_ids'])):
            starts=logits.start_logits[window];ends=logits.end_logits[window]
            null=min(null,float(starts[0]+ends[0]))
            offsets=enc['offset_mapping'][window];seq=enc.sequence_ids(window)
            for a in range(len(seq)):
                if seq[a]!=1:continue
                for b in range(a,min(len(seq),a+40)):
                    if seq[b]!=1:break
                    score=float(starts[a]+ends[b])
                    if score>best[0]:best=(score,int(offsets[a][0]),int(offsets[b][1]))
        score,a,b=best
        answer={'answer':row.context[a:b] if score>null else '', 'start':a if score>null else 0,'end':b if score>null else 0,'score':score-null}
        times.append(time.monotonic()-start)
        # Persist spans and scores, never third-party passage or reference text.
        predictions[row.id]=answer['answer']
        records.append(dict(id=row.id,start=answer['start'],end=answer['end'],score=answer['score'],seconds=times[-1],empty=not answer['answer']))
        if (i+1)%50==0:print('Completed',i+1,flush=True)
    gold={'version':'1.1','data':[{'title':row.title,'paragraphs':[{'context':row.context,'qas':[{'id':row.id,'question':row.question,'answers':[{'text':t,'answer_start':int(s)} for t,s in zip(row.answers['text'],row.answers['answer_start'])]}]}]} for _,row in frame.iterrows()]}
    # Private temporary files for the upstream scorer; do not commit source text.
    Path('/tmp/tydiqa-span-gold.json').write_text(json.dumps(gold,ensure_ascii=False))
    Path('/tmp/tydiqa-span-predictions.json').write_text(json.dumps(predictions,ensure_ascii=False))
    result={'model':MODEL,'revision':REVISION,'examples':len(records),'source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'configuration':{'max_seq_len':384,'doc_stride':128,'max_answer_len':40,'null_score_threshold':0,'decoder':'raw-logit best valid context span versus minimum window CLS null score'},'abstentions':sum(r['empty'] for r in records),'latency_seconds':{'mean':sum(times)/len(times),'p50':sorted(times)[len(times)//2],'p95':sorted(times)[int(len(times)*.95)]},'records':records}
    (out/'run.json').write_text(json.dumps(result,indent=2))
    print('DONE',len(records),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',default='evidence/span-baseline');p.add_argument('--limit',type=int,default=0);a=p.parse_args();main(a.source,a.output,a.limit)
