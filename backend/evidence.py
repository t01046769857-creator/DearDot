"""Only locally reviewed paraphrases. No third-party figures or full text."""
import re
from typing import Literal
import httpx
from pydantic import Field,ValidationError
from .store import Strict,env

BOOK='Frye et al. (2013) · Teaching Math to Young Children · IES/WWC'
SOURCE='DD-SRC-005'
URL='https://ies.ed.gov/ncee/wwc/PracticeGuide/18'
CARDS=[
    dict(id='DD-KB-001-02',page=17,pdf_page=23,title='물건과 수 이름의 일대일 대응',
         purpose='물건을 하나씩 짚으며 수 이름을 한 번씩 연결하는 과정 관찰',
         condition='실제로 물건을 세는 장면에서 확인',limit='화면 정답만으로 짚는 방식은 알 수 없음',
         support='작은 물건을 짚으며 세도록 하고 말과 손의 대응을 살펴본다.',
         keywords=['수 세기','독립 수행','수량','대응']),
    dict(id='DD-KB-001-01',page=40,pdf_page=46,title='관찰 기록을 활용한 후속 지원',
         purpose='세는 순서와 손 움직임을 기록하고 다음 지원을 정하기',
         condition='같은 과제에서 지원 전후를 관찰',limit='기록만으로 어려움의 원인을 단정하지 않음',
         support='짚기와 말하기의 순서가 달라지는 장면을 기록하고 다음 놀이를 조정한다.',
         keywords=['수 세기','과정','후속 관찰','도움','지원'])]
VERSION='dd-kb-001/0.1-local'
PROMPT_VERSION='dd-teacher/2'
from .codebook import ITEMS,condition
FORM_PROMPT='dd-forms-teacher/9'
FORM_KB='dd-nuri/0.1'
NOTICE='https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=141&boardSeq=78084&lev=0&m=0404&opType=N&s=moe&statusYN=W'

# Anchor each interpretation to the task, not a generic age-based assessment.
ANCHORS={
    'body':'몸|동작|움직|공 |공을|공의|공이|공과|공 옮|도구|안전|옮기|운반|위험',
    'speech':'그림|이야기|설명|표현|말|듣|장면|경험|사물|단어|이유',
    'social':'친구|차례|기다|마음|주고받|순서|놀이|의견|협력|나누|함께|서로|감정|기분',
    'art':'소리|그림|그리|표현|리듬|악기|재료|색|작품|미술|창작|도구|선과',
    'nature':'모음|많은 쪽|수량|개수|물건|카드|블록|사물|모양|탐색|짝지|비교|분류|규칙|패턴|세기|수 세|나누|묶음|세는',
}

def prompt_for(data):
    return FORM_PROMPT if 'item' in data else PROMPT_VERSION

def form_cards(data):
    spec=data['condition']
    item=ITEMS.get(spec['activity'])
    if not item or data['limitation'] or spec['medium'] not in item['forms']:
        return []
    if (spec!=condition(item['activity'],spec['medium'],spec['level']) or data['item']!=item
        or not all(r.get(k)==v for r in data['rows'] for k,v in spec.items())):
        return []
    return [dict(id=item['evidence_id'],title=item['title'],version=FORM_KB,
        domain=item['domain'],code=item['code'],source='DD-SRC-007',
        page=item['page'],pdf_page=item['page'],book='교육부 고시 제2019-189호 · 유치원 교육과정',
        url=NOTICE,rights='고시 내용만 참고 · 관찰과 지원은 DearDot 설계 후보',
        purpose=item['purpose']+' · '+item['behavior'],
        condition=item['qualitative']+' · 교사의 직접 관찰이 있는 경우',
        scope='기록된 상황의 행동과 도움 사용에 한정',limit=item['limit'],
        support=item['support'],matches=[item['label'],item['behavior'],spec['form']])]

def retrieve(data):
    if 'item' in data:
        return form_cards(data)
    if data['condition']['code']!='count_objects' or data['limitation']:
        return []
    terms={'수 세기','과정'}
    if data['metrics']['help']['numerator']:
        terms.update(['도움','지원'])
    if data['metrics']['independent']['observed']:
        terms.add('독립 수행')
    if data['delta']['independent'] is not None:
        terms.add('대응')
    cards=[]
    for c in CARDS:
        matches=sorted(terms.intersection(c['keywords']))
        if matches:
            cards.append(dict(**c,matches=matches,source=SOURCE,book=BOOK,url=URL,
                              rights='보고서 공개 표시 PDF 4쪽 · 자체 요약만 사용',version=VERSION))
    return sorted(cards,key=lambda c:-len(c['matches']))

class Generated(Strict):
    educational_interpretation: str = Field(min_length=8,max_length=300)
    further_observation: str = Field(min_length=8,max_length=300)
    support_recommendation: str = Field(min_length=8,max_length=300)
    evidence: str

class FormGenerated(Generated):
    educational_interpretation: str = Field(min_length=20,max_length=190)
    next_activity: str = Field(min_length=8,max_length=300)

class Unavailable(Exception):
    pass

def validate(raw,cards):
    schema=FormGenerated if cards and cards[0].get('domain') else Generated
    result=schema.model_validate_json(raw).model_dump()
    if result['evidence'] not in {x['id'] for x in cards}:
        raise ValueError('unretrieved source')
    for key,s in result.items():
        if key=='evidence':
            continue
        if (re.search(r'증가|감소|하락|상승|떨어[지졌]|줄었|늘었|낮아|높아|향상|악화|성공률|사용률|변화율|[A-Z]{2,}|자료에 따르|참고문헌|[영일이삼사오육칠팔구십백천]+\s*(?:퍼센트|프로|회\b)|[한두세네다섯여섯]+\s*(?:개|번|명)\b',s)
            or not re.search('[가-힣]',s) or
            re.search(r'\d|%|퍼센트|[<>]|https?[:/]|출처|페이지|문헌|DD-|논문|평가점|순위|등수|우월|뒤처|또래|천재|내향|외향|발달|사회성|장애|진단|미숙|뛰어나|성향|산만|하위|상위|잘했|관찰되었|보였습니다|했습니다|확인되었|정상|지연|지능|ADHD|부진|열등|우수|성격|발달 수준|또래보다|확실|반드시|집중력|절반|대부분|[가-힣]+\s*(?:할|십|백)\s*퍼센트',s,re.I)):
            raise ValueError('unverified claim')
    if schema is FormGenerated:
        domain=cards[0]['domain']
        if not re.search(ANCHORS[domain],result['educational_interpretation']) or not re.search(ANCHORS[domain],result['next_activity']):
            raise ValueError('Missing activity context')
        for key,s in result.items():
            if key!='evidence' and re.search(r'모래|삽 중|돌 조각|말하기 능력|증거|의미를 조심스럽게|다음에 직접 볼|제안합니다|행동을 묻|같은 주제의|JSON|[a-zA-Z]|[一-鿿]|순위|효과를|뒤떨어|미적 우수|부족한 아이|협응력을 더|긍정적 변화|더 잘',s):
                raise ValueError('Non-specific or unsupported interpretation')
    return result

def generate(data,cards):
    if data['limitation'] or not cards:
        raise Unavailable('비교할 기록이나 근거가 부족해 해석을 보류합니다.')
    item=data.get('item')
    if cards!=retrieve(data):
        raise Unavailable('검색 결과가 달라졌습니다.')
    model=env['DEARDOT_MODEL']
    facts={k:{f:m[f] for f in ('label','numerator','denominator','value','observed','unit')}
           for k,m in data['metrics'].items() if k not in ('completion','participation')}
    changes={k:v for k,v in data['delta'].items() if v is not None}
    import json
    prompt="""유아 교사에게 수 세기 관찰을 제안하세요. JSON만 반환하세요.
각 문장은 자연스러운 한국어 한 문장. 숫자, 비율, 출처, 인용, 영문, 진단, 능력 단정 금지.
educational_interpretation: 수 이름과 물건을 짝짓는 과정에 관한 조심스러운 교육적 해석. 단일 사례를 일반화하지 마세요.
further_observation: 교사가 직접 확인할 말이나 손동작을 제안하세요. 예를 들어 물건을 빠뜨리거나 다시 짚는지 살펴봅니다.
support_recommendation: 실제 블록이나 장난감을 활용해 수를 세는 구체적인 놀이 방법을 제안하세요.
지표 이름, 수치, 증감 방향, 영어, 평가 용어를 쓰지 마세요. 각 문장은 짧고 부드러운 존댓말로 작성하세요.
직접 본 적 없는 행동은 이미 관찰한 것처럼 쓰지 마세요. 수치와 변화는 별도 표시하므로 재계산하거나 쓰지 마세요.
evidence에는 선택한 근거 ID 하나만 넣으세요. 자료:"""
    inputs=dict(metrics=facts,delta=changes,cards=[{k:c[k] for k in ('id','purpose','support','limit')} for c in cards])
    schema=FormGenerated if item else Generated
    if item:
        inputs['activity']={k:item[k] for k in ('label','title','behavior','mode','qualitative','again')}
        inputs['form']=data['condition']['form']
        inputs['metrics']={k:v for k,v in facts.items() if k in ('help','completed','behavior_seen','alone','final')}
        inputs['delta']={k:v for k,v in changes.items() if k in inputs['metrics']}
        prompt=f"""현재 놀이 주제는 «{item['title']}»입니다. 교사가 다음에 확인할 질문을 한국어로 작성해 주세요.
현재 관찰 목표는 «{item['behavior']}»입니다. 교사 자료는 JSON 끝에 있습니다.
반드시 아래 예시처럼 짧고 자연스러운 존댓말을 쓰되, 예시의 소재는 현재 놀이로 바꾸세요.
예시 (모래 놀이)
educational_interpretation: 모래를 다룰 때 도구를 스스로 고를 시간을 주면 어떤 방법을 떠올릴까요?
further_observation: 손과 삽 중 무엇을 먼저 사용하나요?
support_recommendation: 모래를 옮길 때 무엇을 써 보고 싶니?
next_activity: 물을 조금 섞은 모래로 길을 만들어 보세요.
예시 끝. 지금은 {item['title']}에만 집중하세요. 교육 해석은 질문으로 쓰세요. 수치, 평가, 결과 단정 금지.
evidence 값은 자료 카드 ID를 사용하세요. 자료 """
        if item['domain'] in ('nature','art','body'):
            material='가벼운 공' if item['domain']=='body' else '블록' if item['domain']=='nature' else ('손뼉과 소리' if '리듬' in item['title'] else '색연필과 종이')
            prompt=f"""주제는 {item['title']}입니다. 교사가 아이와 함께 나눌 질문을 한국어로 적어 주세요.
재료는 {material}입니다. 관찰 목표는 {item['behavior']}입니다.
educational_interpretation: {item['title']} 과정에서 아이가 선택하는 방법을 살피는 짧은 질문
further_observation: 교사가 눈여겨볼 행동에 대한 질문
support_recommendation: 아이가 스스로 방법을 찾도록 돕는 질문
next_activity: {material}로 할 수 있는 다음 놀이 질문
예시처럼 짧게 쓰세요. 예시 문체는 '어떤 방법을 사용해 볼까요?'입니다.
숫자와 평가 표현은 금지합니다. evidence에만 카드 ID를 쓰세요.
자료 """
    output_schema=schema.model_json_schema()
    output_schema['properties']['evidence']['enum']=[c['id'] for c in cards]
    body=dict(model=model,stream=False,think=False,format=output_schema,
        options=dict(temperature=0,num_ctx=4096,num_predict=420),
        messages=[dict(role='user',content=prompt+json.dumps(inputs,ensure_ascii=False))])
    try:
        with httpx.Client(timeout=120,trust_env=False) as client:
            for attempt in range(3 if item else 2):
                resp=client.post('http://127.0.0.1:11434/api/chat',json=body)
                resp.raise_for_status()
                obj=resp.json()
                if obj['model']!=model or not obj['done']:
                    raise ValueError('model')
                try:
                    generated=validate(obj['message']['content'],cards)
                    break
                except ValueError:
                    if attempt==(2 if item else 1):
                        raise
                    if item:
                        body['messages'][0]['content']+=f"\\n모든 질문을 {item['title']} 활동의 구체적인 행동과 자료에 맞춰 한 문장으로 써주세요."
                        body['options'].update(temperature=0.24,seed=43+attempt)
                    else:
                        body['messages'][0]['content']+='\n수치와 비교 표현을 모두 빼고 물건 짚기와 말하기에 관한 한국어 제안만 간결하게 쓰세요.'
    except httpx.HTTPError as exc:
        raise Unavailable('Ollama 연결 또는 실행 실패 · 계산된 지표는 유지됩니다.') from exc
    except (ValidationError,ValueError,KeyError,TypeError) as exc:
        raise Unavailable('출력 형식·수치·교육 표현·출처 검증 실패로 초안을 보류했습니다.') from exc
    card=next(c for c in cards if c['id']==generated['evidence'])
    generated.update(observed_facts=facts,performance_change=changes,evidence=card)
    if item:
        generated['interpretation_limit']=card['limit']
    return dict(output=generated,model=model,prompt=prompt_for(data),knowledge=FORM_KB if item else VERSION,
                snapshot=data['snapshot'],policy=data['policy'],start=data['start'],end=data['end'])
