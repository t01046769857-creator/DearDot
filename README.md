# DearDot · 교사 관찰실

자연탐구 수 세기의 초기 관찰, 후속 기록, 지표와 근거, AI 초안, 교사 검토와 계획을 연결하는 로컬 시연이다. 합성 자료 전용이다. 이름이나 실제 아동 관찰을 입력하지 않는다. 기존 프로젝트의 DB나 인증을 사용하지 않는다.

## 바로 확인하기

[교사 관찰실](http://127.0.0.1:5190/) · [API 상태](http://127.0.0.1:8020/health) · [구현과 검수 기록](docs/status.md)

로컬 PowerShell에서 아래 명령으로 교사 키를 화면에 표시하지 않고 복사한다. 신뢰하는 PC에서만 사용하고 클립보드 동기화에 주의한다.

```powershell
Set-Location C:\Users\mbc\Desktop\DearDot
Set-Clipboard -Value ((Get-Content -LiteralPath .env | Where-Object { $_ -like 'DEARDOT_TEACHER_KEY=*' }) -replace '^DEARDOT_TEACHER_KEY=', '')
```

키를 붙여넣고 **관찰실 열기**를 누른다. 붙여넣은 뒤 `Set-Clipboard -Value ' '`로 현재 클립보드를 비운다. 마치면 **나가기**를 누른다. 키는 이 PC의 합성 학급에만 쓰는 단일 교사 키다.

1. 아동 A의 디지털 1단계에서 일간·주간·월간을 바꾼다. 수행과 성장, 근거 행, AI 분석의 수치를 대조한다.
2. 현재 시연 DB에서 아동 E → 실물 → 1단계 → 일간 → 최신일을 선택한다. 12월 21일 초기와 22일 후속, 교육 근거, 실제 모델 초안과 교사 승인, 23일 계획을 볼 수 있다. 아동 D는 디지털 1단계로 확인한다.
3. 새 예시는 아직 기록이 없는 동일 아동의 별도 매체·단계에서 **관찰 기록**으로 시작한다. 초기 날짜 다음 날의 후속 관찰을 같은 조건에 저장한다. 도움 사용 여부를 보지 못했다면 미관측으로 둔다. 기준일을 최신일로 갱신한다.
4. **AI 분석**에서 **AI 초안 생성**을 누른다. 교사가 원문과 근거를 확인하고 검토본을 수정·승인하거나 보류한다. 승인 후 **교육 계획**에서 날짜·목표·지원 방법을 저장한다. 수동 계획은 승인된 AI 문장이 없어도 작성할 수 있다. 새로고침으로 저장 여부를 확인한다.

## 현재 PC에서 다시 실행하기

이미 실행 중이면 중복 시작하지 않는다. 8020과 5190은 루프백에서 사용한다. 기존 Ollama의 11434와 로컬 모델은 초안 생성에 필요하다. 모델이 없어도 입력과 분석은 가능하다.

```powershell
# PowerShell 1
Set-Location C:\Users\mbc\Desktop\DearDot
.\.venv\Scripts\python.exe -m uvicorn backend.main:serve --factory --host 127.0.0.1 --port 8020 --no-access-log
```

```powershell
# PowerShell 2
Set-Location C:\Users\mbc\Desktop\DearDot\frontend
npm.cmd run dev
```

다른 PC에서 준비할 때는 Python 3.14와 Node 26을 사용한 검수 환경을 참고한다. 프로젝트 루트에서 `python -m venv .venv`, `.\.venv\Scripts\python.exe -m pip install -r requirements.lock`을 실행하고 frontend에서 `npm.cmd ci`를 실행한다. 프로젝트 루트에 data와 data/imports 디렉터리가 필요하다. .env가 없는 새 환경에서만 .env.example을 .env로 복사하고 DEARDOT_TEACHER_KEY에 충분히 무작위인 로컬 전용 키를 32자 이상 설정한다. 키는 클라이언트 번들이나 Git에 넣지 않는다. `ollama list`에서 .env.example의 모델 설치 여부를 확인한다.

첫 실행 시 빈 로컬 DB에 v0.4 기반 자료가 들어간다. 별도 반입한 합성 JSON, 검수자가 추가한 관찰과 검토 및 계획은 Git에 포함되지 않는다. 새 DB에서는 아동 D와 E의 이번 검수 입력이 자동 재생되지 않는다. 기존 .env와 data/deardot.sqlite3를 덮어쓰거나 삭제하지 않는다.

## 검증

```powershell
Set-Location C:\Users\mbc\Desktop\DearDot
.\.venv\Scripts\python.exe -m pytest -q tests
Set-Location frontend
npm.cmd run build
# 실행 중인 로컬 합성 서비스에서만 사용한다. Chromium과 모델이 필요하다.
$env:DEARDOT_CASE = 'physical'
npm.cmd test -- --config=playwright.config.cjs
Remove-Item Env:DEARDOT_CASE
npm.cmd test -- --config=playwright.config.cjs
```

백엔드 테스트 중 반입 자료 검사는 기존 합성 JSON 4개가 필요한 검사다. 브라우저 검사는 지정된 시연 관찰과 초안·검토·계획이 없으면 실제로 저장한다. 같은 조건의 기존 자료는 재사용한다. 다른 날짜나 관찰을 추가한 뒤에는 기준 수치가 달라질 수 있다. 검수 편의를 위해 DB를 초기화하지 않는다.

## 다섯 영역 시연

아동 C를 선택한 뒤 영역, 활동, 매체를 고른다. 공 옮기기·차례 기다리기·수량 비교는 디지털 기록, 그림 보고 말하기·자유 표현은 지면 기록으로 확인할 수 있다. 활동 목록에 표시하는 만 나이는 양식 기준이며, 기존 아동의 나이 표기와 연결하지 않는다.

관찰은 **관찰 기록**에서 입력하고, 조건이 일치하면 **수행과 성장**에서 초기와 후속을 비교한다. 도움 요청·제공·사용은 별도로 기록한다. 표현형 등에 성공률을 표시하지 않는다. **교육 근거**에서 카드 출처를 확인하고, **AI 분석**에서 초안을 요청해 교사가 검토한다. 교사 승인본은 같은 활동의 계획에 연결한다.

아동 B에는 결측·자료 부족·상충·매체 차이 사례가 준비돼 있다. 새 합성 DB에 별도 사례를 반입하려면 루트에서 `.\.venv\Scripts\python.exe -m backend.samples`를 실행한다. 기존 자료를 초기화하지 않으며 반복 반입은 중복 처리한다.

[2차 개발 및 검수 범위](docs/phase2-nuri.md)
