"""Regression tests for the generator search and experimental handoff."""
import json
import forge
import invent
import transfer


def check():
    rates = [dict(wins=w,losses=l,values=[0]*12) for w,l in [(9,0),(0,8),(0,1)]]
    assert invent.criterion(dict(enumerate(rates)))[1]==0
    source = {'expr':['or','quiet','recent'],'rival':['xor','near','burst'],'failure':None}
    book = {'total':0,'history':[],'promotions':0}
    entry = invent.advance(book,source,[4,7])
    assert len(entry['recipes'])==3
    assert entry['proposal'] in entry['recipes'].values()
    for stage in [entry['rounds'],*entry['checks']]:
        for arm in stage.values():
            if 'rejected' in arm:
                assert arm['rejected'] < invent.BUDGET
                continue
            assert len(arm['candidates'])==len(arm['train'])==invent.BUDGET
            assert len({forge.signature(e) for e in arm['candidates']})==invent.BUDGET
            assert all(forge.valid(e) for e in arm['candidates'])
            assert arm['expr']==arm['candidates'][arm['train'].index(max(arm['train']))]
            assert set(arm['test'])==set(forge.DOMAINS)
    first = entry['checks'][0]
    assert first==invent.evaluate(entry['proposal'],entry['source'],entry['seed']+100,[4,7])
    if entry['promote']:
        assert book['incumbent']==entry['proposal']
    else:
        assert book['incumbent']==entry['source']['incumbent']
    # Inject a fixture for handoff testing only. This is not an observed promotion.
    task = {'pools':{},'seed':734}
    assert not invent.feed({'promotions':0},source,task)
    fixture = dict(promotions=1,incumbent=['choose','atom','fresh'])
    assert invent.feed(fixture,source,task)
    assert len(task['pools']['invented'])==invent.BUDGET
    assert json.loads(json.dumps(book))==book
    print('PASS: proposal, selection, independent seeds, replay and handoff')


if __name__=='__main__': check()
