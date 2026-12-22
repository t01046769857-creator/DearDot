"""Independent DearDot demo. The client never selects tenant or provenance."""
import ast
import hashlib
import json
import os
import re
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, model_validator
from .codebook import ITEMS, condition
from sqlalchemy import (JSON, Column, ForeignKey, Integer, MetaData, String, Table,
                        UniqueConstraint, create_engine, event, select)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
ORG = 'dd-synthetic-class'
TEACHER = 'demo-teacher'
env = dict(line.split('=',1) for line in (ROOT/'.env').read_text(encoding='utf8').splitlines()
           if line and not line.startswith('#'))
if env.get('DEARDOT_DATA_ORIGIN') != 'synthetic' or env.get('DEARDOT_DB') != 'deardot.sqlite3':
    raise RuntimeError('Only the isolated synthetic database is allowed')
if len(env.get('DEARDOT_TEACHER_KEY','')) < 32:
    raise RuntimeError('Set a local teacher key')
metadata = MetaData()
children = Table('children', metadata,
    Column('id', String(32), primary_key=True), Column('org',String(64),nullable=False),
    Column('teacher',String(64),nullable=False), Column('age_label', Integer, nullable=False),
    Column('origin', String(20), nullable=False), Column('fixture',JSON,nullable=False))
records = Table('observations', metadata,
    Column('id', Integer, primary_key=True), Column('child', ForeignKey('children.id'),nullable=False),
    Column('source',String(32),nullable=False), Column('origin',String(20),nullable=False),
    Column('ref',String(128),nullable=False), Column('revision',Integer,nullable=False),
    Column('payload',JSON,nullable=False),Column('digest',String(64),nullable=False),
    Column('recorded_at',String(40),nullable=False),
    UniqueConstraint('source','ref','revision'))
# No invented child/tenant binding. These are not part of the analysis query.
imports = Table('unlinked_imports',metadata,
    Column('id',String(36),primary_key=True),Column('file',String(128),nullable=False),
    Column('payload',JSON,nullable=False),Column('digest',String(64),nullable=False))
actions = Table('teacher_history',metadata,
    Column('id',String(36),primary_key=True),Column('child',ForeignKey('children.id'),nullable=False),
    Column('actor',String(64),nullable=False),Column('kind',String(16),nullable=False),
    Column('parent',ForeignKey('teacher_history.id')),Column('payload',JSON,nullable=False),
    Column('created_at',String(40),nullable=False),Column('digest',String(64),nullable=False))

def connect(path):
    engine = create_engine('sqlite:///'+str(path),connect_args={'check_same_thread':False,'timeout':10})
    @event.listens_for(engine, 'connect')
    def configure(db, _):
        db.execute('PRAGMA foreign_keys=ON')
    return engine

def now():
    return datetime.now(timezone.utc).isoformat()

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True,ensure_ascii=False).encode()).hexdigest()

class Conflict(Exception):
    pass

class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True,allow_inf_nan=False)

class Observation(Strict):
    phase: Literal['baseline','follow']
    day: date
    activity: Literal['counting']
    version: Literal['1.0-demo']
    code: Literal['count_objects']
    medium: Literal['digital','paper','physical']
    level: int = Field(ge=1,strict=True)
    result: StrictBool | None
    first: StrictBool | None
    attempts: int | None = Field(ge=0,strict=True)
    help_requested: StrictBool | None
    help_offered: StrictBool | None
    help_used: StrictBool | None
    help_observed: StrictBool
    participation: StrictBool | None
    valid: StrictBool = True
    note: str = Field(default='',max_length=500)

    @model_validator(mode='after')
    def consistent(self):
        if not self.help_observed and self.help_used is not None:
            raise ValueError('Unobserved support cannot have an outcome')
        if self.help_used and self.help_offered is False:
            raise ValueError('Inconsistent support')
        judged = self.first is not None or self.result is not None
        if (self.attempts == 0 or self.participation is False or not self.valid) and judged:
            raise ValueError('No grade without valid participation')
        if self.attempts == 1 and self.first is not None and self.result is not None and self.first != self.result:
            raise ValueError('One attempt has one result')
        if self.participation is False and self.attempts:
            raise ValueError('No attempts without participation')
        return self

class Worksheet(Observation):
    activity: str
    version: str
    code: str
    medium: Literal['digital','paper']
    domain: str
    band: int = Field(strict=True)
    age_basis: Literal['worksheet_only']
    form: str
    kind: str
    completed: StrictBool | None
    behavior_seen: StrictBool | None
    direct: StrictBool
    conflict: StrictBool
    missing: str = Field(max_length=200)

    @model_validator(mode='after')
    def check_item(self):
        if self.activity not in ITEMS or self.level>4:
            raise ValueError('Unknown worksheet')
        for k,v in condition(self.activity,self.medium,self.level).items():
            if getattr(self,k)!=v:
                raise ValueError('Worksheet metadata mismatch')
        if self.kind!='answer' and (self.result is not None or self.first is not None):
            raise ValueError('Ungraded observation')
        if self.result is not None and self.completed is not True:
            raise ValueError('Only a completed answer has a final grade')
        if self.behavior_seen is not None and (not self.direct or self.participation is not True):
            raise ValueError('Direct observation required')
        if self.participation is not True and (self.completed or self.attempts or self.first is not None or self.result is not None):
            raise ValueError('Missing participation')
        if (not self.valid or self.conflict or self.behavior_seen is None or self.completed is None
            or self.help_used is None or self.participation is None
            or (self.kind=='answer' and (self.first is None or self.result is None))) and not self.missing:
            raise ValueError('Reason for unavailable observation required')
        if self.direct and not self.note:
            raise ValueError('Describe observed behavior')
        return self

class Entry(Strict):
    ref: UUID
    revision: int = Field(default=1,ge=1,strict=True)
    observation: Observation | Worksheet

def current(conn,child):
    rows=conn.execute(select(records).where(records.c.child==child,records.c.origin=='synthetic')
                      .order_by(records.c.id)).mappings()
    return list({(r.source,r.ref):dict(**r.payload,source=r.source,ref=r.ref,revision=r.revision)
                 for r in rows}.values())

def put(conn,child,entry,*,source="teacher"):
    ref=str(entry.ref)
    body=entry.observation.model_dump(mode='json')
    history=conn.execute(select(records).where(records.c.source==source,records.c.ref==ref)
                         .order_by(records.c.revision)).mappings().all()
    if history and history[0].child!=child:
        raise Conflict('기록 소유자가 다릅니다.')
    if entry.revision<=len(history):
        if digest(body)!=history[entry.revision-1].digest:
            raise Conflict('같은 ID와 버전에 다른 입력이 있습니다.')
        return {'ref':ref,'revision':entry.revision,'duplicate':True}
    if entry.revision!=len(history)+1 or (history and history[0].payload['phase']!=body['phase']):
        raise Conflict('정정 순서 또는 관찰 구분을 확인하세요.')
    rows=current(conn,child)
    # Each comparison group has its own baseline. Paper does not lock digital.
    group=('activity','version','code','level','medium')
    if history and any(history[0].payload[k]!=body[k] for k in group):
        raise Conflict('관찰 조건을 바꾸는 정정은 지원하지 않습니다.')
    if not history and body['phase']=='baseline' and any(
        r['phase']=='follow' and all(r[k]==body[k] for k in group) for r in rows):
        raise Conflict('후속 기록이 있는 기준점은 원본 ID와 다음 버전으로만 정정할 수 있습니다.')
    conn.execute(records.insert().values(child=child,source=source,origin='synthetic',ref=ref,
                 revision=entry.revision,payload=body,digest=digest(body),recorded_at=now()))
    return {'ref':ref,'revision':entry.revision,'duplicate':False}

def fixtures():
    html=(ROOT/'assets/DearDot_dashboard_v0.4.html').read_text(encoding='utf8')
    kids=ast.literal_eval(re.search(r'const kids=(\[.*?\])\.map',html)[1])
    days=ast.literal_eval(re.search(r'const DAYS=(\[.*?\]);',html)[1])
    for child,age,done,ind,first,base in kids:
        rows=[]
        for j,day in enumerate(days if done else []):
            solo=ind if j==0 else max(0,min(10,base+(0 if j==4 else j%2)))
            for i in range(10):
                success=i<solo+min(10-solo,3)
                # Use the earliest synthetic day as the demonstration baseline.
                body=Observation(phase='baseline' if j==4 else 'follow',day=day,activity='counting',
                    version='1.0-demo',code='count_objects',medium='digital',level=1,result=success,
                    first=i<(first if j==0 else min(solo,base)),attempts=None,
                    help_requested=None,help_offered=None,help_observed=True,help_used=i>=solo and success,
                    participation=True).model_dump(mode='json')
                rows.append(dict(child=child,origin='synthetic',source='v0.4',ref=f'{child}-{day}-{i}',
                                 revision=1,payload=body,digest=digest(body),recorded_at=now()))
        yield dict(id=child,org=ORG,teacher=TEACHER,age_label=age,origin='synthetic',
                   fixture=dict(day=days[0],done=done,quota=2)),rows

def import_projections(c):
    for path in sorted((DATA/'imports').glob('deardot-*.json')):
        for row in json.loads(path.read_text(encoding='utf-8-sig')):
            if (row.get('contract_version')!='1.1' or row.get('data_origin')!='synthetic'
                or row.get('interpretation') is not None or not row.get('activity_version')):
                raise Conflict('허용되지 않은 자료')
            key=str(UUID(row['logical_round_id']))
            old=c.execute(select(imports.c.digest).where(imports.c.id==key)).scalar()
            if old and old!=digest(row):
                raise Conflict('원본 충돌')
            if not old:
                c.execute(imports.insert().values(id=key,file=path.name,payload=row,digest=digest(row)))

def initialize(engine):
    metadata.create_all(engine)
    with engine.begin() as c:
        if not c.execute(select(children.c.id).limit(1)).first():
            for child,rows in fixtures():
                c.execute(children.insert(),child)
                if rows:
                    c.execute(records.insert(),rows)
        import_projections(c)

if __name__=='__main__':
    engine=connect(DATA/env['DEARDOT_DB'])
    initialize(engine)
    with engine.connect() as c:
        for t in [children,records,imports]:
            print(t.name,len(c.execute(select(t.c.id)).all()))
        print(c.exec_driver_sql('pragma integrity_check').scalar(),c.exec_driver_sql('pragma foreign_key_check').all())
