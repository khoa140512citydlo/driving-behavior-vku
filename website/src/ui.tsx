import { AlertTriangle, ArrowUpRight, ChevronDown, LoaderCircle } from 'lucide-react'
import type {ReactNode} from 'react'
import {getKey, readKey, modelName, sec, sessionName, unique, type AppState, type Detail} from './data'

type Value=number|string
export function Select<T extends Value>({label,value,choices,display=String,onChange,small=false,id,wide=false}:{
  label:string; value:T; choices:T[]; display?:(x:T)=>string; onChange:(v:T)=>void; small?:boolean; id?:string; wide?:boolean
}) {
  if(!choices.length) return null
  return <label className={'pick'+(wide?' wide':'')}>
    <span className={small?'sr-only':'field'}>{label}</span>
    <span className="select-wrap"><select value={value} aria-label={label} title={display(value)} data-testid={id} onChange={e=>onChange(choices[e.currentTarget.selectedIndex])}>
      {choices.map(x=><option value={x} key={x}>{display(x)}</option>)}
    </select><ChevronDown size={16} aria-hidden="true"/></span>
  </label>
}
export function Tabs<T extends Value>({value,choices,display=String,onChange,label}:{
  value:T;choices:readonly T[];display?:(x:T)=>string;onChange:(v:T)=>void;label:string
}) {
  return <div role="group" aria-label={label} className="tabs">
    {choices.map(x=><button key={x} type="button" onClick={()=>onChange(x)} aria-pressed={x===value}>{display(x)}</button>)}
  </div>
}
export function Blank({text,busy=false}:{text:string;busy?:boolean}) {
  return <div className="blank" role="status">{busy?<LoaderCircle className="animate-spin"/>:<AlertTriangle/>}<span>{text}</span></div>
}
export function DetailView({state,children}:{state:AppState;children:(s:Detail)=>ReactNode}) {
  return state.detail?<>{children(state.detail)}</>:<Blank busy={!state.error} text={state.error||'Đang đọc tín hiệu…'}/>
}
export function SessionSelect({state,small=false}:{state:AppState;small?:boolean}) {
  const {index,session,go}=state
  const choices=index.sessions
  return <Select label="Chuyến đi" value={session.session} id="session" small={small} wide
    choices={choices.map(x=>x.session)}
    display={x=>sessionName(choices.find(c=>c.session===x)!)}
    onChange={x=>go((location.hash.slice(1)||'overview') as Parameters<typeof go>[0],x)}/>
}
export function Controls({children}:{children:ReactNode}) {
  return <div className="controls">{children}</div>
}
export function ForecastControls({state,d}:{state:AppState;d:Detail}) {
  const keys=Object.keys(d.forecast),{model,seed,h}=readKey(getKey(keys,state.fcKey))
  if(!keys.length)return null
  const fam=keys.map(readKey),forModel=fam.filter(k=>k.model===model)
  const seeds=unique(forModel.map(k=>k.seed)).sort((a,b)=>a-b)
  const horizons=unique(forModel.filter(k=>k.seed===seed).map(k=>k.h)).sort((a,b)=>a-b)
  function pick(m:string,s:number,a:number) {
    const valid=fam.filter(k=>k.model===m)
    const candidate=valid.find(v=>v.seed===s&&v.h===a)??valid.find(v=>v.h===a)??valid[0]
    state.setFcKey([m,candidate.seed,candidate.h].join(':'))
  }
  return <>
    <Select label="Mô hình" id="model" value={model} choices={unique(fam.map(k=>k.model))} display={modelName} onChange={m=>pick(m,seed,h)}/>
    {seed!==0&&<Select label="Seed" id="seed" value={seed} choices={seeds} onChange={s=>pick(model,s,h)}/>}
    <div><div className="field">Dự báo sau</div><Tabs label="Khoảng dự báo" value={h} choices={horizons} display={sec} onChange={a=>pick(model,seed,a)}/></div>
  </>
}
export function Title({title,desc,action}:{title:string;desc?:ReactNode;action?:ReactNode}) {
  return <header className="page-title"><div><h1>{title}</h1>{desc&&<p>{desc}</p>}</div>{action}</header>
}
export function Panel({title,desc,action,children,className=''}:{title:string;desc?:ReactNode;action?:ReactNode;children:ReactNode;className?:string}) {
  return <section className={'panel '+className}>
    <header><div><h2>{title}</h2>{desc&&<p className="caption">{desc}</p>}</div>{action}</header>
    {children}
  </section>
}
export function More({children,onClick}:{children:ReactNode;onClick:()=>void}) {
  return <button className="link" onClick={onClick}>{children}<ArrowUpRight size={16}/></button>
}
export function Stats({items}:{items:[string,ReactNode,ReactNode?][]}) {
  return <dl className="stats">{items.map(([title,value,sub])=><div key={title}><dt>{title}</dt><dd>{value}</dd>{sub&&<dd className="caption">{sub}</dd>}</div>)}</dl>
}
export function Note({children}:{children:ReactNode}){return <p className="note">{children}</p>}
export function Table({headers,rows,caption}:{headers:string[];rows:ReactNode[][];caption:string}) {
  return <div className="scroll"><table aria-label={caption}>
    <thead><tr>{headers.map((h,i)=><th key={i}>{h}</th>)}</tr></thead>
    <tbody>{rows.map((cells,i)=><tr key={i}>{cells.map((cell,j)=><td key={j}>{cell}</td>)}</tr>)}</tbody>
  </table></div>
}
