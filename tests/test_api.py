from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from backend.main import create_app
from backend.store import env,actions,children
from backend import evidence
from tests.test_data import db,example

def client(db):
    return TestClient(create_app(db),headers={'Authorization':'Bearer '+env['DEARDOT_TEACHER_KEY']})

def test_roles_and_duplicate(db):
    cc=client(db)
    assert TestClient(cc.app).get('/api/class').status_code==401
    assert cc.get('/api/children/Z').status_code==403
    path='/api/children/D/observations'
    entry=example('baseline')
    assert cc.post(path,json={**entry,'origin':'actual'}).status_code==422
    with ThreadPoolExecutor(max_workers=3) as pool:
        result=list(pool.map(lambda _:cc.post(path,json=entry).json()['duplicate'],range(3)))
    assert sorted(result)==[False,True,True]
    entry['observation']['note']='충돌'
    assert cc.post(path,json=entry).status_code==409
    entry['revision']=3
    assert cc.post(path,json=entry).status_code==409
    assert client(db).get('/api/children/D').json()['analysis']['baseline_size']==1
    with db.begin() as c:
        c.execute(children.update().where(children.c.id=='D').values(teacher='revoked'))
    assert cc.get('/api/children/D').status_code==403
    assert cc.post(path,json=entry).status_code==403

def test_lifecycle(db,monkeypatch):
    cc=client(db)
    path='/api/children/D'
    def state():
        return cc.get(path).json()['analysis']
    def draft():
        return dict(id=str(uuid4()),snapshot=state()['snapshot'],selection={})
    def post(name,obj):
        return cc.post(path+'/'+name,json=obj)
    assert post('drafts',draft()).status_code==503
    assert post('observations',example('baseline','2026-12-16',result=False,first=False)).status_code==200
    post('observations',example())
    assert state()['delta']['independent']==100
    def respond(a,cards):
        return dict(snapshot=a['snapshot'],prompt=evidence.PROMPT_VERSION,output={'test':'original'})
    monkeypatch.setattr(evidence,'generate',respond)
    body=draft()
    x=post('drafts',body).json()
    assert post('drafts',body).json()==x
    first=dict(id=str(uuid4()),draft=x['id'],previous=None,status='held',text='관찰 확인 필요')
    assert post('reviews',first).status_code==200
    plan=dict(id=str(uuid4()),day='2026-12-20',goal='수 세기',support='실물',review=first['id'])
    assert post('plans',plan).status_code==409
    second=dict(first,id=str(uuid4()),status='approved',text='다음 관찰')
    assert post('reviews',second).status_code==409
    second['previous']=first['id']
    assert post('reviews',second).status_code==200
    plan['review']=second['id']
    assert post('plans',plan).status_code==200
    assert post('plans',plan).status_code==200
    post('observations',example(day='2026-12-20'))
    assert state()['metrics']['independent']['observed']==1
    assert state()['snapshot']!=body['snapshot']
    h=client(db).get(path).json()['history']
    assert len(h)==4 and h[-1]['payload']['output']=={'test':'original'}
    def stale(a,cards):
        post('observations',example(day='2026-12-20'))
        return respond(a,cards)
    monkeypatch.setattr(evidence,'generate',stale)
    assert post('drafts',draft()).status_code==409
    assert len(cc.get(path).json()['history'])==4

def test_no_fake_citations():
    import json
    valid=dict(educational_interpretation='해당 활동에서 보인 변화입니다.',further_observation='물건을 짚는 동작을 봅니다.',
               support_recommendation='물건을 놓고 함께 셉니다.',evidence='DD-KB-001-01')
    assert evidence.validate(json.dumps(valid),evidence.CARDS)==valid
    for bad in [dict(evidence='fake'),dict(further_observation='독립 성공률 감소를 확인하세요.'),dict(support_recommendation='성공률은 89% 입니다.'),dict(educational_interpretation='발달 장애로 진단합니다.')]:
        with pytest.raises(ValueError):
            evidence.validate(json.dumps({**valid,**bad}),evidence.CARDS)
