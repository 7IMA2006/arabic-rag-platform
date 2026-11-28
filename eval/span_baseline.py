"""Pinned extractive model on GoldP validation. No retrieval or promotion."""
import argparse,hashlib,json,time
from pathlib import Path
import pandas as pd
import torch
from transformers import AutoTokenizer,AutoModelForQuestionAnswering
from arabic_rag.span_decoder import decode
MODEL='deepset/xlm-roberta-base-squad2'
REVISION='a5fab9908c8d856e8c583fd41ba6d92444e46477'

def main(source,output,limit,max_new=50):
    out=Path(output);out.mkdir(parents=True,exist_ok=True)
    frame=pd.read_parquet(source);frame=frame[frame.id.str.startswith('arabic-')].sort_values('id')
    if limit:frame=frame.iloc[:limit]
    torch.set_num_threads(4)
    tokenizer=AutoTokenizer.from_pretrained(MODEL,revision=REVISION)
    model=AutoModelForQuestionAnswering.from_pretrained(MODEL,revision=REVISION)
    model.eval()
    checkpoint=out/'checkpoint.json'
    identity={'source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'model':MODEL,'revision':REVISION,'limit':limit,'decoder_version':1}
    metadata=out/'checkpoint-identity.json'
    if checkpoint.exists() and (not metadata.exists() or json.loads(metadata.read_text())!=identity):
        raise ValueError('Checkpoint identity differs or is missing; use a fresh output directory')
    metadata.write_text(json.dumps(identity,indent=2))
    records=json.loads(checkpoint.read_text()) if checkpoint.exists() else []
    done={r['id'] for r in records};new=0
    predictions={};times=[r['seconds'] for r in records]
    for _,r in frame.iterrows():
        old=next((x for x in records if x['id']==r.id),None)
        if old:predictions[r.id]=r.context[old['start']:old['end']]

    for i,(_,row) in enumerate(frame.iterrows()):
        if row.id in done:continue
        if max_new and new>=max_new:break
        start=time.monotonic()
        enc=tokenizer(row.question,row.context,max_length=384,truncation='only_second',stride=128,return_overflowing_tokens=True,return_offsets_mapping=True,padding=True,return_tensors='pt')
        with torch.inference_mode():
            logits=model(input_ids=enc['input_ids'],attention_mask=enc['attention_mask'])
        windows=[(logits.start_logits[w].tolist(),logits.end_logits[w].tolist(),enc['offset_mapping'][w].tolist(),enc.sequence_ids(w)) for w in range(len(enc['input_ids']))]
        span=decode(windows)
        answer={'answer':row.context[span['start']:span['end']], 'start':span['start'],'end':span['end'],'score':span['margin']}
        times.append(time.monotonic()-start)
        # Persist spans and scores, never third-party passage or reference text.
        predictions[row.id]=answer['answer']
        records.append(dict(id=row.id,start=answer['start'],end=answer['end'],score=answer['score'],seconds=times[-1],empty=not answer['answer']))
        new+=1
        checkpoint.write_text(json.dumps(records))
        if new%10==0:print('Completed',len(records),flush=True)
    if len(records)!=len(frame):
        print('CHECKPOINT',len(records),'of',len(frame),flush=True);return
    gold={'version':'1.1','data':[{'title':row.title,'paragraphs':[{'context':row.context,'qas':[{'id':row.id,'question':row.question,'answers':[{'text':t,'answer_start':int(s)} for t,s in zip(row.answers['text'],row.answers['answer_start'])]}]}]} for _,row in frame.iterrows()]}
    # Private temporary files for the upstream scorer; do not commit source text.
    Path('/tmp/tydiqa-span-gold.json').write_text(json.dumps(gold,ensure_ascii=False))
    Path('/tmp/tydiqa-span-predictions.json').write_text(json.dumps(predictions,ensure_ascii=False))
    result={'model':MODEL,'revision':REVISION,'examples':len(records),'source_sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'configuration':{'max_seq_len':384,'doc_stride':128,'max_answer_len':40,'null_score_threshold':0,'decoder':'raw-logit best valid context span versus minimum window CLS null score'},'abstentions':sum(r['empty'] for r in records),'latency_seconds':{'mean':sum(times)/len(times),'p50':sorted(times)[len(times)//2],'p95':sorted(times)[int(len(times)*.95)]},'records':records}
    (out/'run.json').write_text(json.dumps(result,indent=2))
    print('DONE',len(records),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',default='evidence/span-baseline');p.add_argument('--limit',type=int,default=0);p.add_argument('--max-new',type=int,default=50);a=p.parse_args();main(a.source,a.output,a.limit,a.max_new)
