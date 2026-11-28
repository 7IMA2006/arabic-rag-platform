"""Pure span decoding, separate from any model or serving decision."""
import math

def decode(windows,max_answer_len=40,threshold=0):
    if max_answer_len<1:raise ValueError('max_answer_len must be positive')
    best=(-math.inf,0,0);null=math.inf
    for starts,ends,offsets,sequence_ids in windows:
        if not(len(starts)==len(ends)==len(offsets)==len(sequence_ids)):
            raise ValueError('window fields must have equal lengths')
        if not starts:continue
        null=min(null,starts[0]+ends[0])
        for a,seq in enumerate(sequence_ids):
            if seq!=1 or offsets[a][1]<=offsets[a][0]:continue
            for b in range(a,min(len(starts),a+max_answer_len)):
                if sequence_ids[b]!=1:break
                if offsets[b][1]<=offsets[b][0]:continue
                score=starts[a]+ends[b]
                if math.isfinite(score) and score>best[0]:
                    best=(score,offsets[a][0],offsets[b][1])
    score,a,b=best
    if not math.isfinite(score) or not math.isfinite(null):return {'start':0,'end':0,'margin':None,'empty':True}
    margin=score-null
    return {'start':a if margin>threshold else 0,'end':b if margin>threshold else 0,'margin':margin,'empty':margin<=threshold}
