"""Local fault probes. No service database or live model calls."""
import json
from uuid import uuid4
import httpx
import pytest
from sqlalchemy import select,func
from backend import store,evidence
from backend.store import actions,imports,initialize,current,connect
from tests.test_data import example,db
from tests.test_api import client

def test_response_lost_reopen(tmp_path):
    path=tmp_path/'drop.db'
    e=connect(path)
    cc=client(e)
    base='/api/children/D'
    body=example('baseline','2026-12-15')
    # Deliberately discard the acknowledgement after the HTTP handler commits.
    cc.post(base+'/observations',json=body)
    cc.close()
    e.dispose()
    e=connect(path)
    cc=client(e)
    assert cc.post(base+'/observations',json=body).json()['duplicate']
    assert cc.get(base).json()['analysis']['baseline_size']==1
    cc.close()
    e.dispose()

def test_import_rejects_actual_and_preserves_rows(db,tmp_path,monkeypatch):
    folder=tmp_path/'imports'
    folder.mkdir()
    with db.connect() as c:
        original=c.scalar(select(imports.c.payload))
    assert original['data_origin']=='synthetic'
    row=dict(original,logical_round_id=str(uuid4()))
    (folder/'deardot-in.json').write_text(json.dumps([row,dict(row,data_origin='actual')]),encoding='utf8')
    monkeypatch.setattr(store,'DATA',tmp_path)
    with pytest.raises(store.Conflict):
        initialize(db)
    with db.connect() as c:
        assert c.scalar(select(func.count()).select_from(imports))==28
        assert not c.execute(select(imports).where(imports.c.id==row['logical_round_id'])).first()

def test_model_error_keeps_numbers_and_no_draft(db,monkeypatch):
    cc=client(db)
    path='/api/children/A'
    a=cc.get(path).json()['analysis']
    def fail(*args,**kwargs):
        raise httpx.ReadTimeout('offline')
    monkeypatch.setattr(evidence.httpx.Client,'post',fail)
    request=dict(id=str(uuid4()),selection={},snapshot=a['snapshot'])
    # Use TestClient.request directly because Client.post is deliberately unavailable.
    assert cc.request('POST',path+'/drafts',json=request).status_code==503
    assert cc.get(path).json()=={'analysis':a,'history':[]}

def test_following_plan_reanalysis_retains_revision(db,monkeypatch):
    cc=client(db)
    path='/api/children/D'
    def send(endpoint,obj):
        response=cc.post(path+'/'+endpoint,json=obj)
        assert response.status_code==200,response.text
        return response.json()
    def snapshot():
        return cc.get(path+'?period=week').json()['analysis']
    def stub(a,cards):
        return dict(prompt=evidence.PROMPT_VERSION,snapshot=a['snapshot'],output={'test_only':a['metrics']})
    monkeypatch.setattr(evidence,'generate',stub)
    def draft(a):
        return send('drafts',dict(id=str(uuid4()),selection=dict(period='week'),snapshot=a['snapshot']))
    send('observations',example('baseline','2026-12-15',help_used=True))
    send('observations',example(day='2026-12-18'))
    a=snapshot()
    x=draft(a)
    r=send('reviews',dict(id=str(uuid4()),draft=x['id'],previous=None,status='approved',text='합성 검토'))
    plan=send('plans',dict(id=str(uuid4()),review=r['id'],day='2026-12-19',goal='다시 세기',support='실물'))
    send('observations',example(day='2026-12-19',help_used=True))
    b=snapshot()
    y=draft(b)
    assert a['baseline']==b['baseline']
    assert a['metrics']['independent']['value']==100 and b['metrics']['independent']['value']==50
    assert x['payload']['snapshot']!=y['payload']['snapshot']
    assert {item['id'] for item in cc.get(path).json()['history']}=={x['id'],y['id'],r['id'],plan['id']}
