import {load,type Extension,type Index,type Detail} from './data'
import type {Lab} from './experiment'

// Never merge a partially compatible supplement. Every matrix must agree with the
// sample counts of the base model, and event counts with the matching lab run.
export async function extension(base:Index,lab:Lab|undefined,signal:AbortSignal){
  if(!lab||base.smoke||base.run_id!=='qmv1')return
  try{
    const x=await load<Extension>('v22',signal)
    if(x?.version!=='2.2'||x.base_run!==base.run_id||x.run_id!==lab.run_id)return
    if(base.sessions.some(s=>!x.segments[s.session]?.length)||x.shared.length!==5||
       x.intervals.length!==3||x.rmse.macro.length!==3||x.rmse.pooled.length!==3||
       x.coverage.length!==2||!(x.scoredMinutes>0)||!x.perClass.length||!x.examples.length)return
    const refs=base.recognition.filter(r=>r.model==='RF')
    if(x.recognition.length!==refs.length*2)return
    for(const ref of refs)for(const model of ['ET','ET-hold']){
      const row=x.recognition.find(r=>r.driver===ref.driver&&r.model===model)
      const ev=lab.scores.find(r=>r.driver===ref.driver&&r.model===model)
      if(!row||!ev||row.detected!==ev.detected||row.false_alarms!==ev.false_alarms||
        row.cm.length!==4||row.cm.some((line,i)=>line.length!==4||
        line.reduce((a,b)=>a+b,0)!==ref.cm[i].reduce((a,b)=>a+b,0)))return
    }
    return x
  }catch{return}
}
export function attachSegments(d:Detail,x?:Extension){
  const ranges=x?.segments[d.session]
  let k=0,seg=0
  const ids=d.idx.map((t,i)=>{
    if(!ranges){
      if(i&&t!==d.idx[i-1]+1)seg++
      return seg
    }
    while(k<ranges.length&&ranges[k][1]<=t)k++
    if(k>=ranges.length||ranges[k][0]>t)throw Error('Mốc quan sát không thuộc đoạn đã kiểm chứng.')
    return ranges[k][2]
  })
  return {...d,seg:ids}
}
