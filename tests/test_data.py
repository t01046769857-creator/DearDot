from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from sqlalchemy import select,func
from backend.store import (connect,initialize,children,records,imports,current,Entry,Conflict,put,fixtures)
from backend.analysis import analyze

@pytest.fixture
def db(tmp_path):
    engine=connect(tmp_path/'test.db')
    initialize(engine)
    yield engine
    engine.dispose()

def example(phase='follow',day='2026-12-18',**kw):
    row=dict(phase=phase,day=day,activity='counting',version='1.0-demo',code='count_objects',medium='digital',
          level=1,result=True,first=True,attempts=1,help_requested=None,help_offered=None,help_used=False,
          help_observed=True,participation=True)
    return dict(ref=str(uuid4()),observation={**row,**kw})

def test_repeatable_seed(db):
    initialize(db)
    with db.connect() as c:
        assert [c.scalar(select(func.count()).select_from(t)) for t in (children,records,imports)]==[6,250,28]
        assert c.exec_driver_sql('pragma foreign_key_check').all()==[]
        assert all(a['data_origin']=='synthetic' for a in c.scalars(select(imports.c.payload)))

def test_period(db):
    with db.connect() as c:
        a,d=list(c.execute(select(children).order_by(children.c.id)).mappings())[::3]
        for p,n,solo in [('day',10,60),('week',20,50),('month',40,42.5)]:
            data=analyze(a,current(c,'A'),p)
            assert data['follow_size']==n
            if p=='month':
                # v0.4 all dates: 20/50. First day: 3/10. Follow-up only: 17/40.
                assert sum(r['result'] and not r['help_used'] for r in data['rows'])==20
                assert data['baseline']['independent']['numerator']==3
                assert data['metrics']['independent']['numerator']==17
            assert data['metrics']['independent']['value']==solo
            assert data['delta']['independent']==solo-30
        assert analyze(d,[])['metrics']['independent']['value'] is None

def test_absent_and_failed_support(db):
    with db.begin() as c:
        d=c.execute(select(children).where(children.c.id=='D')).mappings().one()
        for x in [example('baseline','2026-12-16'),example(help_used=None),example(help_observed=False,help_used=None),
                  example(first=False,result=False,help_used=True,attempts=2),example(medium='paper')]:
            put(c,'D',Entry(**x))
        data=analyze(d,current(c,'D'))
        assert data['other_conditions']==1
        m=data['metrics']
        assert m['help']['value']==100 and m['assisted']['value']==0
        assert m['independent']['denominator']==1 and m['independent']['excluded']==2
        assert m['retries']['value']==1 and m['participation']['value']==1
        assert analyze(d,current(c,'D'),medium='paper')['limitation']

def test_rollback_revision(db):
    e=Entry(**example('baseline'))
    with pytest.raises(RuntimeError),db.begin() as c:
        put(c,'D',e)
        raise RuntimeError()
    with db.begin() as c:
        assert not current(c,'D')
        assert not put(c,'D',e)['duplicate']
        assert put(c,'D',e)['duplicate']
        e.observation.note='정정'
        with pytest.raises(Conflict):
            put(c,'D',e)
        e.revision=2
        put(c,'D',e)
        assert len(current(c,'D'))==1
        assert c.scalar(select(func.count()).select_from(records).where(records.c.child=='D'))==2

def test_freeze_by_observation_group(db):
    with db.begin() as c:
        put(c,'A',Entry(**example('baseline',medium='physical')))
        with pytest.raises(Conflict):
            put(c,'A',Entry(**example('baseline')))
        child=c.execute(select(children).where(children.c.id=='A')).mappings().one()
        assert analyze(child,current(c,'A'),medium='physical')['baseline_size']==1
        assert analyze(child,current(c,'A'))['baseline_size']==10
