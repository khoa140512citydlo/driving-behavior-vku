import {load,unique,type Detail,type Index} from './data'

export const models=['RF','LR','ET','ET-hold'] as const
export type Model=typeof models[number]
export type Match={start:number;end:number;iou:number;delay:number}
export type EventRow={driver:string;session:string;label:number;start:number;end:number;matches:Record<Model,Match|null>}
export type ClassScore={label:number;support:number;tp:number;fp:number;fn:number;f1:number|null}
export type Score={
  model:Model;driver:string;f1:number;detected:number;missed:number;false_alarms:number
  false_per_hour:number;delay:number|null;by_class:ClassScore[]
}
export type Band={driver:string;h:number;q:number;cal_driver:string;cal_n:number;n:number;hits:number;coverage:number}
export type Coverage={driver:string;h:number;label:number;n:number;hits:number;coverage:number|null}
type Streams=Record<'ET'|'ET-hold',[number,number,number][]>
export type Lab={base_run:string;run_id:string;scores:Score[];events:EventRow[];bands:Band[];by_label:Coverage[];streams:Record<string,Streams>
  sensitivity?:Record<Model,Record<string,number>>}
export const horizons=[5,10,20]
export const bandKey=(h:number)=>'LSTM-6:42:'+h

const integral=(n:number)=>Number.isSafeInteger(n)&&n>=0
const rate=(n:number)=>Number.isFinite(n)&&n>=0&&n<=1
const interval=(row:{start:number;end:number})=>integral(row.start)&&integral(row.end)&&row.start<row.end

// Reject partial exports and prevent a secondary experiment from being mixed with another run.
export function compatible(index:Index,lab:Lab|null):lab is Lab {
  if(!lab||index.smoke||index.run_id!=='qmv1'||lab.base_run!==index.run_id||lab.run_id!=='qm21')return false
  const drivers=unique(index.sessions.map(s=>s.driver))
  if(drivers.length!==5||lab.scores.length!==models.length*(drivers.length+1)||
    lab.bands.length!==drivers.length*horizons.length||
    lab.events.length!==index.sessions.reduce((n,s)=>n+s.events,0))return false
  for(const driver of drivers){
    for(const h of horizons){
      const band=lab.bands.find(r=>r.driver===driver&&r.h===h)
      const base=index.forecast.find(r=>r.driver===driver&&r.scenario==='All'&&r.label===-2&&
        r.seed===42&&r.model==='LSTM-6'&&r.h===h)
      if(!band||!base||!Number.isFinite(band.q)||band.q<0||!drivers.includes(band.cal_driver)||
        band.cal_driver===driver||!integral(band.cal_n)||!band.cal_n||!integral(band.hits)||
        band.n!==base.n||!band.n||!rate(band.coverage)||Math.abs(band.coverage-band.hits/band.n)>1e-6)return false
    }
  }
  const uniqueEvents=new Set<string>()
  for(const s of index.sessions){
    const streams=lab.streams[s.session]
    if(s.annotated&&!streams)return false
    if(!streams)continue
    for(const name of ['ET','ET-hold'] as const){
      let previousEnd=0
      for(const [start,end,label] of streams[name]){
        if(!interval({start,end})||start<previousEnd||end>Math.ceil(s.duration*10)+2||![0,1,2,3].includes(label))return false
        previousEnd=end
      }
    }
  }
  for(const row of lab.events){
    const meta=index.sessions.find(s=>s.session===row.session)
    if(!meta?.annotated||meta.driver!==row.driver||![1,2,3].includes(row.label)||!interval(row)||
      row.end>Math.ceil(meta.duration*10)+1)return false
    uniqueEvents.add([row.session,row.start,row.end,row.label].join('/'))
    for(const model of models){
      const m=row.matches[model]
      if(m!==null&&(!m||!interval(m)||!rate(m.iou)||!Number.isFinite(m.delay)))return false
    }
  }
  if(uniqueEvents.size!==lab.events.length)return false
  for(const driver of ['All',...drivers]){
    for(const h of horizons){
      const rows=lab.by_label.filter(r=>r.driver===driver&&r.h===h)
      const bands=lab.bands.filter(b=>(driver==='All'||b.driver===driver)&&b.h===h)
      if(rows.length!==5||new Set(rows.map(r=>r.label)).size!==5||
        rows.some(r=>![-1,0,1,2,3].includes(r.label)||!integral(r.n)||!integral(r.hits)||
          (r.n>0&&(r.coverage===null||!rate(r.coverage)||Math.abs(r.coverage-r.hits/r.n)>1e-6))))return false
      for(const key of ['n','hits'] as const){
        if(rows.reduce((n,r)=>n+r[key],0)!==bands.reduce((n,b)=>n+b[key],0))return false
      }
    }
    const events=lab.events.filter(r=>driver==='All'||r.driver===driver)
    for(const model of models){
      const score=lab.scores.find(s=>s.driver===driver&&s.model===model)
      if(!score||!rate(score.f1)||score.detected!==events.filter(e=>e.matches[model]).length||
        score.missed!==events.length-score.detected||!integral(score.false_alarms)||
        !Number.isFinite(score.false_per_hour)||(score.delay!==null&&!Number.isFinite(score.delay)))return false
      const base=index.recognition.find(r=>r.driver===driver&&r.model===model)
      if((model==='LR'||model==='RF')&&(!base||base.event_f1==null||Math.abs(base.event_f1-score.f1)>1e-6||
        base.detected!==score.detected||base.false_alarms!==score.false_alarms))return false
      for(const l of [1,2,3]){
        const c=score.by_class.find(row=>row.label===l)
        if(!c||!integral(c.tp)||!integral(c.fp)||!integral(c.fn)||c.tp+c.fn!==c.support||
          c.support!==events.filter(e=>e.label===l).length||(c.f1!==null&&!rate(c.f1)))return false
      }
    }
  }
  return true
}
export async function loadExperiment(index:Index,signal:AbortSignal){
  if(index.smoke||index.run_id!=='qmv1')return
  try{
    const lab=await load<Lab|null>('lab',signal)
    if(compatible(index,lab))return lab
  }catch{
    // The original seven screens must remain usable with older or partial offline bundles.
  }
}

export function withExperiment(d:Detail,lab?:Lab):Detail{
  const streams=lab?.streams[d.session]
  if(!streams)return d
  const pred={...d.pred}
  const positions=new Map(d.idx.map((tick,i)=>[tick,i]))
  for(const model of ['ET','ET-hold'] as const){
    const decisions=Array<number>(d.idx.length).fill(-1)
    for(const [start,end,label] of streams[model]){
      for(let t=start;t<end;t+=2){
        const i=positions.get(t)
        if(i===undefined)return d
        decisions[i]=label
      }
    }
    pred[model]=decisions
  }
  return {...d,pred}
}

// Use the target row, not an array offset. Missing ticks must remain breaks on the chart.
export function targetPairs(d:Detail,key:string,h:number){
  const forecast=d.forecast[key],actual=d.signals[0]
  if(!forecast||Number(key.split(':')[2])!==h||!horizons.includes(h))return []
  const ix=new Map(d.idx.map((t,i)=>[t,i]))
  return forecast.flatMap((pred,i)=>{
    const j=ix.get(d.idx[i]+h)
    return pred==null||j==null||j-i!==h||d.seg?.[i]!==d.seg?.[j]||actual[j]==null?[]:[{i,j,pred,err:pred-actual[j]!}]
  })
}
