const {test,expect}=require('@playwright/test')
const fs=require('node:fs')
const path=require('node:path')
const key=fs.readFileSync(path.resolve(__dirname,'../../.env'),'utf8').match(/^DEARDOT_TEACHER_KEY=(.+)$/m)[1].trim()
const scenarios=[
 ['신체운동·건강','DD-B04-01','digital','공을 두 손으로 받쳐 옮김','공을 옮길 자리를 고르고 이동함'],
 ['의사소통','DD-B03-03','paper','그림에서 본 사물을 가리킴','그림 속 사물의 이름을 말함'],
 ['사회관계','DD-B04-06','digital','친구에게 순서를 물어봄','친구 차례에 블록을 건넴'],
 ['예술경험','DD-B03-08','paper','크레파스로 선을 그음','스스로 색을 고르고 선을 이어 그림'],
 ['자연탐구','DD-B04-09','digital','물건을 짝지어 고름','물건의 줄을 보고 많은 쪽을 고름']
]
for(const [area,item,medium,initial,next] of scenarios)test('form '+item,async({page},info)=>{
 page.setDefaultTimeout(12000)
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),new URL(r.url()).pathname])})
 const button=name=>page.getByRole('button',{name,exact:true})
 const write=(name,x)=>fs.writeFileSync(info.outputPath(name+'.json'),JSON.stringify(x,null,2))
 const endpoint='/api/children/C'
 const load=async()=>{const r=await page.request.get(endpoint+'?activity='+item+'&medium='+medium,{headers:{authorization:'Bearer '+key}})
  expect(r.status()).toBe(200);return r.json()}
 const submit=async(label,kind)=>{
  const response=page.waitForResponse(r=>r.url().endsWith(endpoint+'/'+kind)&&r.request().method()==='POST',{timeout:165000})
  await button(label).click()
  const r=await response, data=await r.json()
  write(kind+'-'+Date.now(),data)
  expect(r.status(),JSON.stringify(data.detail)).toBe(200)
  await button('닫기').click()
  return data
 }
 const screen=async name=>{
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
  await page.screenshot({path:info.outputPath(name+'.png'),fullPage:true})
 }
 await page.goto('/')
 await page.locator('input[name=key]').fill(key)
 await button('관찰실 열기').click()
 await button('아동 C').click()
 await button(area).click()
 await page.getByLabel('관찰 활동').selectOption(item)
 await page.getByRole('combobox',{name:'매체',exact:true}).selectOption(medium)
 const graded=area==='자연탐구'
 const enter=async phase=>{
   await button('관찰 기록').click()
   const form=page.locator('main form')
   const before=phase==='baseline'
   for(const [field,val] of Object.entries({phase,participation:'yes',completed:'yes',seen:'yes',requested:before?'yes':'no',offered:before?'yes':'no',used:before?'yes':'no',
    ...(graded?{first:before?'no':'yes',result:'yes'}:{})})){
     await form.locator('[name='+field+']').selectOption(val)
   }
   if(!graded)await expect(form.locator('[name=result]')).toHaveCount(0)
   await form.locator('[name=day]').fill(before?'2026-12-21':'2026-12-22')
   await form.locator('[name=attempts]').fill(before?'2':'1')
   await form.locator('[name=direct]').check()
   await form.locator('[name=note]').fill('합성 관찰 · '+(before?initial:next))
   await submit('관찰 저장','observations')
 }
 if(!(await load()).analysis.baseline_size)await enter('baseline')
 if(!(await load()).analysis.follow_size)await enter('follow')
 await button('수행과 성장').click()
 const {analysis:a,history}=await load()
 write('analysis',a)
 expect(a.limitation).toBeNull()
 expect([a.baseline_size,a.follow_size,a.delta.alone,a.cards[0].code]).toEqual([1,1,100,a.condition.code])
 expect('final' in a.metrics).toBe(graded)
 await expect(page.locator('.compare')).toHaveCount(4)
 await expect(page.locator('.compare').last()).toContainText(graded?'첫 시도 성공률':'도움 사용률')
 if(!graded)await expect(page.locator('main')).not.toContainText('성공률')
 await screen('desktop')
 await page.setViewportSize({width:720,height:900})
 await screen('tablet')
 await button('교육 근거').click()
 await expect(page.locator('.source')).toContainText(a.cards[0].id)
 await button('AI 분석').click()
 const prior=history.find(x=>x.kind==='draft'&&x.payload.snapshot===a.snapshot&&x.payload.prompt===a.prompt)
 const draft=prior??await submit('AI 초안 생성','drafts')
 expect(draft.payload.snapshot).toBe(a.snapshot)
 const out=draft.payload.output
 expect(out.evidence.id).toBe(a.cards[0].id)
 expect(out.observed_facts.alone.value).toBe(100)
 expect(out.educational_interpretation).not.toContain('의미를 조심스럽게 제안')
 expect(out.educational_interpretation.length).toBeGreaterThanOrEqual(20)
 expect(out.next_activity.length).toBeGreaterThan(7)
 await expect(page.locator('.original')).toContainText(out.next_activity)
 await screen('model')
 let review=history.find(r=>r.kind==='review'&&r.parent===draft.id)
 if(!review){
    await page.getByLabel('교사 검토본').fill('합성 검토 · '+next+' · 다음 놀이에서 다시 확인')
    review=await submit('수정 저장','reviews')
 }
 if(review.payload.status!=='approved')review=await submit('교사 승인','reviews')
 await button('교육 계획').click()
 await expect(page.locator('.note')).toContainText('연결할 교사 승인본')
 let plan=history.find(x=>x.kind==='plan'&&x.parent===review.id)
 if(!plan){
   await page.getByLabel('활동 예정일').fill('2026-12-24')
   await page.getByLabel('교육 목표').fill(a.item.behavior)
   await page.getByLabel('지원 방법').fill(a.item.support)
   plan=await submit('다음 계획 저장','plans')
 }
 await page.reload()
 await expect(page.locator('[data-plan-id="'+plan.id+'"] h3')).toHaveText(a.item.behavior)
 await expect(page.getByLabel('관찰 활동')).toHaveValue(item)
 await screen('restored')
 const final=await load()
 write('restored',final)
 expect(final.analysis.snapshot).toBe(a.snapshot)
 expect(final.history.filter(x=>x.kind==='plan'&&x.parent===review.id)).toHaveLength(1)
 expect(final.history.find(x=>x.id===draft.id).payload.output).toEqual(out)
 expect(errors).toEqual([])
})

test('B: missing, conflicting and non-comparable observations',async({page},info)=>{
 const button=name=>page.getByRole('button',{name,exact:true})
 await page.goto('/')
 await page.locator('input[name=key]').fill(key)
 await button('관찰실 열기').click()
 await button('아동 B').click()
 for (const [area,id,reason] of [
   ['사회관계','DD-B05-05','후속 관찰 없음'],['예술경험','DD-B05-08','상충 관찰'],
   ['사회관계','DD-B04-06','직접 관찰 부족'],['자연탐구','DD-B04-09','판정 자료 부족'],
   ['자연탐구','DD-B05-10','조건 불일치']]){
   await button(area).click()
   await page.getByLabel('관찰 활동').selectOption(id)
   await expect(page.getByText(reason,{exact:false}).first()).toBeVisible()
   await button('AI 분석').click()
   await expect(button('AI 초안 생성')).toBeDisabled()
   await expect(page.locator('.source')).toHaveCount(0)
   await page.screenshot({path:info.outputPath(id+'.png'),fullPage:true})
 }
})
