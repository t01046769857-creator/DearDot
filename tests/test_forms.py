from uuid import uuid4
import pytest
from pydantic import ValidationError
from backend.samples import samples,seed
from backend.codebook import ITEMS
from backend.store import Entry
from tests.test_data import db
from tests.test_api import client

def test_forms_and_replay(db):
    assert seed(db)==59
    assert seed(db)==0
    cc=client(db)
    assert len(cc.get('/api/class').json()['items'])==30
    for age in (3,4,5):
        assert len([i for i in ITEMS.values() if i['band']==age])==10
    for key,item in ITEMS.items():
        for medium,form in item['forms'].items():
            a=cc.get('/api/children/B',params={'activity':key,'medium':medium}).json()['analysis']
            assert a['condition']['form']==form
            assert ('final' in a['metrics'])==(item['kind']=='answer')
            if not a['rows']:
                assert not a['cards'] and a['limitation']
            if not a['limitation']:
                assert a['baseline_size']==a['follow_size']==1

def test_conditions_and_missing(db):
    seed(db)
    cc=client(db)
    get=lambda key:cc.get('/api/children/B?activity=DD-B0'+key).json()['analysis']
    for key,reason in [('5-10','불일치'),('5-08','상충'),('5-05','후속'),('4-06','직접'),('4-09','판정')]:
        a=get(key)
        assert reason in a['limitation'] and not a['cards'] and all(x is None for x in a['delta'].values())
    m=get('4-01')['metrics']
    assert m['help']['value']==100 and m['supported']['value']==0
    assert get('4-09')['metrics']['final']['value'] is None
    assert get('4-09')['metrics']['participation']['value']==1
    assert get('3-07')['metrics']['alone']['value']==100
    assert get('3-09')['delta']['independent']==100
    for query in ['activity=unknown','activity=DD-B03-01&medium=physical']:
        assert cc.get('/api/children/B?'+query).status_code==422

def test_invalid_observation():
    data=next(e for e in samples() if e.observation.kind=='express').model_dump(mode='json')
    for update in [dict(band=4),dict(code='count_objects'),dict(domain='social'),dict(result=True),
                   dict(form='DD-B03-P'),dict(direct=False),dict(first=False),dict(version='old')]:
        with pytest.raises(ValidationError):
            Entry(**{**data,'observation':{**data['observation'],**update}})

def test_retrieval_scope(db):
    from backend.evidence import retrieve
    seed(db)
    cc=client(db)
    for key,item in ITEMS.items():
        a=cc.get('/api/children/B',params=dict(activity=key,medium='paper' if key=='DD-B03-02' else 'digital')).json()['analysis']
        if a['limitation']:
            assert not a['cards']
            continue
        assert [(c['domain'],c['code'],c['page']) for c in a['cards']]==[(item['domain'],item['code'],item['page'])]
        for k,v in [('band',7),('code','unknown'),('domain','mixed'),('form','DD-B08-P')]:
            assert not retrieve(dict(a,condition=dict(a['condition'],**{k:v})))

def test_verified_text_and_scoped_approval(db,monkeypatch):
    import json
    from backend import evidence
    seed(db)
    cc=client(db)
    root='/api/children/B'
    key='DD-B04-05'
    a=cc.get(root+'?activity='+key).json()['analysis']
    card=a['cards'][0]
    text=dict(evidence=card['id'],educational_interpretation='친구와 차례를 정할 때 각자의 신호를 살펴볼 수 있습니다.',
        further_observation='어떤 신호를 건네는지 살펴보세요.',support_recommendation='다음 차례를 함께 정해 보세요.',
        next_activity='친구와 번갈아 그림을 그려 보세요.')
    def check(**patch):
        return evidence.validate(json.dumps({**text,**patch}),[card])
    for bad in [dict(evidence='DD-NURI-4-01'),dict(educational_interpretation='이 활동에서 살펴볼 과정의 의미를 조심스럽게 제안합니다.'),
                dict(support_recommendation='또래보다 사회성이 뛰어납니다.'),dict(next_activity='물건을 세어 보세요.'),
                dict(educational_interpretation='친구와 놀이하는 중 아동의 발달 수준을 판단합니다.')]:
        with pytest.raises(ValueError):
            check(**bad)
    monkeypatch.setattr(evidence,'generate',lambda a,cards: dict(output=check(),snapshot=a['snapshot'],prompt=a['prompt']))
    def post(kind,**kwargs):
        return cc.post(root+'/'+kind,json=dict(id=str(uuid4()),**kwargs))
    draft=post('drafts',selection=dict(activity=key),snapshot=a['snapshot']).json()
    approved=post('reviews',draft=draft['id'],status='approved',previous=None,text='교사 확인').json()
    body=dict(day='2026-12-24',goal='차례',support='블록',review=approved['id'])
    assert post('plans',activity='DD-B04-01',**body).status_code==409
    assert post('plans',activity=key,**body).status_code==200
    assert post('drafts',selection=dict(activity='DD-B04-01'),snapshot=a['snapshot']).status_code==409
    assert cc.get('/api/class').json()['children'][1]['totals'][key]==2

def test_new_observations_leave_counting_snapshot_stable(db):
    cc=client(db)
    def load():
        return cc.get('/api/children/B?period=month').json()['analysis']
    previous=load()
    seed(db)
    assert load()==previous
    # A paper form cannot relabel an already recorded digital observation.
    path='/api/children/C/observations'
    row=next(samples()).model_dump(mode='json')
    assert cc.post(path,json=row).status_code==200
    assert cc.post(path,json=row).json()['duplicate']
    row['observation'].update(medium='paper',form='DD-B03-P')
    assert cc.post(path,json=row).status_code==409
    row['revision']=2
    assert cc.post(path,json=row).status_code==409

def test_unobserved_and_conflict_do_not_create_outcomes(db):
    cc=client(db)
    path='/api/children/C'
    rows=[entry.model_dump(mode='json') for entry in samples() if entry.observation.activity=='DD-B03-08']
    assert cc.post(path+'/observations',json=rows[0]).status_code==200
    r=rows[1]['observation']
    r.update(help_used=None,help_observed=False)
    assert cc.post(path+'/observations',json=rows[1]).status_code==422
    r.update(missing='도움 사용 여부 미확인')
    assert cc.post(path+'/observations',json=rows[1]).status_code==200
    a=cc.get(path+'?activity=DD-B03-08').json()['analysis']
    assert not {'first','final','independent','assisted'} & a['metrics'].keys()
    assert a['metrics']['alone']['value'] is None
    assert a['metrics']['help']['excluded']==1
    assert a['delta']['help'] is None
    r.update(conflict=True,missing='서로 다른 교사 메모')
    assert cc.post(path+'/observations',json=dict(rows[1],revision=2)).status_code==200
    a=cc.get(path+'?activity=DD-B03-08').json()['analysis']
    assert not a['cards'] and a['limitation']
    assert cc.post(path+'/drafts',json=dict(id=str(uuid4()),snapshot=a['snapshot'],selection=dict(activity='DD-B03-08'))).status_code==503
    assert cc.get(path).json()['history']==[]
