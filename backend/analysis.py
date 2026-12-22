"""Pure, versioned observation arithmetic. One observation is one task, not one attempt."""
from collections import Counter
from datetime import date,timedelta
from .store import digest

METRICS={'first':'첫 시도 성공률','final':'최종 성공률','independent':'독립 성공률',
         'help':'도움 사용률','assisted':'도움받은 성공률','retries':'재시도 수',
         'participation':'유효 참여일','completion':'계획 완료율'}
PERIODS={'day':1,'week':7,'month':30}
POLICY='dd-count-demo/1'

def metrics(rows,plan,from_day,to_day):
    def compute(key):
        reasons=Counter()
        values=[]
        for r in rows:
            reason=None
            value=None
            if not r['valid']:
                reason='무효 관찰'
            elif key=='participation':
                if r['participation'] is None:
                    reason='참여 미관측'
                else:
                    value=r['day'] if r['participation'] else ''
            elif key=='retries':
                if not r['attempts']:
                    reason='시도 수 미관측 또는 미수행'
                else:
                    value=r['attempts']-1
            elif key in ('help','independent','assisted') and (
                    not r['help_observed'] or r['help_used'] is None):
                reason='도움 사용 여부 미관측'
            elif key=='help':
                value=r['help_used']
            elif key=='first':
                value=r['first']
            elif key=='final':
                value=r['result']
            elif key in ('independent','assisted') and r['result'] is not None:
                value=r['result'] and (r['help_used'] is (key=='assisted'))
            if value is None:
                reasons[reason or '판정 미관측']+=1
            else:
                values.append(value)
        count=len(values)
        numerator=denominator=val=None
        if key=='completion':
            recorded=bool(plan and from_day<=plan['day']<=to_day)
            denominator=plan['quota'] if recorded else None
            numerator=plan['done'] if recorded else None
            count=int(recorded)
            reasons=Counter() if recorded else Counter({'해당 기간의 계획 원본 없음':1})
            unit='%'
        elif key=='participation':
            unit='일'
            if count:
                numerator=val=len(set(values)-{''})
        elif key=='retries':
            unit='회'
            if count:
                numerator=val=sum(values)
        else:
            unit='%'
            numerator=sum(values) if count else None
            denominator=count
        if denominator:
            val=round(numerator*100/denominator,2)
        return dict(label=METRICS[key],value=val,unit=unit,numerator=numerator,denominator=denominator,
                    observed=count,excluded=sum(reasons.values()),reasons=dict(reasons))
    return {k:compute(k) for k in METRICS}

def counting(child,records,period='day',end=None,medium='digital',level=1):
    spec=dict(activity='counting',version='1.0-demo',code='count_objects',medium=medium,level=level)
    matching=[r for r in records if all(r[k]==v for k,v in spec.items())]
    end=end or max((r['day'] for r in matching),default=child['fixture']['day'])
    start=(date.fromisoformat(end)-timedelta(days=PERIODS[period]-1)).isoformat()
    baseline=[r for r in matching if r['phase']=='baseline' and r['day']<=end]
    follow=[r for r in matching if r['phase']=='follow' and start<=r['day']<=end]
    cutoff=max((r['day'] for r in baseline),default=None)
    before=metrics(baseline,None,start,end)
    after=metrics(follow,child['fixture'],start,end)
    reason=None
    if not baseline:
        reason='같은 조건의 초기 관찰 없음'
    elif not follow:
        reason='기간 내 후속 관찰 없음'
    elif any(r['day']<=cutoff for r in follow):
        reason='초기 관찰 이후인지 날짜로 확인할 수 없음'
    elif not any(before[k]['value'] is not None and after[k]['value'] is not None
                 for k in ('first','final','independent','help')):
        reason='비교 가능한 지표 부족'
    delta={}
    for k in METRICS:
        a,b=before[k]['value'],after[k]['value']
        delta[k]=(round(b-a,2) if not reason and a is not None and b is not None
                  and k not in ('retries','participation','completion') else None)
    evidence=sorted(baseline+follow,key=lambda r:(r['day'],r['ref']))
    result=dict(policy=POLICY,child=child['id'],origin='synthetic',period=period,start=start,end=end,
                condition=spec,baseline_day=cutoff,baseline=before,metrics=after,delta=delta,
                limitation=reason,other_conditions=len(records)-len(matching),
                rows=evidence,baseline_size=len(baseline),follow_size=len(follow))
    return dict(**result,snapshot=digest(result))

# Keep the v1 snapshot stable, including its definition of other conditions.
from .codebook import ITEMS, condition

def process_metrics(rows,graded):
    base=metrics(rows,None,'','')
    out={k:base[k] for k in (('first','final','independent','assisted') if graded else ())}
    fields={'behavior_seen':'목표 행동 관찰 비율','completed':'활동 마침 비율',
            'alone':'도움 없이 마침','supported':'도움 사용 후 마침',
            'help_requested':'도움 요청률','help_offered':'도움 제공률'}
    for key,label in fields.items():
        counts=[]
        reasons=Counter()
        for r in rows:
            if not r['valid']:
                reasons['무효 관찰']+=1
                continue
            if key in ('alone','supported'):
                value=(r['completed'] and r['help_used']==(key=='supported')
                       if r['completed'] is not None and r['help_observed'] and r['help_used'] is not None else None)
            else:
                value=r[key]
            if value is None:
                reasons[r['missing'] or '미관측']+=1
            else:
                counts.append(value)
        n=len(counts)
        out[key]=dict(label=label,value=round(sum(counts)*100/n,2) if n else None,unit='%',
            numerator=sum(counts) if n else None,denominator=n,observed=n,excluded=sum(reasons.values()),reasons=dict(reasons))
    return {**out,**{k:base[k] for k in ('help','retries','participation')}}

def analyze(child,records,period='day',end=None,medium='digital',level=1,activity='counting'):
    if activity=='counting':
        return counting(child,[r for r in records if r['activity']==activity],period,end,medium,level)
    spec=condition(activity,medium,level)
    same=[r for r in records if r['activity']==activity]
    matched=[r for r in same if all(r.get(k)==v for k,v in spec.items())]
    end=end or max((r['day'] for r in matched),default=child['fixture']['day'])
    start=(date.fromisoformat(end)-timedelta(days=PERIODS[period]-1)).isoformat()
    baseline=[r for r in matched if r['phase']=='baseline' and r['day']<=end]
    follow=[r for r in matched if r['phase']=='follow' and start<=r['day']<=end]
    cutoff=max((r['day'] for r in baseline),default=None)
    graded=spec['kind']=='answer'
    before,after=[process_metrics(rows,graded) for rows in (baseline,follow)]
    rows=sorted(baseline+follow,key=lambda r:(r['day'],r['ref']))
    reason=None
    if not baseline or not follow:
        reason=('매체·단계 등 조건 불일치' if len(same)>len(matched) else
                '같은 조건의 초기 관찰 없음' if not baseline else '기간 내 후속 관찰 없음')
    elif any(r['day']<=cutoff for r in follow):
        reason='초기 이후인지 날짜로 확인 불가'
    elif any(r['conflict'] for r in rows):
        reason='상충 관찰 · 교사 확인 필요'
    elif any(not m['behavior_seen']['observed'] for m in [before,after]):
        reason='목표 행동의 직접 관찰 부족'
    elif graded and any(not m['final']['observed'] for m in [before,after]):
        reason='결과 판정 자료 부족'
    delta={k:round(m['value']-before[k]['value'],2)
           if not reason and m['unit']=='%' and m['value'] is not None and before[k]['value'] is not None
           else None for k,m in after.items()}
    result=dict(policy='dd-observe/0.1',child=child['id'],origin='synthetic',period=period,start=start,end=end,
        condition=spec,baseline_day=cutoff,baseline=before,metrics=after,delta=delta,
        limitation=reason,other_conditions=len(same)-len(matched),rows=rows,
        baseline_size=len(baseline),follow_size=len(follow),item=ITEMS[activity])
    return dict(**result,snapshot=digest(result))
