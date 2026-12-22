import {useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {Numbers,Trace,Observations,Interpretation,Plans,Sources} from './views'
import type {Detail,Roster} from './types'
import {format,labels} from './types'
import './base.css'
import './style.css'

const tabs=['수행과 성장','관찰 기록','AI 분석','교육 계획','교육 근거']
const periods={day:'일간',week:'주간',month:'월간'}
function Mark(){
 return <span className="brand">DearDot<b>.</b></span>
}
function Pebbles(){
 return <svg aria-hidden="true" viewBox="0 0 212 98" className="pebbles">
  <path fill="#dfd5f4" d="M14 85Q29 56 68 63T121 62Q157 35 203 85Z"/>
  <g stroke="#46816b" strokeWidth="3" fill="#86bf9b"><path d="M101 72Q110 44 101 24" fill="none"/><path d="M106 51Q96 27 67 33Q71 54 106 51ZM106 40Q109 13 137 12Q138 37 106 40Z"/></g>
  <path d="M77 84C69 65 82 52 104 52S135 66 130 84" fill="#f2be59"/>
  <path d="M37 84C31 66 43 58 55 58S77 66 74 84" fill="#9673cb"/>
  <path d="M133 84Q132 46 159 45T185 84" fill="#b7a0e6"/>
  {[52,103,156].map((x,i)=><g transform={'translate('+x+' '+[72,66,61][i]+')'} key={x} fill="#403755"><circle cx="-5" r="1.6"/><circle cx="5" r="1.6"/><path d="M-3 4Q0 8 3 4" stroke="#403755" strokeWidth="1.6" fill="none"/></g>)}
  <path d="M18 85H197" stroke="#67469f" strokeWidth="2" strokeLinecap="round"/>
  <circle r="5" cx="40" cy="35" fill="#edb846"/><circle r="3.5" cx="180" cy="25" fill="#a18ad8"/>
 </svg>
}
function App(){
 const [key,setKey]=useState(sessionStorage.getItem('dd-key')??'')
 const [kids,setKids]=useState<Roster>()
 const [id,choose]=useState(sessionStorage.getItem('dd-id')??'')
 const [tab,show]=useState(Number(sessionStorage.getItem('dd-tab')??0))
 const [period,select]=useState(sessionStorage.getItem('dd-period')??'day')
 const [activity,pick]=useState(sessionStorage.getItem('dd-activity')??'counting')
 const [medium,media]=useState(sessionStorage.getItem('dd-medium')??'digital')
 const [level,step]=useState(Number(sessionStorage.getItem('dd-level')??1))
 const [end,asof]=useState(sessionStorage.getItem('dd-end')??'')
 const [busy,save]=useState('')
 const [error,fail]=useState('')
 const [notice,notify]=useState('')
 const [detail,display]=useState<Detail>()
 const [revision,reload]=useState(0)
 const lock=useRef(false)
 const base='/api/children/'+id
 const query=new URLSearchParams({activity,period,medium,level:String(level),...(end?{end}:{})})
 async function call<T>(path:string,data?:object):Promise<T>{
   const r=await fetch(path,{method:data?'POST':'GET',headers:{Authorization:'Bearer '+key,'Content-Type':'application/json'},body:data?JSON.stringify(data):undefined})
   if(r.status===401){logout();throw Error('교사 키가 올바르지 않습니다.')}
   if(r.status===422)throw Error('참여·완료·도움과 관찰 여부를 확인하세요. 관측하지 못했다면 사유를 남겨 주세요.')
   if(!r.ok){const e=await r.json();throw Error(typeof e.detail==='string'?e.detail:'서버 요청 실패')}
   return r.json()
 }
 function logout(){
  for(const k of ['key','id','tab','period','level','medium','end','activity'])sessionStorage.removeItem('dd-'+k)
  setKey('');setKids(undefined);choose('');display(undefined);show(0);notify('');fail('')
 }
 useEffect(()=>{
   if(!key)return
   let ignore=false
   Promise.all([call<Roster>('/api/class'),id?call<Detail>(base+'?'+query):undefined]).then(([roster,details])=>{
     if(ignore)return
     sessionStorage.setItem('dd-key',key)
     setKids(roster);display(details)
   }).catch(e=>{if(!ignore)fail(e.message)})
   return ()=>{ignore=true}
 },[key,id,activity,period,medium,level,end,revision])
 useEffect(()=>{
   if(key)for(const [k,v] of Object.entries({id,tab,activity,period,medium,level,end}))sessionStorage.setItem('dd-'+k,String(v))
 },[id,tab,activity,period,medium,level,end,key])
 function clear(){
  display(undefined);fail('');notify('')
 }
 function open(k:string){
  if(k===id)return
  clear();choose(k);pick('counting');show(0);media('digital');step(1);asof('');select('day')
 }
 function switchItem(value:string){
   if(value===activity)return
   clear();pick(value);step(1);asof('');show(0)
   if(medium==='physical')media('digital')
 }
 const item=kids?.items.find(i=>i.activity===activity)
 const domain=item?.domain??'nature'
 const areas=Array.from(new Map(kids?.items.map(i=>[i.domain,i.label])))
 const options=kids?.items.filter(i=>i.domain===domain)??[]
 const a=detail?.analysis
 async function post(path:string,data:object){
  if(lock.current)return false
  lock.current=true
  save(path==='drafts'?'교육 근거를 읽고 있습니다. 로컬 모델 준비에 시간이 걸릴 수 있어요.':'저장 중…')
  notify('');fail('')
  try{
    await call(base+'/'+path,data)
    if(path==='observations')asof('')
    display(undefined);reload(v=>v+1)
    notify(path==='observations'?'관찰을 저장하고 최신 날짜로 조회했습니다.':path==='drafts'?'AI 원본이 저장됐습니다. 교사가 검토해 주세요.':'저장했습니다.')
    return true
  }catch(e){fail(e instanceof Error?e.message:'저장 실패');return false}
  finally{lock.current=false;save('')}
 }
 if(!kids)return <div className="entry"><form className="card" onSubmit={e=>{
  e.preventDefault();fail('');setKey(String(new FormData(e.currentTarget).get('key')).trim());reload(v=>v+1)
 }}><Mark/><Pebbles/><h1>교사 관찰실</h1><p>작은 기록을 모아 다음 놀이를 준비해요.</p>
 <label>로컬 교사 키<input name="key" type="password" required autoComplete="off"/></label>
 {error&&<p role="alert">{error}</p>}<button className="primary">관찰실 열기</button>
 <small>독립 시연 환경 · 합성 데이터 전용</small></form></div>
 return <><header><div className="row"><Mark/><span className="strap">교육적 판단을 잇는 작은 기록</span></div><div className="row"><span className="tag">합성 데이터 전용</span><span>교사</span><button disabled={!!busy} onClick={logout}>나가기</button></div></header>
 <fieldset disabled={!!busy}><div className="shell"><aside>
 <button className={!id?'active':''} onClick={()=>open('')}>전체 현황</button><small>담당 아동</small>
 {kids.children.map(c=><button key={c.id} className={id===c.id?'active':''} onClick={()=>open(c.id)}><span className="dot"/>{'아동 '+c.id}</button>)}
 </aside>
 <main>
 {error&&<div role="alert">{error} <button onClick={()=>{fail('');reload(v=>v+1)}}>다시 조회</button></div>}
 {!id&&<><div className="welcome"><div><small>누리과정 다섯 영역</small><h1>우리 반 관찰 기록</h1><p>아동을 선택하고 영역별 놀이 과정을 살펴보세요.</p></div><Pebbles/></div>
 <div className="row between heading"><h2>담당 아동 {kids.children.length}명</h2><small>수 세기 · 디지털 1단계 · 아동별 최신 관찰일</small></div>
 <div className="tiles">{kids.children.map(c=><button className="tile" key={c.id} onClick={()=>open(c.id)}><div className="row"><b className={'avatar tone'+c.id}>{c.id}</b><strong>아동 {c.id}</strong></div>
 <p>{c.base+c.follow?c.end:'기록 없음'}</p>
 <div className="row between"><small>독립 성공률</small><b>{format(c.solo)}</b></div><div className="bar"><span style={{width:(c.solo.value??0)+'%'}}/></div>
 <small>초기 {c.base}건 · 후속 {c.follow}건</small></button>)}</div>
 <section className="card"><h2>미연결 자료 · PIKIPICK v1.1</h2>
 <p>{Object.entries(kids.unlinked).map(([k,v])=>k+' '+v+'건').join(' / ')||'수집된 자료 없음'}</p>
 <p className="muted">아동·기관·단계가 제공되지 않은 합성 관찰입니다. 연결이 확인될 때까지 우리 반 분석에서 제외합니다.</p></section>
 <small>이 화면의 자료는 교육 효과를 입증하지 않습니다. 원본 나이 표기는 만 나이로 환산하지 않습니다.</small></>}
 {id&&<><div className="row between"><div><small>{item?item.label+' · '+item.title:'자연탐구 · 수 세기'}</small><h1>아동 {id}의 관찰 기록</h1></div><div className="row">{Object.entries(periods).map(([k,v])=><button key={k} className={period===k?'active':''} onClick={()=>{if(period!==k){clear();select(k)}}}>{v}</button>)}</div></div>
 <nav className="areas" aria-label="교육 영역">{areas.map(([code,label])=>{
 const ids=kids.items.filter(i=>i.domain===code).map(i=>i.activity)
 if(code==='nature')ids.unshift('counting')
 return <button type="button" key={code} aria-label={label} aria-pressed={domain===code} onClick={()=>switchItem(code==='nature'?'counting':ids[0]!)}>
 <strong>{label}</strong><small>{detail?ids.reduce((n,k)=>n+(kids.children.find(c=>c.id===id)?.totals?.[k]??0),0)+'건':'…'}</small></button>})}</nav>
 <div className="controls row">
 <label>관찰 활동<select value={activity} onChange={e=>switchItem(e.target.value)}>
 {domain==='nature'&&<option value="counting">수 세기 · 기존 기록</option>}
 {options.map(i=><option key={i.activity} value={i.activity}>만 {i.band}세 양식 · {i.title}</option>)}</select></label>
 <label>매체<select value={medium} onChange={e=>{clear();media(e.target.value)}}>{Object.entries(labels).filter(([k])=>!item||k!=="physical").map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label>
 <label>{item?"수행 조건":"수 세기 단계"}<select value={level} onChange={e=>{clear();step(Number(e.target.value))}}>{[1,2,3,4].map(i=><option key={i}>{i}</option>)}</select></label>
 <label>기준일<input type="date" value={end} onChange={e=>{if(end!==e.target.value){clear();asof(e.target.value)}}}/></label>
 <button onClick={()=>{if(end){clear();asof('')}}}>최신일</button></div>
 {item&&<div className="guide"><strong>{item.behavior}</strong> <span className="tag">{item.mode}</span>
 <small>{item.forms[medium]} · 설계 후보 · 양식 연령은 아동 나이와 별개입니다.</small>
 <details><summary>관찰 기준과 지원 방법</summary><p>{item.purpose} · {item.qualitative}</p><p>{item.limit} · {item.again}</p><p>{item.support}</p><small>같은 활동·버전·매체·조건만 비교합니다. 영역별 건수는 전체 기간입니다.</small></details></div>}
 <div className="tabs">{tabs.map((t,i)=><button key={i} className={tab===i?'active':''} onClick={()=>{show(i);notify('');fail('')}}>{t}</button>)}</div>
 {a&&detail&&<><p className="muted">{a.start} ~ {a.end} · KST · 초기 {a.baseline_size}건 / 후속 {a.follow_size}건 · {labels[medium]} {level}단계 · {a.condition.version}</p>
 {a.limitation&&<div className="note">{a.limitation} · 변화 판단을 보류합니다.</div>}
 {tab===0&&<><Numbers a={a}/><Trace a={a}/></>}
 {tab===1&&<Observations a={a} post={post}/>}
 {tab===2&&<Interpretation key={a.snapshot} a={a} post={post} history={detail.history} model={kids.model}/>}
 {tab===3&&<Plans a={a} post={post} history={detail.history} model={kids.model}/>}
 {tab===4&&<Sources a={a}/>}</>}
 {!a&&!error&&<p>기록을 불러오는 중입니다.</p>}</>}
 <footer>DearDot · 교사의 관찰과 판단을 지원하는 시연용 서비스</footer>
 </main></div></fieldset>
 {(busy||notice)&&<div className="status" role="status">{busy||notice}{!busy&&<button onClick={()=>notify('')}>닫기</button>}</div>}</>
}
createRoot(document.getElementById('root')!).render(<App/>)
