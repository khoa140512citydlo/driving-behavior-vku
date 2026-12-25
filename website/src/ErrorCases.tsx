import {useEffect, useId, useState} from 'react'
import {ChevronDown, Play} from 'lucide-react'
import {clock, count, fmt, label, load, pct, type AppState, type Index} from './data'
import type {EventRow, Lab} from './experiment'
import {usePreference} from './prefs'
import {Select} from './ui'
import './error-cases.css'

const model='ET-hold'
const categories=['none','other','same'] as const
type Kind=typeof categories[number]
type Span={start:number;end:number}
type Alert=Span & {driver:string;session:string;seg:number;block:number;kind:Kind}
type Supplement={
  version:string;run_id:string;base_run:string;model:string;label:number;iou:number
  counts:Record<Kind,number>;cases:Alert[]
}
const names:Record<Kind,string>={
  none:'Không trùng sự kiện nào',
  other:'Chỉ trùng sự kiện khác lớp',
  same:'Trùng tăng tốc dưới 30% IoU',
}
const intersection=(a:Span,b:Span)=>Math.max(0,Math.min(a.end,b.end)-Math.max(a.start,b.start))
const union=(a:Span,b:Span)=>Math.max(a.end,b.end)-Math.min(a.start,b.start)
const ratio=(a:Span,b:Span)=>intersection(a,b)/union(a,b)
const overlaps=(a:Alert,lab:Lab)=>lab.events.filter(e=>e.session===a.session&&intersection(e,a)>0)
const span=(r:Span)=>clock(r.start)+' – '+clock(r.end)

// Check the scored pieces against the original web streams as well as the per-person
// denominators. A decision run may extend beyond either end of a scored piece.
function compatible(data:Supplement,index:Index,lab:Lab){
  if(!index.ext||data?.version!=='2.3'||data.base_run!==index.run_id||data.run_id!==lab.run_id||
     data.model!==model||data.label!==1||data.iou!==.3||!data.cases?.length)return false
  const keys=new Set<string>()
  for(const c of data.cases){
    if(![c.start,c.end,c.seg,c.block].every(v=>Number.isSafeInteger(v)&&v>=0)||c.start>=c.end||
       !index.sessions.some(s=>s.annotated&&s.driver===c.driver&&s.session===c.session)||
       !index.ext.segments[c.session].some(([a,b,g])=>g===c.seg&&a<=c.start&&c.end<=b)||
       !lab.streams[c.session][model].some(([a,b,k])=>k===1&&a<=c.start&&c.end<=b&&(c.start-a)%2===0))return false
    const refs=overlaps(c,lab),same=refs.filter(e=>e.label===1)
    if(c.kind!==(same.length?'same':refs.length?'other':'none')||same.some(r=>ratio(c,r)>=data.iou))return false
    keys.add(c.session+'/'+c.start)
  }
  if(keys.size!==data.cases.length||categories.some(k=>data.cases.filter(c=>c.kind===k).length!==data.counts[k]))return false
  const scores=lab.scores.filter(s=>s.model===model)
  return scores.every(s=>s.by_class.find(c=>c.label===1)?.fp===
    data.cases.filter(c=>s.driver==='All'||c.driver===s.driver).length)
}

export function ErrorCases({state,driver='All'}:{state:AppState;driver?:string}){
  const {lab,index}=state
  const id=useId()
  const [open,setOpen]=usePreference('errors23.open',false)
  const [data,setData]=useState<Supplement|null>()
  const cls=lab?.scores.find(r=>r.model===model&&r.driver===driver)?.by_class.find(c=>c.label===1)
  useEffect(()=>{
    if(!open||!lab||!index.ext)return
    const controller=new AbortController()
    setData(undefined)
    load<Supplement>('v23/error_cases23',controller.signal).then(result=>{
      if(!controller.signal.aborted)setData(compatible(result,index,lab)?result:null)
    }).catch(()=>{if(!controller.signal.aborted)setData(null)})
    return ()=>controller.abort()
  },[open,index,lab])
  if(!lab||!index.ext||!cls)return null
  const scope=driver==='All'?'Tất cả tài xế':driver
  return <section className="ec23" aria-label="Đối chiếu báo tăng tốc của ET-hold">
    <button type="button" className="ec23-open" data-testid="error-cases-toggle"
      aria-expanded={open} aria-controls={id} onClick={()=>setOpen(v=>!v)}>
      <span><b>Phân tích lỗi tăng tốc</b><span>ET-hold · {scope} · {count(cls.fp)} lần báo không khớp</span></span>
      <ChevronDown size={20} aria-hidden="true"/>
    </button>
    <div id={id} hidden={!open} className="ec23-body">
      {open&&(cls.fp===0?<p role="status">{scope} không có lần báo tăng tốc nào không khớp. Đã ghép {count(cls.tp)} sự kiện, bỏ sót {count(cls.fn)}.</p>:
        data===undefined?<p role="status">Đang đối chiếu các đoạn báo…</p>:
        data===null?<p role="status">Thiếu dữ liệu phân tích lỗi hoặc dữ liệu không khớp với lần chạy hiện tại. Các chỉ số gốc vẫn dùng được.</p>:
        <CasePicker key={driver} driver={driver} state={state} lab={lab}
          alerts={data.cases.filter(c=>driver==='All'||c.driver===driver)} total={cls.tp+cls.fp}/>)}
    </div>
  </section>
}

function CasePicker({state,alerts,driver,total,lab}:{state:AppState;alerts:Alert[];driver:string;total:number;lab:Lab}){
  const [saved,setKind]=usePreference<Kind>('errors23.kind.'+driver,'none')
  const kind=alerts.some(a=>a.kind===saved)?saved:alerts[0].kind
  const filtered=alerts.filter(a=>a.kind===kind)
  const [offset,select]=usePreference('errors23.example.'+driver+'.'+kind,0)
  const selected=Number.isSafeInteger(offset)&&offset>=0&&offset<filtered.length?offset:0
  const chosen=filtered[selected]
  const refs=overlaps(chosen,lab)
  const best=refs.filter(r=>r.label===1).sort((a,b)=>ratio(chosen,b)-ratio(chosen,a))[0]
  const scope=driver==='All'?'Tất cả tài xế':driver
  return <>
    <p>{scope} · Trong <b>{count(total)}</b> lần báo tăng tốc, <b>{count(alerts.length)}</b> lần không ghép được với nhãn.
      {' '}Chọn một nhóm để xem lại từng đoạn đã chấm.</p>
    <div className="ec23-types" role="group" aria-label="Lọc theo đoạn trùng thời gian">
      {categories.map(k=>{
        const n=alerts.filter(c=>c.kind===k).length
        return <button key={k} type="button" data-testid={'error-type-'+k} disabled={!n}
          aria-pressed={kind===k} onClick={()=>setKind(k)}>
          <span>{names[k]}</span><b>{count(n)}</b>
        </button>
      })}
    </div>
    <div className="ec23-select">
      <Select id="error-example" wide label="Đoạn báo được chấm" choices={filtered.map((_,i)=>i)}
        value={selected} onChange={select} display={i=>{
          const c=filtered[i]
          return (i+1)+' · '+c.driver+' · '+c.session.split('_').at(-1)+' · '+clock(c.start)
        }}/>
      <button className="primary" type="button" data-testid="error-replay"
        data-session={chosen.session} data-tick={chosen.start}
        onClick={()=>state.go('replay',chosen.session,chosen.start,model)}>
        <Play size={16} aria-hidden="true"/>Phát lại đoạn báo
      </button>
    </div>
    <div className="ec23-result" aria-live="polite" data-testid="error-detail">
      <strong>{chosen.driver} · Chuyến {chosen.session.split('_').at(-1)} · Đoạn {selected+1}/{filtered.length}</strong>
      <p>ET-hold báo tăng tốc từ <b>{clock(chosen.start)}</b> đến <b>{clock(chosen.end)}</b> trong vùng chấm.</p>
      {refs.length===0?<p>Không có sự kiện tham chiếu nào trùng thời gian với đoạn này.</p>:
        <p>Nhãn trùng thời gian · {refs.map(ref=>label(ref.label)+' '+span(ref)).join(' · ')}</p>}
      {best?<Overlap alert={chosen} reference={best}/>:kind==='other'?
        <p>Khoảng thời gian có phần trùng, nhưng cần cùng lớp mới được ghép.</p>:null}
    </div>
    <p className="mini-note">So sánh các đoạn trong vùng có nhãn. Nếu trùng nhiều loại, ưu tiên kiểm tra nhãn tăng tốc.
      {' '}Đây là cách phân nhóm theo thời gian. Chưa thể xác định nguyên nhân từ nhãn và dự đoán.</p>
  </>
}

function Overlap({alert,reference}:{alert:Alert;reference:EventRow}){
  return <p>IoU cao nhất với nhãn tăng tốc là {fmt(intersection(alert,reference)/10,1)} s giao
    {' '}/ {fmt(union(alert,reference)/10,1)} s hợp = <b>{pct(ratio(alert,reference))}</b>, dưới ngưỡng ghép 30%.</p>
}
