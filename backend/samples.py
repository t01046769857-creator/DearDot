"""Deliberate local import, never run as an API startup side effect."""
from uuid import uuid5,NAMESPACE_URL
from .codebook import ITEMS,condition
from .store import DATA,env,Entry,connect,initialize,put

def samples():
    for key,item in ITEMS.items():
        for phase,day in [('baseline','2026-12-15'),('follow','2026-12-22')]:
            if key=='DD-B05-05' and phase=='follow':
                continue
            initial=phase=='baseline'
            mismatch=key=='DD-B05-10' and not initial
            conflict=key=='DD-B05-08' and not initial
            indirect=key=='DD-B04-06' and not initial
            unfinished=key=='DD-B04-01' and not initial
            unjudged=key=='DD-B04-09' and not initial
            supported=initial or unfinished
            graded=item['kind']=='answer' and not unjudged
            missing=('화면 선택만 있고 또래 행동은 보지 못함' if indirect else
                     '같은 장면에 대한 두 관찰이 달라 확인 필요' if conflict else
                     '제시한 수량 확인 불가' if unjudged else '')
            yield Entry(ref=uuid5(NAMESPACE_URL,'deardot/form-demo/1/'+key+'/'+phase),observation={
                **condition(key,'paper' if mismatch or key=='DD-B03-02' else 'digital',1),
                'phase':phase,'day':day,'participation':True,'completed':not unfinished,
                'help_requested':None,'help_offered':supported,'help_used':supported,'help_observed':True,
                'attempts':(2 if initial else 1) if graded else None,
                'first':not initial if graded else None,'result':True if graded else None,
                'direct':not indirect,'behavior_seen':None if indirect else not unfinished,
                'conflict':conflict,'missing':missing,
                'note':'합성 시나리오 · '+item['behavior']+' · '+(missing or (
                    '지원 후 활동 중단' if unfinished else '도움 사용' if initial else '도움 없이 마침'))})

def seed(engine):
    with engine.begin() as c:
        c.exec_driver_sql('BEGIN IMMEDIATE')
        return sum(not put(c,'B',e,source='worksheet-demo-v1')['duplicate'] for e in samples())

if __name__=='__main__':
    engine=connect(DATA/env['DEARDOT_DB'])
    initialize(engine)
    print('Synthetic B, new rows',seed(engine))
