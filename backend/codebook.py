"""Local pilot codebook. Worksheet band is not an inferred child age."""
VERSION = 'dd-forms/0.1'
DOMAINS = {
    'body': ('신체운동·건강',10,'움직임과 건강·안전 행동을 직접 살핀다','화면 선택으로 운동 발달이나 안전 습관을 추정하지 않는다'),
    'speech': ('의사소통',11,'듣고 말하거나 이야기를 구성하는 장면을 본다','표현의 길이로 언어 수준을 단정하지 않는다'),
    'social': ('사회관계',12,'감정 표현과 함께 정하는 과정을 본다','한 번의 상호작용으로 사회성이나 성격을 추정하지 않는다'),
    'art': ('예술경험',13,'소리·재료를 발견하고 표현하는 방식을 본다','작품의 아름다움이나 창의성을 채점하지 않는다'),
    'nature': ('자연탐구',14,'수량·모양·규칙을 탐색하는 과정을 본다','특정 과제의 수행을 수학 능력 전체로 일반화하지 않는다'),
}
KINDS = {
    'observe': ('교사 관찰','동작과 상황을 직접 확인한 장면','다른 상황에서도 직접 관찰'),
    'express': ('표현','스스로 고른 표현 방법과 과정','다른 표현 수단을 제공하고 선택 과정 관찰'),
    'interact': ('상호작용','상대의 반응과 이어진 행동','상대나 놀이 상황을 바꿔 다시 관찰'),
    'explore': ('탐색','시도한 방법과 바꾼 방법','다른 재료로 탐색 과정을 다시 관찰'),
    'answer': ('정답 판정','제시 조건과 선택한 답, 사용한 전략','같은 과제에서 풀이 과정을 다시 확인'),
}
# Notion 4396bf94facc81149331fd3bcbf47656 §02. Two per domain in source order.
BANDS = {
3:[
 ('animal','동물 동작','observe','동물 흉내를 내며 몸을 움직이기','편한 동물 동작을 골라 함께 움직여 보세요.'),
 ('situation','안전 상황','explore','멈춰야 하는 상황을 찾아보기','그림에서 멈출 곳을 함께 찾아보세요.'),
 ('describe','그림 보고 말하기','express','그림 속 장면을 말이나 몸짓으로 표현하기','그림에서 눈에 띄는 것을 이야기해 보세요.'),
 ('listen','듣고 고르기','answer','들려준 사물과 같은 그림을 고르기','친숙한 사물 이름을 천천히 들려주세요.'),
 ('feeling','기분 표현','express','자기 기분을 말이나 표정으로 표현하기','인형을 통해 기분을 표현해 보세요.'),
 ('together','함께 놀이','interact','친구의 놀이에 응답하며 함께 놀기','친구와 나란히 블록을 놓아 보세요.'),
 ('sounds','색·소리 탐색','explore','색이나 소리를 골라 다른 방식으로 탐색하기','여러 재료의 색과 소리를 찾아보세요.'),
 ('free','자유 표현','express','스스로 고른 재료로 느낌을 표현하기','원하는 도구로 자유롭게 흔적을 남겨 보세요.'),
 ('objects','사물 세기','answer','사물을 짚으며 수량을 말하기','장난감을 옮기며 수 이름을 연결해 보세요.'),
 ('shape','모양','explore','닮은 모양 찾기','주변의 물건에서 비슷한 모양을 찾아보세요.')],
4:[
 ('ball','공 옮기기','observe','도구로 공을 옮기며 움직임 조절하기','가벼운 공을 천천히 옮겨 보세요.'),
 ('safe','안전한 놀이','observe','놀이 공간과 주변을 확인하기','놀이할 자리를 함께 살펴보세요.'),
 ('picture','그림 이야기','express','그림 속 인물과 사건을 이어 말하기','그림 속 다음 장면을 이야기해 보세요.'),
 ('sequence','순서','explore','이야기 장면을 순서대로 구성하기','장면 그림을 놓고 이야기를 이어 보세요.'),
 ('share','나누기','interact','놀이 도구를 친구와 나누는 방법 정하기','친구와 재료를 나누는 방법을 이야기해 보세요.'),
 ('turns','차례 기다리기','interact','친구와 차례를 정하고 주고받기','친구와 번갈아 블록을 놓아 보세요.'),
 ('rhythm','리듬','express','소리를 반복하거나 바꾸어 표현하기','손뼉과 악기로 리듬을 만들어 보세요.'),
 ('drawing','그림 표현','express','다양한 재료로 느낌을 그리기','원하는 색과 선으로 느낌을 나타내 보세요.'),
 ('compare','수량 비교','answer','두 모음에서 더 많은 쪽을 찾기','물건을 나란히 놓고 수량을 비교해 보세요.'),
 ('pattern','분류·패턴','explore','사물의 공통점으로 분류하고 반복하기','색이나 모양으로 나누고 무늬를 만들어 보세요.')],
5:[
 ('motion','움직임 연결','observe','서로 다른 움직임을 연결하기','안전한 공간에서 동작을 이어 보세요.'),
 ('safety','안전 방법','explore','위험한 상황에서 안전한 방법 찾기','그림을 보며 도움을 청할 방법을 찾아보세요.'),
 ('story','이야기 구성','express','자신의 경험을 이야기로 구성하기','경험한 일을 그림으로 이어 이야기해 보세요.'),
 ('reason','이유 표현','express','자기 생각과 이유를 표현하기','선택한 이유를 말이나 그림으로 표현해 보세요.'),
 ('opinion','의견 조율','interact','친구의 의견을 듣고 놀이 방법 정하기','서로 원하는 놀이 방법을 함께 정해 보세요.'),
 ('cooperate','협력','interact','친구와 역할을 나누고 함께 수행하기','함께 만들기에 필요한 역할을 나눠 보세요.'),
 ('create','창작','express','재료를 선택해 작품 만들기','재료를 새롭게 조합해 보세요.'),
 ('artstory','작품 이야기','express','작품을 만든 과정을 표현하기','작품에서 이야기하고 싶은 부분을 골라 보세요.'),
 ('split','합치기·나누기','explore','사물을 합치고 나누며 수량 확인하기','블록을 나누고 다시 모아 보세요.'),
 ('rule','규칙','explore','반복 규칙을 찾고 다른 규칙 시도하기','반복 무늬를 이어 놓고 바꾸어 보세요.')],
}
ITEMS = {}
for age, rows in BANDS.items():
    for pos, (key,title,kind,behavior,support) in enumerate(rows):
        domain = list(DOMAINS)[pos//2]
        label,page,goal,limit = DOMAINS[domain]
        mode,field,again = KINDS[kind]
        activity = f'DD-B0{age}-{pos+1:02d}'
        ITEMS[activity] = dict(activity=activity,version=VERSION,code=f'{domain}.{key}',
            title=title,domain=domain,label=label,band=age,age_basis='worksheet_only',
            kind=kind,mode=mode,behavior=behavior,purpose=goal,qualitative=field,again=again,
            support=support,limit=limit,page=page,forms={m:f'DD-B0{age}-{v}' for m,v in
                [('digital','D'),('paper','P')]},status='설계 후보',evidence_id=f'DD-NURI-{age}-{pos+1:02d}')

def condition(activity,medium,level):
    if activity=='counting':
        return dict(activity=activity,version='1.0-demo',code='count_objects',medium=medium,level=level)
    item=ITEMS[activity]
    return dict(activity=activity,version=VERSION,code=item['code'],medium=medium,level=level,
                domain=item['domain'],form=item['forms'][medium],band=item['band'],
                age_basis=item['age_basis'],kind=item['kind'])
