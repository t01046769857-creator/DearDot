export type Item={activity:string,title:string,domain:string,label:string,band:number,mode:string,kind:string,
  forms:Record<string,string>,behavior:string,purpose:string,qualitative:string,again:string,limit:string,support:string}
export type Metric={label:string,value:number|null,unit:string,numerator:number|null,denominator:number|null,observed:number,excluded:number,reasons:Record<string,number>}
export type Kid={totals:Record<string,number>,id:string,age:number,end:string,follow:number,base:number,solo:Metric}
export type Roster={items:Item[],class_id:string,children:Kid[],unlinked:Record<string,number>,model:string}
export type Card={id:string,page:number,pdf_page:number,title:string,condition:string,purpose:string,support:string,limit:string,book:string,source:string,url:string,rights:string,matches:string[]}
export type Entry={completed?:boolean|null,behavior_seen?:boolean|null,direct?:boolean,missing?:string,conflict?:boolean,participation?:boolean|null,phase:'baseline'|'follow',day:string,ref:string,revision:number,source:string,result:boolean|null,first:boolean|null,help_used:boolean|null,help_offered:boolean|null,help_requested:boolean|null,attempts:number|null,note:string,medium:string,level:number}
export type Analysis={item?:Item,prompt:string,snapshot:string,policy:string,period:string,child:string,start:string,end:string,condition:{activity:string,code:string,level:number,medium:string,version:string},baseline_day:string|null,baseline:Record<string,Metric>,metrics:Record<string,Metric>,delta:Record<string,number|null>,baseline_size:number,follow_size:number,other_conditions:number,limitation:string|null,rows:Entry[],cards:Card[]}
export type Output={interpretation_limit?:string,next_activity?:string,educational_interpretation:string,further_observation:string,support_recommendation:string,evidence:Card,observed_facts:Record<string,Metric>,performance_change:Record<string,number>}
type Meta={id:string,created_at:string,parent:string|null}
export type Draft=Meta&{kind:'draft',payload:{model:string,prompt:string,snapshot:string,output:Output}}
export type Review=Meta&{kind:'review',payload:{status:'held'|'approved'|'edited',text:string}}
export type Plan=Meta&{kind:'plan',payload:{activity?:string,day:string,goal:string,support:string}}
export type History=Draft|Review|Plan
export type Detail={analysis:Analysis,history:History[]}
export type Post=(path:string,data:object)=>Promise<boolean>
export const labels:Record<string,string>={digital:'디지털',paper:'지면',physical:'실물'}
export const format=(m?:Metric)=>m?.value==null?'미관측':m.value+m.unit
export const change=(n?:number|null)=>n==null?'비교 유보':(n>0?'+':'')+n+'%p'
export const fraction=(m?:Metric)=>m?.denominator!=null&&m.denominator>0?m.numerator+' / '+m.denominator:''
export const statuses={approved:'승인',held:'보류',edited:'수정'}
export const dateKST=()=>new Date(Date.now()+32400000).toISOString().slice(0,10)
