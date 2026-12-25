import {load,type Index,type Detail,type ForecastRow} from './data'

// GRU was fitted after the original evaluation. Load it only on the complete,
// compatible dataset, leaving every base series and aggregate untouched.
const model='GRU-6'
const prefix='v23/gru/'
const keys=[42,43,44].flatMap(seed=>[5,10,20].map(h=>model+':'+seed+':'+h))
type Manifest={
  version:string; base_run:string; run_id:string; model:string; exploratory:boolean; export_id:string
}
type ScoreFile=Manifest & {sessions:string[];forecast:ForecastRow[]}
type TripFile=Manifest & Pick<Detail,'session'|'idx'|'forecast'> & {driver:string}
type GruIndex=Index & {gruExport?:string}

function compatible(index:Index,extra:Manifest){
  return !index.smoke&&index.run_id==='qmv1'&&index.ext?.base_run===index.run_id&&
    index.ext.run_id==='qm21'&&extra?.base_run===index.run_id&&extra.version==='2.3'&&
    extra.run_id==='gru23'&&extra.model===model&&extra.exploratory===true&&
    typeof extra.export_id==='string'&&/^[a-f0-9]{64}$/.test(extra.export_id)
}

function signature(r:ForecastRow){
  return JSON.stringify([r.driver,r.seed,r.h,r.scenario,r.label,r.n])
}

export async function addGruScores(index:Index,signal:AbortSignal):Promise<Index>{
  if(!index.ext||index.smoke||index.run_id!=='qmv1'||signal.aborted||index.forecast.some(r=>r.model===model))return index
  try{
    const extra=await load<ScoreFile>(prefix+'index',signal)
    if(signal.aborted||!compatible(index,extra)||!Array.isArray(extra.sessions)||
       !Array.isArray(extra.forecast)||extra.sessions.length!==index.sessions.length)return index
    const sessions=new Set(extra.sessions)
    if(sessions.size!==index.sessions.length||index.sessions.some(s=>!sessions.has(s.session)))return index
    const expected=new Set(index.forecast.filter(f=>f.model==='LSTM-6').map(signature))
    if(!expected.size||expected.size!==extra.forecast.length)return index
    for(const row of extra.forecast){
      if(row.model!==model||!expected.delete(signature(row))||
        row.mae==null||!Number.isFinite(row.mae)||row.mae<0||
        row.rmse==null||!Number.isFinite(row.rmse)||row.rmse+1e-10<row.mae||
        (row.gain!==null&&(!Number.isFinite(row.gain)||row.gain>100)))return index
    }
    const upgraded:GruIndex={...index,gruExport:extra.export_id,forecast:index.forecast.concat(extra.forecast)}
    return upgraded
  }catch{return index}
}

export async function addGruForecast(detail:Detail,index:Index,signal:AbortSignal):Promise<Detail>{
  const expected=(index as GruIndex).gruExport
  const session=index.sessions.find(s=>s.session===detail.session)
  if(!expected||!session||detail.run_id!==index.run_id||signal.aborted||
     !index.forecast.some(r=>r.model===model))return detail
  try{
    const extra=await load<TripFile>(prefix+encodeURIComponent(detail.session),signal)
    if(signal.aborted||!compatible(index,extra)||extra.export_id!==expected||
       extra.session!==session.session||extra.driver!==session.driver||
       !Array.isArray(extra.idx)||extra.idx.length!==detail.idx.length||
       extra.idx.some((v,i)=>v!==detail.idx[i])||
       !extra.forecast||Object.keys(extra.forecast).length!==keys.length)return detail
    // Eligibility is defined by the recorded time grid and segment boundaries.
    // A changed LSTM value anywhere in the trip must not hide GRU in replay.
    const {idx,seg}=detail
    for(const key of keys){
      const h=Number(key.split(':')[2])
      const pred=extra.forecast[key]
      if(!Array.isArray(pred)||pred.length!==idx.length||pred.some((v,i)=>{
        const eligible=i>=49&&i+h<idx.length&&idx[i+h]-idx[i-49]===49+h&&seg?.[i+h]===seg?.[i-49]
        return eligible?!Number.isFinite(v):v!==null
      }))return detail
    }
    return {...detail,forecast:{...detail.forecast,...extra.forecast}}
  }catch{return detail}
}

