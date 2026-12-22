"""Conservative exact-quote mode. Never claims to infer or certify an answer."""
import re

ABSTAIN='لا أعرف من المصادر المتاحة.'
STOP={'ما','هي','هو','هل','في','من','عن','على','إلى','الى','متى','كيف','لماذا','ماذا','اسم','وما',
      'أين','اين','كم','أي','اي','أنى','أيان'}

def tokens(text):
    text=re.sub('[\u064b-\u065f\u0670\u0640]','',text)
    text=re.sub('[أإآ]','ا',text)
    return {w for w in re.findall(r'[\w]+',text) if len(w)>1 and w not in STOP}

def quote(question,contexts):
    query=tokens(question)
    # We do not answer open-ended, causal, temporal or yes/no questions by inference.
    if not query or re.match(r'^\s*(هل|لماذا|كيف|متى|من\s)',question):return ABSTAIN,[]
    matches=[]
    for i,c in enumerate(contexts):
        for sentence in re.split(r'(?<=[.!؟\n])\s*',c['text']):
            sentence=sentence.strip()
            if sentence and query<=tokens(sentence):matches.append((i,sentence))
    if not matches:return ABSTAIN,[]
    # Conflicting candidate passages are shown as uncertainty, not arbitrarily chosen.
    if len({sentence for _,sentence in matches})!=1:return ABSTAIN,[]
    index,sentence=matches[0]
    return 'مقتطف مطابق، وليس استنتاجا مستقلا: «'+sentence+'» [1]',[contexts[index]]
