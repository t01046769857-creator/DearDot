import {useState} from 'react'
import type {Analysis,Post,History,Draft,Review,Plan} from './types'
import {format,fraction,change,labels,statuses,dateKST} from './types'

export function Numbers({a}:{a:Analysis}){
 const scored='first' in a.metrics
 const top=scored?['first','final','independent','help']:['behavior_seen','completed','alone','help']
 const graph=scored?['independent','help','final','first']:top
 return <><div className="grid">{top.map(k=>{
  const m=a.metrics[k]!
  return <section key={k} className="card stat"><small>{m.label}</small><div className="value">{format(m)}</div><span>{fraction(m)||'관측 부족'}</span></section>
 })}</div>
 <div className="two"><section className="card"><h2>초기 대비 변화</h2>
 <div className="legend"><i/>초기 {a.baseline_day??'없음'} <i/>선택 기간</div>
 {graph.map(k=><div key={k} className="compare">
 <div className="row between"><strong>{a.metrics[k]?.label}</strong><span>{change(a.delta[k])}</span></div>
 {[a.baseline[k]!,a.metrics[k]!].map((m,i)=><div className="chartrow" key={i}><small>{i?'현재':'초기'} {fraction(m)}</small><div className="bar"><span style={{width:(m.value??0)+'%'}}/></div><b>{format(m)}</b></div>)}</div>)}
 </section><section className="card"><h2>수행 과정과 지원</h2>
 {Object.keys(a.metrics).filter(k=>!top.includes(k)).map(k=><div className="row between line" key={k}><span>{a.metrics[k]?.label}</span><b>{format(a.metrics[k])} <small>{fraction(a.metrics[k]!)}</small></b></div>)}
 {a.item?<><p className="muted">관찰 초점 · {a.item.qualitative}. 마침 여부와 도움 사용을 따로 기록합니다.</p><div className="note">{a.item.limit}</div></>:<><p className="muted">도움을 사용한 모든 수행과 도움 후 성공을 구분합니다. 실제 사용 여부가 확인된 경우에만 독립 수행을 계산합니다.</p>
 <div className="note">완료율은 기간에 포함된 v0.4 당일 배정 자료만 사용합니다. 교사가 작성한 다음 계획은 수행 실적에 포함하지 않습니다.</div></>}
 <small>참여는 한국 시간 기준 고유 참여일입니다. 제외한 다른 조건의 기록 {a.other_conditions}건</small>
 </section></div></>
}
export function Trace({a}:{a:Analysis}){
 return <section className="card"><h2>계산 근거</h2><p className="muted">분석 규칙 {a.policy} · 스냅샷 {a.snapshot.slice(0,12)} · 합성 자료 전용</p>
 {(['metrics','baseline'] as const).map(group=><details key={group} open={group==='metrics'}><summary>{group==='metrics'?'후속 수행':'초기 관찰'} 분자와 분모</summary><div className="scroll"><table><thead><tr>{['지표','값','분자','분모','관측','제외','사유'].map(v=><th key={v}>{v}</th>)}</tr></thead><tbody>{Object.values(a[group]).map(m=><tr key={m.label}><td>{m.label}</td><td>{format(m)}</td><td>{m.numerator??'—'}</td><td>{m.denominator??'—'}</td><td>{m.observed}</td><td>{m.excluded}</td><td>{Object.entries(m.reasons).map(([r,n])=>r+' '+n).join(', ')||'—'}</td></tr>)}</tbody></table></div></details>)}
 <small>일수와 재시도는 합계로 표시합니다. {a.item?'관찰 비율은 해당 행동을 직접 확인할 기회가 있던 기록에 한합니다.':'계획 관측은 계획 원본 단위이며 초기 관찰에는 적용하지 않습니다.'}</small></section>
}

function Answer({name,label}:{name:string,label:string}){
 return <label>{label}<select name={name} defaultValue=""><option value="">미관측</option><option value="yes">예</option><option value="no">아니요</option></select></label>
}
const yes=(v?:boolean|null)=>v==null?'—':v?'예':'아니요'
export function Observations({a,post}:{a:Analysis,post:Post}){
 const item=a.item
 const graded=!item||item.kind==='answer'
 const [ref,setRef]=useState(()=>crypto.randomUUID())
 return <><form className="card" onSubmit={async e=>{
  e.preventDefault()
  const form=e.currentTarget,x=new FormData(form)
  const flag=(k:string)=>!x.get(k)?null:x.get(k)==='yes'
  const ok=await post('observations',{ref,observation:{phase:x.get('phase'),day:x.get('day'),...a.condition,
   ...(item?{completed:flag('completed'),behavior_seen:flag('seen'),direct:x.has('direct'),conflict:x.has('conflict'),missing:x.get('missing')}:{}),
   result:flag('result'),first:flag('first'),attempts:x.get('attempts')?Number(x.get('attempts')):null,
   help_observed:flag('used')!==null,help_requested:flag('requested'),help_offered:flag('offered'),help_used:flag('used'),
   participation:flag('participation'),note:x.get('note')}})
  if(ok){setRef(crypto.randomUUID());form.reset()}
 }}>
 <h2>{item?.title??"수 세기"} 관찰 한 건 기록</h2><p>아동 {a.child} · {labels[a.condition.medium]} · 단계 {a.condition.level} · 실제 이름이나 개인정보를 입력하지 마세요.</p>
 <div className="fields">
 <label>관찰 구분<select name="phase" defaultValue={a.baseline_size?'follow':'baseline'}><option value="baseline">초기 관찰</option><option value="follow">후속 수행</option></select></label>
 <label>관찰일 (KST)<input required name="day" type="date" defaultValue={dateKST()}/></label>
 <Answer name="participation" label="유효 참여"/>{item&&<><Answer name="completed" label="활동 마침"/><Answer name="seen" label="목표 행동을 관찰했나요?"/></>}{graded&&<><Answer name="first" label="첫 시도 성공"/><Answer name="result" label="최종 성공"/></>}
 <label>관찰한 시도 횟수<input name="attempts" type="number" min="0" placeholder="미관측"/></label>
 <Answer name="requested" label="도움 요청"/><Answer name="offered" label="도움 제공"/><Answer name="used" label="도움 사용"/></div>
 {item&&<div className="forminfo">
 <label><input name="direct" type="checkbox"/> 교사가 직접 관찰함</label>
 <label><input name="conflict" type="checkbox"/> 서로 상충하는 기록이 있음</label>
 <label>결측·상충 사유<input name="missing" maxLength={200} placeholder="미관측 항목이 있거나 자료가 상충하면 입력하세요"/></label>
 <small>{item.behavior} · {item.qualitative}. 직접 보지 못했다면 목표 행동을 미관측으로 두세요.</small>
 </div>}
 <label>교사 관찰 메모<textarea name="note" maxLength={500} placeholder="직접 관찰한 행동과 상황만 기록하세요."/></label>
 <p className="muted">{!graded?"이 활동은 정답을 채점하지 않습니다.":"판정할 수 없으면 미관측으로 둡니다."} 초기 관찰을 먼저 모두 기록하고 이후 날짜의 후속 수행을 추가하세요.</p>
 <button className="primary">관찰 저장</button></form>
 <section className="card"><h2>선택 조건의 원본 기록</h2><div className="scroll"><table><thead><tr>{['일자','구분','참여',...(graded?['첫 성공','최종 성공']:[]),...(item?['마침','목표 행동']:[]),'시도','요청','제공','사용','메모·출처'].map(v=><th key={v}>{v}</th>)}</tr></thead><tbody>{[...a.rows].reverse().map(r=><tr key={r.ref}><td>{r.day}</td><td>{r.phase==='baseline'?'초기':'후속'}</td><td>{yes(r.participation)}</td>{graded&&<><td>{yes(r.first)}</td><td>{yes(r.result)}</td></>}{item&&<><td>{yes(r.completed)}</td><td>{yes(r.behavior_seen)}</td></>}<td>{r.attempts??'—'}</td><td>{yes(r.help_requested)}</td><td>{yes(r.help_offered)}</td><td>{yes(r.help_used)}</td><td>{r.note}{item&&<p>{r.direct?"직접 관찰":"간접 기록"} {r.conflict?"· 상충":""} {r.missing}</p>}<details><summary>{r.source}</summary>{r.ref} v{r.revision}</details></td></tr>)}</tbody></table></div></section></>
}
export function Sources({a}:{a:Analysis}){
 return <section className="card"><h2>교육 근거 · {a.item?.label??"자연탐구"}</h2><p className="muted">관찰 조건과 목적에 맞는 자료만 표시합니다. 개별 아동의 발달 판정에 사용하지 않습니다.</p>
 {!a.cards.length&&<p className="note">비교 가능한 자료가 부족해 근거 연결을 보류합니다.</p>}
 {a.cards.map(c=><article className="source" key={c.id}><span className="tag">{c.id}</span><h3>{c.title}</h3><p>{c.purpose}</p><p><b>적용 조건</b> {c.condition}</p><p><b>지원</b> {c.support}</p><p><b>해석 한계</b> {c.limit}</p>
 <a href={c.url} target="_blank" rel="noreferrer">{c.book} · 인쇄 {c.page}쪽 / PDF {c.pdf_page}쪽</a><br/><small>{c.source} · {c.rights} · 검색어 {c.matches.join(', ')}</small></article>)}</section>
}
type Props={a:Analysis,history:History[],post:Post,model:string}
export function Interpretation({a,history,post,model}:Props){
 const draft=history.find((x):x is Draft=>x.kind==='draft'&&x.payload.snapshot===a.snapshot&&x.payload.prompt===a.prompt)
 const reviews=history.filter((x):x is Review=>x.kind==='review'&&x.parent===draft?.id)
 const last=reviews[0],out=draft?.payload.output
 const [request]=useState(()=>crypto.randomUUID())
 const [reviewId,setReview]=useState(()=>crypto.randomUUID())
 const generate=()=>post('drafts',{id:request,snapshot:a.snapshot,selection:{activity:a.condition.activity,period:a.period,end:a.end,level:a.condition.level,medium:a.condition.medium}})
 return <><section className="card"><div className="row between"><h2>AI 교육 해석</h2><span className="tag">로컬 Ollama · {draft?.payload.model??model}</span></div>
 <p className="muted">수치와 변화량은 서버에서 계산하고, 모델은 검색된 근거로 해석과 지원 방법을 제안합니다. 교사 메모와 개인정보는 전달하지 않습니다.</p>
 {a.item?<div className="note">목표 행동 관찰 · {format(a.metrics.behavior_seen)} ({fraction(a.metrics.behavior_seen!)||'미관측'}) · 도움 사용 {format(a.metrics.help)}<br/>초기 대비 행동 관찰 비율 {change(a.delta.behavior_seen)}</div>:<div className="note">관찰 사실 · 독립 성공 {format(a.metrics.independent)} ({fraction(a.metrics.independent)||'미관측'}) · 도움 사용 {format(a.metrics.help)}<br/>초기 대비 독립 성공률 변화 {change(a.delta.independent)}</div>}
 <p className="muted">초기 {a.baseline_size}건 · 후속 {a.follow_size}건만 반영합니다. 소수의 수행만으로 발달이나 교육 효과를 판단하지 마세요.</p>
 {!draft&&<button className="primary" disabled={!a.cards.length} onClick={generate}>AI 초안 생성</button>}
 {draft&&out&&<><div className="original"><span className="tag">AI 원본 · {draft.payload.prompt}</span><h3>교육적 해석</h3><p>{out.educational_interpretation}</p>
 <h3>추가 관찰</h3><p>{out.further_observation}</p><h3>다음 지원 제안</h3><p>{out.support_recommendation}</p>
 {out.next_activity&&<><h3>다음 활동 후보</h3><p>{out.next_activity}</p><p className="muted">{out.interpretation_limit}</p></>}
 <small>근거 {out.evidence.id} · {out.evidence.source} 인쇄 {out.evidence.page}쪽</small></div>
 <form onSubmit={async e=>{
 e.preventDefault()
 const status=(e.nativeEvent as SubmitEvent).submitter?.getAttribute('value')
 const text=new FormData(e.currentTarget).get('text')
 if(await post('reviews',{id:reviewId,draft:draft.id,previous:last?.id??null,status,text}))setReview(crypto.randomUUID())
 }}><label>교사 검토본<textarea name="text" key={last?.id??draft.id} required maxLength={1500} defaultValue={last?.payload.text??[out.educational_interpretation,out.further_observation,out.support_recommendation,out.next_activity].filter(Boolean).join('\n')}/></label>
 <div className="row"><button value="edited">수정 저장</button><button value="held">보류</button><button value="approved" className="primary">교사 승인</button></div></form>
 {reviews.map(r=><p className="line" key={r.id}>{statuses[r.payload.status]} · {r.payload.text}</p>)}</>}
 </section><Sources a={a}/></>
}
export function Plans({a,history,post}:Props){
 const [id,setId]=useState(()=>crypto.randomUUID())
 const draft=history.find((x):x is Draft=>x.kind==='draft'&&x.payload.snapshot===a.snapshot&&x.payload.prompt===a.prompt)
 const reviewed=history.find((x):x is Review=>x.kind==='review'&&x.parent===draft?.id)
 const approved=reviewed?.payload.status==='approved'?reviewed:undefined
 return <><form className="card" onSubmit={async e=>{
 e.preventDefault()
 const form=e.currentTarget,f=new FormData(form)
 if(await post('plans',{id,activity:a.condition.activity,day:f.get('day'),goal:f.get('goal'),support:f.get('support'),review:approved?.id??null})){setId(crypto.randomUUID());form.reset()}
 }}><h2>다음 활동 계획 · {a.item?.title??"수 세기"}</h2>
 <p className="note">{approved?'연결할 교사 승인본 · '+approved.payload.text:'교사 직접 작성 · 미승인 AI 초안은 연결하지 않습니다.'}</p>
 <label>활동 예정일<input type="date" required name="day" defaultValue={dateKST()}/></label>
 <label>교육 목표<input name="goal" required maxLength={400} placeholder="다음 활동에서 관찰할 행동"/></label>
 <label>지원 방법<textarea name="support" required maxLength={500}/></label>
 <button className="primary">다음 계획 저장</button> <small>외부 배정 및 보호자 공유 없음</small></form>
 <section className="card"><h2>저장된 활동 계획</h2><small>이 활동의 계획을 최신순으로 표시합니다.</small>{history.filter((x):x is Plan=>x.kind==='plan'&&(x.payload.activity??'counting')===a.condition.activity).map(p=><article className="source" key={p.id} data-plan-id={p.id}><small>{p.payload.day} · {p.parent?(p.parent===approved?.id?'현재 승인본 연결':'이전 검토 기록'):'직접 작성'} · {p.id.slice(0,8)}</small><h3>{p.payload.goal}</h3><p>{p.payload.support}</p></article>)}
 <details><summary>전체 활동의 분석·검토 변경 이력</summary>{history.map(x=><div className="line" key={x.id}>{new Date(x.created_at).toLocaleString('ko-KR')} · {x.kind==='review'?statuses[x.payload.status]+' · '+x.payload.text:x.kind==='draft'?(x.payload.prompt!==a.prompt?'이전 검증 버전 · 사용 제외':('AI 원본 · '+x.payload.output.educational_interpretation)):'계획 저장'}</div>)}</details></section></>
}
