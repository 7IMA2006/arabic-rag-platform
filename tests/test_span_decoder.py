import pytest
from arabic_rag.span_decoder import decode

def window(starts=None,ends=None):
    return (starts or [0,100,4,1,90],ends or [0,100,1,5,90],[(0,0),(0,3),(0,3),(4,8),(0,0)],[None,0,1,1,None])

def test_only_context_offsets_selected():
    s=decode([window()]);assert (s['start'],s['end'])==(0,8) and not s['empty']

def test_answer_length_limit():
    s=decode([window()],max_answer_len=1);assert (s['start'],s['end'])==(4,8)

def test_null_and_tie_abstain():
    assert decode([window([10,0,4,1,0],[10,0,1,5,0])])['empty']
    assert decode([([0,0],[0,0],[(0,0),(2,3)],[None,1])])['empty']

def test_best_span_across_windows_and_offsets():
    w=([0,9],[0,9],[(0,0),(40,44)],[None,1])
    assert decode([window(),w])['start']==40

def test_padding_and_empty_windows():
    assert decode([])['empty']
    assert decode([([0,99],[0,99],[(0,0),(0,0)],[None,None])])['empty']

def test_validation():
    with pytest.raises(ValueError):decode([window()],max_answer_len=0)
    with pytest.raises(ValueError):decode([([0],[0],[],[])])
