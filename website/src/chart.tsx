import {useLayoutEffect,useRef,useState} from 'react'
import { init, use, type ECharts, type EChartsCoreOption } from 'echarts/core'
import { LineChart, BarChart } from 'echarts/charts'
import { GridComponent, DataZoomComponent, TooltipComponent, MarkAreaComponent, MarkLineComponent, MarkPointComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import {blue,clock,count,fmt,lowerBound,type N} from './data'

use([LineChart,BarChart,GridComponent,DataZoomComponent,TooltipComponent,MarkAreaComponent,MarkLineComponent,MarkPointComponent,CanvasRenderer])
export type XY=[number,N]
export type Layer={name:string;color:string;data:XY[];dashed?:boolean;fill?:boolean;bar?:boolean;point?:XY;thin?:boolean;radius?:number
  symbol?:'circle'|'diamond';issuedAfter?:number}
export type Span={start:number;end:number;color:string;label?:string}
// Forecast samples are indexed by issue time. Check continuity only as far as the
// observer's clock, so a future gap cannot influence the trace before it occurs.
export function line(t:number[],y:N[],from=t[0],to=t.at(-1)!,shift=0,seg?:number[],knownThrough=to):XY[] {
  const out:XY[]=[]
  let lastBoundary=0
  for(let i=lowerBound(t,from-shift);i<t.length&&t[i]<=knownThrough&&t[i]+shift<=to;i++){
    const x=t[i]+shift
    if(out.length&&(t[i]>t[i-1]+1||seg?.[i]!==seg?.[i-1]))out.push([(t[i-1]+shift+x)/2,null])
    const until=Math.min(x,knownThrough)
    const j=i+(until-t[i])
    if(seg&&shift){
      for(let k=Math.max(i+1,lastBoundary+1);k<=j&&k<t.length&&t[k]<=until;k++){
        if(seg[k]!==seg[k-1])lastBoundary=k
      }
    }
    out.push([x,t[j]===until&&lastBoundary<=i&&Number.isFinite(y[i])?y[i]:null])
  }
  return out
}
export function gaps(t:number[],from=t[0],to=t.at(-1)!,seg?:number[]):Span[] {
  const result:Span[]=[]
  for(let i=Math.max(1,lowerBound(t,from));i<t.length&&t[i]<=to;i++){
    if(t[i]-t[i-1]>1)result.push({start:Math.max(t[i-1]+1,from),end:Math.min(t[i],to),color:'#c2cad980'})
    else if(seg&&seg[i]!==seg[i-1])result.push({start:Math.max(t[i]-1,from),end:t[i],color:'#8b99ae80'})
  }
  const next=lowerBound(t,to)
  if(t[next]!==to&&next<t.length&&next>0&&t[next-1]<to)result.push({start:Math.max(t[next-1]+1,from),end:to,color:'#c2cad980'})
  return result
}
export function Chart({name,option,height=260,chartKey}:{
  name:string;option:EChartsCoreOption;height?:number;chartKey?:string
}){
  const host=useRef<HTMLDivElement>(null),chart=useRef<ECharts|null>(null)
  useLayoutEffect(()=>{
    const el=host.current!
    const c=init(el,undefined,{renderer:'canvas',devicePixelRatio:Math.min(devicePixelRatio,2)})
    chart.current=c
    let frame=0
    const obs=new ResizeObserver(()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{if(!c.isDisposed()&&el.clientWidth)c.resize()})})
    obs.observe(el)
    return ()=>{obs.disconnect();cancelAnimationFrame(frame);c.dispose();chart.current=null}
  },[chartKey])
  useLayoutEffect(()=>{
    // Rewinding must clear the old tooltip and paint the new domain before the next frame.
    chart.current?.dispatchAction({type:'hideTip'})
    chart.current?.setOption(option,{notMerge:true,lazyUpdate:false,silent:true})
  },[option,chartKey])
  return <div className="plot" style={{height}} ref={host} role="img" aria-label={name}/>
}
export const axis={axisLine:{show:false},axisTick:{show:false},axisLabel:{fontSize:12,color:'#455a75',hideOverlap:true,formatter:(n:number|string)=>typeof n==='number'?n.toLocaleString('vi-VN',{maximumSignificantDigits:5}):n},
  splitLine:{show:true,lineStyle:{type:'dashed',color:'#d9e0ea'}}}
export const chartBase={animation:false,textStyle:{fontFamily:'"Manrope Variable", Arial, sans-serif'},grid:{left:8,right:12,bottom:8,top:16,containLabel:true},
  tooltip:{trigger:'axis',renderMode:'richText',confine:true,transitionDuration:0,hideDelay:0,backgroundColor:'#10243d',padding:[10,14],borderWidth:0,textStyle:{color:'#fff',fontSize:13}}}
// Stacking on all signs keeps the shadow symmetric even when the lower bound is negative.
function bandSeries({data,radius:q,color}:Layer) {
  if(q==null)return []
  const common={type:'line',stack:'interval',stackStrategy:'all',showSymbol:false,silent:true,
    z:1,clip:true,connectNulls:false,tooltip:{show:false},emphasis:{disabled:true},lineStyle:{width:0}}
  return [
    {...common,data:data.map(([t,y])=>[t,y==null?null:y-q])},
    {...common,data:data.map(([t,y])=>[t,y==null?null:q*2]),areaStyle:{color,opacity:.19}}
  ]
}
export function Plot({name,layers,height,unit='m/s²',x='time',zoom=false,from,to,now,spans=[],markers=[],log=false,chartKey,keys=[],table=true}:{
  name:string;layers:Layer[];height?:number;unit?:string;x?:'time'|'lag'|'frequency';zoom?:boolean
  from?:number;to?:number;now?:number;spans?:Span[];markers?:number[];log?:boolean;chartKey?:string;keys?:[string,string][];table?:boolean
}) {
  const show=(n:number)=>x==='time'?clock(n,now!=null&&n%10!==0):x==='lag'?secLabel(n/10):fmt(n,n%1?2:0)+' Hz'
  const at=(n:number)=>x==='time'?clock(n):x==='frequency'?fmt(n,4)+' Hz':show(n)
  const axisName=x==='time'?'Phút:giây':x==='lag'?'Độ trễ':'Tần số'
  const tip=(values:{seriesIndex:number;value:XY}[])=>{
    const entries=values.filter(v=>layers[v.seriesIndex]&&Array.isArray(v.value))
    if(!entries.length)return ''
    const tick=entries[0].value[0]
    const lines=[axisName+'  '+at(tick)]
    for(const {seriesIndex,value:[time,y]} of entries){
      if(time!==tick||y==null||!Number.isFinite(y))continue
      const l=layers[seriesIndex]
      lines.push(l.name+'  '+fmt(y,4)+' '+unit)
      if(l.issuedAfter!=null)lines.push('Phát '+clock(tick-l.issuedAfter)+' → Đích '+clock(tick))
      if(l.radius!=null)lines.push('Dải 90%  ['+fmt(y-l.radius,4)+' · '+fmt(y+l.radius,4)+'] '+unit)
    }
    return lines.length>1?lines.join('\n'):''
  }
  const limits=now==null?[]:[{xAxis:now,lineStyle:{type:'solid',width:1.5,color:'#152c49'}}]
  const option={
    ...chartBase,
    grid:{...chartBase.grid,top:14,bottom:zoom?49:6},
    tooltip:{...chartBase.tooltip,formatter:tip,
      axisPointer:{type:'line',animation:false,snap:true,label:{show:true,formatter:({value}:{value:number})=>at(value)}}},
    xAxis:{...axis,type:'value',min:from??'dataMin',max:to??'dataMax',axisLabel:{...axis.axisLabel,formatter:show,margin:12},splitLine:{show:false}},
    yAxis:{...axis,type:log?'log':'value',scale:!layers.some(l=>l.bar),splitNumber:4,
      axisLabel:{...axis.axisLabel,formatter:(v:number)=>log?v.toExponential(0):String(+v.toFixed(3)).replace('.',',')}},
    dataZoom:zoom?[{type:'inside',filterMode:'none'},{type:'slider',height:23,bottom:4,brushSelect:true,showDetail:false,
      fillerColor:'#246bdd19',dataBackground:{lineStyle:{color:'#5080c6'},areaStyle:{color:'#87abe2'}},borderColor:'#dae3f0',moveHandleSize:3,filterMode:'none'}]:[],
    series:[...layers.map((ly,i)=>({
      name:ly.name,data:ly.data,type:ly.bar?'bar':'line',showSymbol:false,clip:true,
      // Keep the real coordinates, including nulls inserted at recording breaks.
      connectNulls:false,large:false,emphasis:{disabled:true},
      lineStyle:{color:ly.color,width:ly.thin?1.1:2,type:ly.dashed?'dashed':'solid'},
      itemStyle:{color:ly.color},barMaxWidth:7,
      areaStyle:ly.fill?{color:{type:'linear',x:0,y:0,x2:0,y2:1,colorStops:[{offset:0,color:ly.color+'38'},{offset:1,color:ly.color+'04'}]}}:undefined,
      markPoint:ly.point?{silent:true,symbol:ly.symbol??'circle',symbolSize:ly.symbol==='diamond'?15:10,label:{show:false},itemStyle:{color:ly.color,borderColor:'#fff',borderWidth:1.5},data:[{coord:ly.point}]}:undefined,
      markLine:i?undefined:{silent:true,symbol:'none',label:{show:false},data:[...limits,...markers.map(v=>({xAxis:v,lineStyle:{color:'#c75904',type:'dashed'}}))]},
      markArea:i?undefined:{silent:true,label:{show:false},data:spans.map(s=>[{name:s.label??'',xAxis:s.start,itemStyle:{color:s.color}},{xAxis:s.end}])},
    })),...layers.flatMap(bandSeries)]
  }
  return <>
    <div className="legend">{layers.map(l=><span key={l.name}><i className={l.symbol?'legend-'+l.symbol:''} style={{color:l.color,borderColor:l.color,borderStyle:l.dashed?'dashed':'solid'}}/>{l.name}</span>)}
      {layers.filter(l=>l.radius!=null).map(l=><span key={l.name+'-band'}><i className="event-key" style={{background:l.color+'30',borderColor:l.color}}/>Dải 90% · ±{fmt(l.radius,3)}</span>)}
      {keys.map(([s,c])=><span key={s}><i className="event-key" style={{background:c+'30',borderColor:c}}/>{s}</span>)}<span className="unit">{axisName} · {unit}</span></div>
    <Chart option={option} height={height} name={name} chartKey={chartKey}/>
    {table&&<Readout name={name} layers={layers} axisLabel={axisName} at={at} unit={unit} now={now}/>}
  </>
}
function Readout({name,layers,axisLabel,at,unit,now}:{name:string;layers:Layer[];axisLabel:string;at:(n:number)=>string;unit:string;now?:number}){
  const [open,setOpen]=useState(false)
  const [first,setFirst]=useState<number|null>(null)
  const maps=open?layers.map(l=>new Map(l.data.filter(([,v])=>v!=null))):[]
  const ticks=Array.from(new Set(maps.flatMap(m=>Array.from(m.keys())))).sort((a,b)=>a-b)
  const size=10
  const start=Math.min(Math.max(0,ticks.length-size),first??(now==null?0:Math.max(0,lowerBound(ticks,now)-4)))
  return <details className="chart-readout" onToggle={e=>{setOpen(e.currentTarget.open);setFirst(null)}}>
    <summary>Đọc số liệu trên hình</summary>
    {open&&(!ticks.length?<p>Chưa có số đo để hiển thị.</p>:<>
      <div className="row">
        <button type="button" className="plain" disabled={!start} onClick={()=>setFirst(Math.max(0,start-size))}>Mốc trước</button>
        <span>{count(start+1)}–{count(Math.min(start+size,ticks.length))} / {count(ticks.length)} mốc · {unit}</span>
        <button type="button" className="plain" disabled={start+size>=ticks.length} onClick={()=>setFirst(start+size)}>Mốc sau</button>
      </div>
      <div className="scroll"><table aria-label={name+' · bảng số liệu'}>
        <thead><tr><th>{axisLabel}</th>{layers.map(l=><th key={l.name}>{l.name}</th>)}</tr></thead>
        <tbody>{ticks.slice(start,start+size).map(t=><tr key={t}><td>{at(t)}</td>{maps.map((m,i)=><td key={i}>{fmt(m.get(t),4)}</td>)}</tr>)}</tbody>
      </table></div>
    </>)}
  </details>
}
function secLabel(n:number){return fmt(n,n%1?1:0)+' s'}
export function Bars({labels,values,counts,title}:{labels:string[];values:N[];counts:number[];title:string}){
  const option={...chartBase,
    tooltip:{...chartBase.tooltip,trigger:'item',formatter:({dataIndex:i}:{dataIndex:number})=>[labels[i],'RMSE  '+fmt(values[i],4)+' m/s²',fmt(counts[i],0)+' mốc'].join('\n')},
    xAxis:{...axis,type:'category',data:labels,splitLine:{show:false},axisLabel:{...axis.axisLabel,interval:0,formatter:(l:string)=>l==='Persistence'?'Giữ\nnguyên':l==='Thay đổi áp suất lốp'?'Thay đổi\náp suất lốp':l==='Chưa có nhãn'?'Chưa có\nnhãn':l.replace(' ','\n')}},
    yAxis:{...axis,type:'value',splitNumber:4},
    series:[{name:'RMSE',type:'bar',barMaxWidth:60,data:values,itemStyle:{color:blue,borderRadius:[5,5,0,0]},
      label:{position:'top',show:true,color:'#1d395e',formatter:({value}:{value:number})=>fmt(value,3)}}]}
  return <Chart option={option} name={title} height={248}/>
}
