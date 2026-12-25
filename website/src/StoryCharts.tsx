import {useEffect,useRef,useState} from 'react'
import {clock,count,fmt,modelName,pct} from './data'
import dataset from './story24.json'

export const lesson=dataset
export type Clip=typeof lesson.clips[number]
export const brake=lesson.clips.find(c=>c.kind==='brake')!
export const numberText=(x:number,d=3)=>fmt(x,d).replace('-','−')
export const clipNames:Record<string,string>={accel:'Tăng tốc',brake:'Phanh',turn:'Vào cua',miss:'Ví dụ sai'}
export const labelAt=(code:number)=>['Nền', 'Tăng tốc','Phanh','Vào cua'][code]??'Chưa có nhãn'
const modelTitle=(key:string)=>key==='Persistence'?'Giữ số đo cuối':modelName(key)
const lineBlue='#1059ce',orange='#b5480b',ink='#1a3a5c',teal='#087561'
const replayScale:Record<string,[number,number]>={brake:[-5,2],accel:[0,1.5],turn:[0,.5],miss:[-1,4]}

type ChartMode='record'|'live'|'predict'|'show'
// Times always refer to the measured 10 Hz grid. The replay only draws the
// current 20-sample window and the forecast only adds observations on reveal.
export function Trace24({clip:c,mode,tick=c.tick}:{clip:Clip;mode:ChartMode;tick?:number}){
  const plot=useRef<SVGSVGElement>(null)
  const [width,setWidth]=useState(530)
  useEffect(()=>{
    const el=plot.current
    if(!el)return
    const observer=new ResizeObserver(entries=>setWidth(Math.max(210,Math.round(entries[0].contentRect.width))))
    observer.observe(el)
    return ()=>observer.disconnect()
  },[])
  const record=mode==='record',live=mode==='live',future=!live&&!record,shown=mode==='show'
  const spin=c.kind==='turn',start=record?c.start-12:live?tick-19:c.tick-49
  const end=record?c.end+12:live?tick:c.tick+10
  const limit=future&&!shown?c.tick:end
  const samples=(spin?c.gz:c.x).slice(start-c.first,limit-c.first+1)
  const scale=future?[...samples,lesson.prediction]:samples
  const small=width<430
  const H=small?182:226,left=spin?40:31,right=width-13,top=28,bottom=H-34
  const x=(t:number)=>left+(t-start)/(end-start)*(right-left)
  const increment=spin ? .1 : 1
  const [floor,ceil]=live?replayScale[c.kind]:[
    Math.floor(Math.min(...scale,0)/increment)*increment,
    Math.max(increment,Math.ceil(Math.max(...scale,0)/increment)*increment)]
  const y=(v:number)=>bottom-(v-floor)/(ceil-floor)*(bottom-top)
  const points=samples.map((v,i)=>x(start+i)+','+y(v)).join(' ')
  const xTime=live?tick:c.tick
  const labels=[floor,...(floor<0?[0]:[]),ceil]
  const intro=record?'Vùng tô là thời gian có nhãn '+clipNames[c.kind].toLowerCase():live?'Mỗi điểm cách nhau một phần mười giây':'Hình thoi cam là giá trị dự báo'
  const title=spin?'Tốc độ xoay quanh Z · rad/s':'Gia tốc X · m/s²'
  const describe=title+' từ '+clock(start)+' đến '+clock(limit)+'. '+intro+'.'
  return <div className="t24-chart">
    <div className="t24-chart-title"><strong>{title}</strong><span>{live?'20 mẫu':future?'Dự báo 1 giây':'Chuyến 46680'}</span></div>
    <svg ref={plot} viewBox={'0 0 '+width+' '+H} className="t24-graph" role="img" aria-label={describe} fill={ink}
      fontSize={small?12:14} fontWeight="600" data-testid="story-graph" data-last={limit} data-start={start}>
      {record&&<rect x={x(c.start)} width={x(c.end)-x(c.start)} y={top} height={bottom-top} fill="#cfebe7" rx={3}/>}
      {future&&<rect x={x(c.tick)} y={top} width={right-x(c.tick)} height={bottom-top} fill="#fce8d6" rx={2}/>}
      {labels.map(v=><g key={v}>
        <path d={'M'+left+' '+y(v)+'H'+right} stroke={v===0?'#859cb4':'#c3d3e4'}/>
        <text x={left-7} y={y(v)+4} textAnchor="end">{numberText(v,Number.isInteger(v)?0:1)}</text>
      </g>)}
      {record&&<text x={(x(c.start)+x(c.end))/2} y={17} fill={teal} textAnchor="middle" fontWeight={780}>Nhãn · {clipNames[c.kind]}</text>}
      {future&&<>
        <path d={'M'+x(c.tick)+' '+top+'V'+bottom} stroke={ink} strokeDasharray="5 4"/>
        <text x={x(c.tick)-5} textAnchor="end" y={17}>Lúc dự báo</text>
        <text x={right} textAnchor="end" y={17} fill={orange}>+1 s</text>
        {shown&&<path d={'M'+right+' '+y(lesson.prediction)+'V'+y(samples.at(-1)!)} stroke={orange} strokeWidth={2} strokeDasharray="4 3"/>}
      </>}
      <polyline points={points} fill="none" stroke={lineBlue} strokeWidth={3.1} strokeLinecap="round" strokeLinejoin="round" data-testid="story-trace"/>
      {!record&&<circle cx={x(limit)} cy={y(samples.at(-1)!)} r={5.4} fill={lineBlue} stroke="white" strokeWidth={2}/>}
      {future&&<rect x={-7} y={-7} width={14} height={14} transform={'translate('+right+' '+y(lesson.prediction)+') rotate(45)'} fill={orange} stroke="white" strokeWidth={1.5}/>}
      <text x={left-6} y={bottom+23}>{clock(start)}</text>
      <text x={right+6} y={bottom+23} textAnchor="end">{clock(end)}</text>
      {width>=350&&<text x={(left+right)/2} y={bottom+23} textAnchor="middle">{clock(Math.round((start+end)/2))}</text>}
      {live&&<text x={right} y={17} textAnchor="end" fill={lineBlue} fontWeight="750">{numberText(samples.at(-1)!,spin?3:2)} {spin?'rad/s':'m/s²'}</text>}
    </svg>
    {!live&&<div className="t24-legend"><span><i/>Số đo sau lọc</span>
      {record?<span><i className="t24-zone"/>Đoạn được chọn</span>:<span><i className="t24-dot"/>Dự báo lúc {clock(xTime)}</span>}
    </div>}
  </div>
}

export function ModelBars(){
  const max=Math.max(...lesson.ranking.map(r=>r.rmse))
  return <div className="t24-ranking">
    <div className="t24-chart-title"><strong>Sai số dự báo · m/s²</strong><span>RMSE</span></div>
    <p>Thanh càng ngắn, sai số càng nhỏ.</p>
    <ol>{lesson.ranking.map((row,i)=><li key={row.model} data-testid={'story-rank-'+row.model} className={i===0?'t24-best':''}>
      <span>{modelTitle(row.model)}</span><i aria-hidden="true"><i style={{width:row.rmse/max*100+'%'}}/></i>
      <b>{fmt(row.rmse,4)}</b>
    </li>)}</ol>
  </div>
}

export function EventBars(){
  return <div className="t24-counts" data-testid="story-totals">
    <div className="t24-chart-title"><strong>Nhận dạng sự kiện</strong><span>ET-hold</span></div>
    {[[lesson.events,'Trong các sự kiện có nhãn','sự kiện được tìm thấy'],[lesson.alarms,'Trong các lần mô hình báo','lần báo khớp với nhãn']].map(([total,text,label],i)=>{
      const ratio=lesson.detected/Number(total)
      return <div className="t24-ratio" key={i}>
        <div><span>{text}</span><b>{pct(ratio)}</b></div>
        <i aria-hidden="true"><i style={{width:ratio*100+'%'}}/></i>
        <p><strong>{count(lesson.detected)} / {count(Number(total))}</strong> {label}</p>
      </div>
    })}
  </div>
}
