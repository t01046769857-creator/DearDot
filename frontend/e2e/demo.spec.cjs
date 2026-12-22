const {test,expect}=require('@playwright/test')
const fs=require('node:fs')
const path=require('node:path')
const key=fs.readFileSync(path.resolve(__dirname,'../../.env'),'utf8').match(/^DEARDOT_TEACHER_KEY=(.+)$/m)[1].trim()
test('synthetic teacher, baseline, follow-up, evidence, Ollama, review and plan',async({page},info)=>{
 const button=name=>page.getByRole('button',{name,exact:true})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('response',r=>{if(r.status()>=400)errors.push([r.status(),new URL(r.url()).pathname])})
 const save=async(name)=>{await page.screenshot({path:info.outputPath(name+'.png'),fullPage:true})}
 const write=(name,obj)=>fs.writeFileSync(info.outputPath(name+'.json'),JSON.stringify(obj,null,2))
 const submit=async(text,suffix)=>{
   const saved=page.waitForResponse(r=>r.url().endsWith('/'+suffix)&&r.request().method()==='POST',{timeout:160000})
   await button(text).click()
   const r=await saved
   const json=await r.json()
   write(suffix+'-'+Date.now(),json)
   expect(r.status(),JSON.stringify(json.detail)).toBe(200)
   await expect(button('닫기')).toBeVisible()
   await button('닫기').click()
   return json
 }
 await page.goto('/')
 await page.locator('input[name=key]').fill(key)
 await button('관찰실 열기').click()
 await expect(page.locator('.tile')).toHaveCount(6)
 await save('classroom')
 await button('아동 A').click()
 for(const [period,n] of [['일간','60%'],['주간','50%'],['월간','42.5%']]){
    await button(period).click()
    await expect(page.locator('.stat').nth(2).locator('.value')).toHaveText(n)
    await expect(page.locator('.compare').first().locator('.chartrow').last().locator('b')).toHaveText(n)
    await button('AI 분석').click()
    await expect(page.locator('.note').first()).toContainText(n)
    await button('수행과 성장').click()
 }
 await page.setViewportSize({width:720,height:900})
 await save('tablet')
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true)
 await page.setViewportSize({width:1440,height:900})
 const fresh=process.env.DEARDOT_CASE==='physical'
 const child=fresh?'E':'D'
 await button('아동 '+child).click()
 if(fresh)await page.getByLabel('매체').selectOption('physical')
 await expect(page.locator('.stat')).toHaveCount(4)
 const api=async()=>{const r=await page.request.get('/api/children/'+child+(fresh?'?medium=physical':''),{headers:{authorization:'Bearer '+key}});return r.json()}
 const enter=async(phase,day)=>{
    const baseline=phase==='baseline'
    await button('관찰 기록').click()
    const form=page.locator('main form')
    for (const [field,val] of Object.entries({phase,participation:'yes',first:baseline?'no':'yes',result:'yes',requested:baseline?'yes':'no',offered:baseline?'yes':'no',used:baseline?'yes':'no'})){
       await form.locator('select[name='+field+']').selectOption(val)
    }
    await form.locator('[name=day]').fill(day)
    await form.locator('[name=attempts]').fill(baseline?'2':'1')
    await form.locator('[name=note]').fill(baseline?'합성 예시 · 질문을 듣고 다시 셈':'합성 예시 · 블록을 짚으며 혼자 셈')
    await submit('관찰 저장','observations')
    await expect(form).toBeVisible()
 }
 const initial=await api()
 if(!initial.analysis.baseline_size){
    await expect(page.locator('.stat').nth(2)).toContainText('미관측')
    await enter('baseline','2026-12-21')
 }
 if(!(await api()).analysis.follow_size)await enter('follow','2026-12-22')
 await button('수행과 성장').click()
 await expect(page.locator('.compare').first()).toContainText('+100%p')
 const {analysis:a,history}=await api()
 expect([a.baseline_size,a.follow_size,a.metrics.independent.value,a.metrics.help.value,a.cards.length]).toEqual([1,1,100,0,2])
 write('analysis',a);await save('growth')
 await button('AI 분석').click()
 const old=history.find(x=>x.kind==='draft'&&x.payload.snapshot===a.snapshot&&x.payload.prompt===a.prompt)
 const draft=old??await submit('AI 초안 생성','drafts')
 expect(draft.payload.snapshot).toBe(a.snapshot)
 const out=draft.payload.output
 expect(out.observed_facts.independent.value).toBe(100)
 expect(out.performance_change.independent).toBe(100)
 expect(a.cards.map(c=>c.id)).toContain(out.evidence.id)
 await expect(page.locator('.original')).toContainText(out.educational_interpretation)
 await save('interpretation')
 const list=(await api()).history
 let review=list.find(r=>r.parent===draft.id&&r.kind==='review')
 if(!review){
    await page.getByLabel('교사 검토본').fill('합성 검토 · 물건을 옮기는 상황에서도 세는 과정을 다시 살펴본다.')
    review=await submit('수정 저장','reviews')
 }
 if(review.payload.status!=='approved')review=await submit('교사 승인','reviews')
 await button('교육 계획').click()
 await expect(page.locator('.note')).toContainText('연결할 교사 승인본')
 if(!list.some(x=>x.kind==='plan'&&x.parent===review.id)){
    await page.getByLabel('활동 예정일').fill('2026-12-23')
    await page.getByLabel('교육 목표').fill('블록과 수 이름 대응을 관찰한다')
    await page.getByLabel('지원 방법').fill('물건을 옮기며 함께 세기')
    await submit('다음 계획 저장','plans')
 }
 await page.reload()
 const finalHistory=(await api()).history
 const matching=finalHistory.filter(r=>r.kind==='plan'&&r.parent===review.id)
 expect(matching).toHaveLength(1)
 await expect(page.locator('[data-plan-id="'+matching[0].id+'"] h3')).toHaveText('블록과 수 이름 대응을 관찰한다')
 await expect(page.locator('[data-plan-id]')).toHaveCount(finalHistory.filter(r=>r.kind==='plan').length)
 await save('saved-plan')
 const restored=await api()
 expect(restored.history.find(x=>x.kind==='draft'&&x.id===draft.id).payload.output).toEqual(out)
 expect(restored.history.filter(x=>x.kind==='plan'&&x.parent===review.id)).toHaveLength(1)
 write('restored',restored)
 expect(errors).toEqual([])
})