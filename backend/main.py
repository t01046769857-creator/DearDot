"""Synthetic-only teacher workspace. No external data or outbound plans."""
from collections import Counter
from contextlib import contextmanager
from datetime import date
from secrets import compare_digest
from typing import Annotated,Literal
from uuid import UUID
from fastapi import Query,FastAPI,APIRouter,Depends,Header,HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from pydantic import Field,model_validator
from .codebook import ITEMS

from . import evidence
from .analysis import analyze
from .store import (DATA,env,ORG,TEACHER,children,actions,imports,records,
                    connect,initialize,now,current,put,Conflict,digest,Strict,Entry)

class Target(Strict):
    activity:str='counting'

    @model_validator(mode='after')
    def known(self):
        if self.activity!='counting' and self.activity not in ITEMS:
            raise ValueError('Unknown activity')
        return self

class Selection(Target):
    period: Literal['day','week','month']='day'
    end: date | None=None
    medium: Literal['digital','physical','paper']='digital'
    level: int=Field(default=1,ge=1)

    @model_validator(mode='after')
    def valid_form(self):
        if self.activity in ITEMS and (self.medium=='physical' or self.level>4):
            raise ValueError('Unknown form or condition')
        return self

class Draft(Strict):
    id: UUID
    selection: Selection
    snapshot: str=Field(pattern='^[0-9a-f]{64}$')

class Review(Strict):
    id: UUID
    draft: UUID
    previous: UUID | None
    status: Literal['edited','approved','held']
    text: str=Field(min_length=1,max_length=1500)

class Plan(Target):
    id: UUID
    day: date
    goal: str=Field(min_length=1,max_length=400)
    support: str=Field(min_length=1,max_length=500)
    review: UUID | None=None

def authorize(authorization: Annotated[str|None,Header()]=None):
    if not compare_digest((authorization or '').encode(),('Bearer '+env['DEARDOT_TEACHER_KEY']).encode()):
        raise HTTPException(401,'로컬 교사 키를 확인하세요.')

def scope():
    return (children.c.org==ORG)&(children.c.teacher==TEACHER)&(children.c.origin=='synthetic')

def owner(c,kid):
    r=c.execute(select(children).where(scope(),children.c.id==kid)).mappings().one_or_none()
    if not r:
        raise HTTPException(403,'담당 자료가 아닙니다.')
    return r

def state(c,kid,selection):
    child=owner(c,kid)
    data=analyze(child,current(c,kid),**selection.model_dump(mode='json'))
    return dict(**data,cards=evidence.retrieve(data),prompt=evidence.prompt_for(data))

def fingerprint(body):
    data=body.model_dump(mode="json")
    target=data.get("selection",data)
    if target.get("activity")=="counting":
        target.pop("activity")
    return digest(data)

def existing(c,kid,kind,body):
    owner(c,kid)
    x=c.execute(select(actions).where(actions.c.id==str(body.id))).mappings().first()
    if x and (x.child!=kid or x.kind!=kind or x.digest!=fingerprint(body)):
        raise Conflict('이미 사용된 요청 식별자입니다.')
    return dict(x) if x else None

def append(c,kid,kind,body,payload,parent=None):
    x=dict(id=str(body.id),child=kid,kind=kind,payload=payload,actor=TEACHER,
           digest=fingerprint(body),parent=parent,created_at=now())
    c.execute(actions.insert(),x)
    return x

def action(c,kid,id,kind):
    x=c.execute(select(actions).where(actions.c.id==str(id), actions.c.child==kid,
                                     actions.c.kind==kind)).mappings().first()
    if not x:
        raise HTTPException(404,'연결할 기록이 없습니다.')
    return x

def latest(c,parent):
    return c.execute(select(actions.c.id).where(actions.c.parent==parent,
            actions.c.kind=='review').order_by(actions.c.created_at.desc())).scalar()

def fresh(c,kid,draft):
    current_state=state(c,kid,Selection(**draft.payload['selection']))
    if draft.payload.get('prompt')!=current_state['prompt']:
        raise Conflict('이전 버전의 초안입니다. 재분석이 필요합니다.')
    if current_state['snapshot']!=draft.payload['snapshot']:
        raise Conflict('분석 자료가 달라졌습니다. 다시 분석하세요.')

def create_app(engine):
    initialize(engine)
    app=FastAPI(title='DearDot · 합성 교사 시연',version='0.1')
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
    router=APIRouter(prefix='/api',dependencies=[Depends(authorize)])

    @contextmanager
    def write():
        try:
            with engine.begin() as c:
                if c.dialect.name=='sqlite':
                    c.exec_driver_sql('BEGIN IMMEDIATE')
                yield c
        except IntegrityError as err:
            raise Conflict('기록 충돌 · 새로고침 후 확인하세요.') from err

    @app.exception_handler(Conflict)
    async def conflict(request,exc):
        return JSONResponse({'detail':str(exc)},409)

    @app.get('/health')
    def health():
        with engine.connect() as c:
            c.execute(select(children.c.id).limit(1))
        return {'status':'ok','origin':'synthetic'}

    @router.get('/class')
    def roster():
        with engine.connect() as c:
            group=c.execute(select(children).where(scope()).order_by(children.c.id)).mappings().all()
            summaries=[]
            for kid in group:
                rows=current(c,kid['id'])
                a=analyze(kid,rows)
                summaries.append(dict(id=kid['id'],totals=Counter(r['activity'] for r in rows),age=kid['age_label'],end=a['end'],
                        follow=a['follow_size'],base=a['baseline_size'],solo=a['metrics']['independent']))
            unlinked=Counter(r['activity_slug'] for r in c.scalars(select(imports.c.payload)))
        return dict(items=list(ITEMS.values()),class_id=ORG,children=summaries,unlinked=unlinked,model=env['DEARDOT_MODEL'])

    @router.get('/children/{kid}')
    def inspect(kid:str,selection:Annotated[Selection,Query()]):
        with engine.connect() as c:
            data=state(c,kid,selection)
            history=[dict(x) for x in c.execute(select(actions).where(actions.c.child==kid)
                       .order_by(actions.c.created_at.desc())).mappings()]
            return dict(analysis=data,history=history)

    @router.post('/children/{kid}/observations')
    def observe(kid:str,body:Entry):
        with write() as c:
            owner(c,kid)
            return put(c,kid,body)

    @router.post('/children/{kid}/drafts')
    def draft(kid:str,body:Draft):
        with engine.connect() as c:
            old=existing(c,kid,'draft',body)
            if old:
                return old
            a=state(c,kid,body.selection)
            if a['snapshot']!=body.snapshot:
                raise Conflict('자료가 변경되었습니다.')
        try:
            result=evidence.generate(a,a['cards'])
        except evidence.Unavailable as exc:
            raise HTTPException(503,str(exc)) from exc
        with write() as c:
            old=existing(c,kid,'draft',body)
            if old:
                return old
            if state(c,kid,body.selection)['snapshot']!=body.snapshot:
                raise Conflict('생성 중 자료가 바뀌어 초안을 보존하지 않았습니다.')
            result.update(selection=body.selection.model_dump(mode='json'),
                          sources=[[r['ref'],r['revision']] for r in a['rows']])
            return append(c,kid,'draft',body,result)

    @router.post('/children/{kid}/reviews')
    def review(kid:str,body:Review):
        with write() as c:
            old=existing(c,kid,'review',body)
            if old:
                return old
            original=action(c,kid,body.draft,'draft')
            fresh(c,kid,original)
            if latest(c,original.id)!=(str(body.previous) if body.previous else None):
                raise Conflict('다른 검토가 저장되었습니다. 최신 검토를 확인하세요.')
            return append(c,kid,'review',body,body.model_dump(mode='json'),original.id)

    @router.post('/children/{kid}/plans')
    def plan(kid:str,body:Plan):
        with write() as c:
            old=existing(c,kid,'plan',body)
            if old:
                return old
            if body.review:
                r=action(c,kid,body.review,'review')
                if r.payload['status']!='approved' or latest(c,r.parent)!=r.id:
                    raise Conflict('최신 승인본만 연결할 수 있습니다.')
                d=action(c,kid,r.parent,'draft')
                if d.payload['selection'].get('activity','counting')!=body.activity:
                    raise Conflict('승인본과 활동이 다릅니다.')
                fresh(c,kid,d)
            return append(c,kid,'plan',body,body.model_dump(mode='json'),
                          str(body.review) if body.review else None)
    app.include_router(router)
    return app

def serve():
    return create_app(connect(DATA/env['DEARDOT_DB']))
