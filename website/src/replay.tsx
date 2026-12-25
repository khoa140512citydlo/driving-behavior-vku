import {useEffect,useMemo,useRef,useState} from 'react'
import {ChevronLeft,ChevronRight,Pause,Pin,Play,RotateCcw,SkipBack,SkipForward} from 'lucide-react'
import {gaps,Plot,line,type Layer,type Span} from './chart'
import {behavior,blue,channels,clock,colors,findTick,fmt,historyHint,label,lowerBound,modelName,orange,readKey,sec,
  type AppState,type Detail,type N} from './data'
import {Blank,Controls,DetailView,ForecastControls,Note,Panel,Select,SessionSelect,Table,Tabs,Title} from './ui'
import {usePreference} from './prefs'
import {Term} from './glossary'
import './replay22.css'

const horizons=[5,10,20],rates=[.5,1,2,5,10]
const numberAt=(v:N|undefined):N=>v!=null&&Number.isFinite(v)?v:null

// Collapse discontinuities into distinct runs, including changes of segment ID
// at adjacent ticks. No decision, history or measured pair crosses a boundary.
function timeIndex(d:Detail){
  let id=0,run=0
  const history:number[]=[]
  const seg=d.idx.map((t,i)=>{
    if(i&&(t!==d.idx[i-1]+1||d.seg?.[i]!==d.seg?.[i-1])){id++;run=0}
    history.push(++run)
    return id
  })
  return {seg,history}
}

type TimeIndex=ReturnType<typeof timeIndex>
type Pair={
  issued:number;target:number;h:number;pred:N;measured:N;error:N;noPrediction:string;status:string;targetLabel?:number
}
function pairAt(d:Detail,index:TimeIndex,issued:number,h:number,key:string,seen:number):Pair{
  const target=issued+h,i=findTick(d.idx,issued)
  const raw=issued<=seen&&i>=0?numberAt(d.forecast[key]?.[i]):null
  const noPrediction=i<0?'Thiếu mẫu phát':index.history[i]<50?'Thiếu lịch sử':
    target>d.idx.at(-1)!?'Cuối chuyến':raw==null?'Thiếu dự báo':''
  const pred=noPrediction?null:raw
  // Do not even look up a target sample, class or segment until it arrives.
  const j=target<=seen?findTick(d.idx,target):-1
  const different=i>=0&&j>=0&&index.seg[j]!==index.seg[i]
  const measured=j>=0&&!different?numberAt(d.signals[0][j]):null
  const status=target>d.idx.at(-1)!?'—':target>seen?(pred==null?'—':'Đang chờ'):
    different?'Khác đoạn':measured==null?'Thiếu số đo':''
  const error=measured!=null&&pred!=null?Math.abs(measured-pred):null
  return {issued,target,h,pred,measured,error,noPrediction,status,targetLabel:j>=0&&!different?d.label[j]:undefined}
}

// Use visible reference samples, never the stored end of a future event.
// The last patch stops exactly at the clock in sequential mode.
function visibleSpans(d:Detail,seg:number[],from:number,seen:number){
  const spans:Span[]=[],used=new Set<number>()
  let runStart=0,code=-1
  const finish=(end:number)=>{
    if(code<1||code>3||end<=runStart)return
    const longEnough=end-runStart>=Math.max(24,(seen-from)/8)
    spans.push({start:runStart,end,color:colors[code]+'21',label:longEnough?label(code):undefined})
  }
  for(let i=lowerBound(d.idx,from);i<d.idx.length&&d.idx[i]<=seen;i++){
    const time=d.idx[i]
    if(time===from||i===0||d.label[i]!==code||seg[i]!==seg[i-1]){
      if(i>0)finish(Math.min(time,d.idx[i-1]+1))
      runStart=time
      code=d.label[i]
      if(code>0&&code<=3)used.add(code)
    }
  }
  finish(seen)
  const holes=gaps(d.idx,from,seen,seg)
  const keys:[string,string][]=Array.from(used).sort().map(l=>[label(l),colors[l]])
  if(holes.length)keys.push(['Mất mẫu hoặc đổi đoạn','#77869c'])
  return {spans:[...spans,...holes],keys}
}

export function Replay({state}:{state:AppState}){
  const trip=state.session.session.split('_').at(-1)
  return <>
    <Title title="Phát lại chuyến đi" desc={state.session.driver+' · Chuyến '+trip+' · '+(state.index.smoke?'Dữ liệu phát triển':'Kiểm thử trên tài xế được giữ riêng')}/>
    <Controls><SessionSelect state={state}/>{state.detail&&<ForecastControls state={state} d={state.detail}/>}</Controls>
    <DetailView state={state}>{d=><Player key={d.session} state={state} d={d}/>}</DetailView>
  </>
}

function Player({state,d}:{state:AppState;d:Detail}){
  const {idx}=d
  const time=useMemo(()=>timeIndex(d),[d])
  const max=idx.at(-1)!,cur=Math.min(max,Math.max(0,Math.round(state.tick)))
  const [mode,setMode]=usePreference('replay.mode.'+d.session,'step')
  const [pin,setPin]=usePreference('replay.pin.'+d.session,-1)
  const [rate,setRate]=usePreference('replay.speed',1)
  const speed=rates.includes(rate)?rate:1
  const [playing,setPlaying]=useState(false)
  const whole=mode==='whole',seen=whole?max:cur
  const pinned=Number.isSafeInteger(pin)&&pin>=0&&pin<=cur
  const issued=pinned?pin:cur
  const key=state.fcKey,{model,seed,h}=readKey(key)
  const hasForecast=!!d.forecast[key]&&horizons.includes(h)
  const ids=Object.keys(d.pred)
  const classifier=state.classifier
  const decision=d.pred[classifier]
  const pos=findTick(idx,cur),originPos=findTick(idx,issued)
  const real=numberAt(d.signals[0][pos])
  const known=pos<0?-1:d.label[pos]
  const currentModel=modelName(model)+(seed?' · seed '+seed:'')
  const pairs=horizons.map(a=>pairAt(d,time,issued,a,[model,seed,a].join(':'),seen))
  const active=pairs.find(p=>p.h===h)??pairs[1]

  function decisionAt(i:number){
    if(!decision||i<0)return -1
    if(decision[i]>=0)return i
    return i>0&&state.index.mode==='continuous'&&time.seg[i]===time.seg[i-1]&&decision[i-1]>=0?i-1:-1
  }
  const latest=decisionAt(pos)
  const clockRef=useRef(cur)
  const writeTick=useRef(state.setTick)
  clockRef.current=cur
  writeTick.current=state.setTick
  function seek(t:number,release=false){
    setPlaying(false)
    const next=Math.min(max,Math.max(0,Math.round(t)))
    if(release||next<pin)setPin(-1)
    state.setTick(next)
  }
  function reveal(a:number){
    if(issued+a>max)return
    setPin(issued)
    setPlaying(false)
    state.setTick(issued+a)
  }
  useEffect(()=>{
    const pause=()=>setPlaying(false)
    document.addEventListener('v22:pause',pause)
    document.addEventListener('visibilitychange',pause)
    return ()=>{
      document.removeEventListener('v22:pause',pause)
      document.removeEventListener('visibilitychange',pause)
    }
  },[])
  useEffect(()=>{
    if(!playing||whole)return
    const start=performance.now(),initial=clockRef.current
    const timer=setInterval(()=>{
      const next=Math.min(max,initial+Math.floor((performance.now()-start)*speed/100))
      if(next!==clockRef.current)writeTick.current(next)
      if(next===max)setPlaying(false)
    },25)
    return ()=>clearInterval(timer)
  },[playing,speed,max,whole])

  const plot=useMemo(()=>{
    const from=whole?0:Math.max(0,cur-180),to=whole?max:Math.max(cur+25,80)
    const layers:Layer[]=[{name:'X đo được sau lọc',color:blue,data:line(idx,d.signals[0],from,seen,0,time.seg,seen),
      symbol:'circle',point:real!=null?[cur,real]:undefined}]
    if(hasForecast){
      const toTick=whole?max:cur+h
      // The export has nulls during warm-up. Also enforce history locally when
      // a supplemental boundary falls inside a nominal 50-sample window.
      const points=line(idx,d.forecast[key],from,toTick,h,time.seg,seen)
      for(const xy of points){
        if(xy[1]==null)continue
        const i=findTick(idx,xy[0]-h)
        if(i<0||time.history[i]<50)xy[1]=null
      }
      const focus=points.find(([x,y])=>x===active.target&&y!=null)
      layers.push({name:modelName(model)+' · +'+sec(h),color:orange,dashed:true,symbol:'diamond',issuedAfter:h,
        data:points,point:focus})
    }
    const {spans,keys}=visibleSpans(d,time.seg,from,seen)
    const marker=issued!==cur&&issued>=from?[issued]:[]
    return <div data-testid="replay-chart" data-last-observed={layers[0].data.at(-1)?.[0]??-1}
      data-last-issued={layers[1]?.data.length?layers[1].data.at(-1)![0]-h:-1}
      data-last-label={spans.reduce((m,s)=>Math.max(m,s.end),-1)}>
      <Plot name="Phát lại gia tốc X" layers={layers} from={from} to={to} now={cur} markers={marker}
        spans={spans} keys={keys} height={218} chartKey={key+mode} table={false}/>
    </div>
  },[d,idx,cur,seen,whole,max,key,hasForecast,real,h,model,time,active.target,issued,mode])

  const reached=d.events.filter(e=>e.start<=seen)
  const previous=[...reached].reverse().find(e=>e.start<cur)
  const jump=(t:number)=>{setMode('step');seek(t,true)}
  const knownGap=gaps(idx,0,seen,time.seg)[0]
  const currentDecision=latest>=0?decision?.[latest]:undefined
  const historicalDecision=decisionAt(originPos)
  const code=d.session.match(/_(\d+)$/)?.[1]
  return <>
    <Panel className="player player22" title="Gia tốc X của điện thoại"
      desc={whole?'Xem lại toàn chuyến, gồm cả số đo và nhãn sau vạch dọc.':'Vạch đen chỉ hiện tại. Hình thoi là dự báo tại đích. Vùng tô là nhãn tham chiếu.'}
      action={<Tabs label="Chế độ xem" choices={['step','whole']} display={m=>m==='whole'?'Xem lại toàn chuyến':'Theo thời gian'} value={whole?'whole':'step'} onChange={m=>{setPlaying(false);setMode(m)}}/>}>
      {plot}
      <div className="scrubber">
        <time data-testid="clock" data-tick={cur}>{clock(cur)}</time>
        <input aria-label="Tua theo thời gian" data-testid="seek" type="range" min={0} max={max} step={1} value={cur}
          aria-valuetext={clock(cur)} onChange={e=>seek(+e.currentTarget.value)}
          style={{background:'linear-gradient(to right, '+blue+' '+100*cur/max+'%, #dce4f0 '+100*cur/max+'%)'}}/>
        <span>{clock(max)}</span>
      </div>
      <div className="play-controls">
        <div className="row">
          <button title="Về đầu" aria-label="Về đầu" className="icon-button" onClick={()=>seek(0,true)}><RotateCcw/></button>
          <button title="Lùi 1 giây" aria-label="Lùi 1 giây" className="icon-button" onClick={()=>seek(cur-10)} disabled={!cur}><SkipBack/></button>
          <button className="play" data-testid="play" aria-label={playing?'Tạm dừng':'Phát'} disabled={whole} onClick={()=>{
            if(cur===max){setPin(-1);state.setTick(0)}
            setPlaying(v=>!v)
          }}>{playing?<Pause fill="currentColor"/>:<Play fill="currentColor"/>}</button>
          <button title="Tiến 1 giây" aria-label="Tiến 1 giây" className="icon-button" onClick={()=>seek(cur+10)} disabled={cur===max}><SkipForward/></button>
          <Select small label="Tốc độ" id="speed" choices={rates} display={v=>String(v).replace('.',',')+'×'} value={speed} onChange={setRate}/>
        </div>
        {state.session.annotated&&<div className="row">
          <button aria-label="Sự kiện trước" className="icon-button" disabled={!previous} onClick={()=>previous&&jump(previous.start)}><ChevronLeft/></button>
          <Select small label="Nhảy đến sự kiện" id="event" choices={[-1,...reached.map((_,i)=>i)]}
            display={i=>i<0?(whole?'Đến sự kiện…':'Sự kiện đã tới…'):('#'+(i+1)+' · '+label(reached[i].label)+' · '+clock(reached[i].start))}
            value={-1} onChange={v=>v>=0&&jump(reached[v].start)}/>
          <button aria-label="Sự kiện sau" title="Đến sự kiện kế tiếp hoặc cuối chuyến" className="icon-button"
            onClick={()=>jump(d.events.find(e=>e.start>cur)?.start??max)}><ChevronRight/></button>
        </div>}
      </div>
      {hasForecast&&<div className="snapshot22" data-testid="selected-pair" data-origin={active.issued} data-target={active.target}>
        <dl aria-label={currentModel+' · dự báo sau '+sec(h)}>
          <div><dt>Phát lúc{pinned?' · đã ghim':''}</dt><dd>{clock(active.issued)}</dd></div>
          <div><dt>Đích · +{sec(h)}</dt><dd>{clock(active.target)}</dd></div>
          <div><dt>Dự báo · m/s²</dt><dd className="fc22">{active.noPrediction||fmt(active.pred,4)}</dd></div>
          <div><dt>Đo được · m/s²</dt><dd>{active.status||fmt(active.measured,4)}</dd></div>
          <div><dt>Sai số tuyệt đối · m/s²</dt><dd>{active.status==='Đang chờ'?'Chờ số đo':fmt(active.error,4)}</dd></div>
        </dl>
        {!whole&&active.pred!=null&&active.target>cur?
          <button type="button" className="primary" onClick={()=>reveal(h)}>Xem thực tế</button>:
          pinned&&issued!==cur&&!whole?<button type="button" className="plain" onClick={()=>seek(issued,true)}><RotateCcw size={16}/>Về lúc phát</button>:null}
      </div>}
      {!state.session.annotated&&<p className="mini-note" data-testid="unlabelled">Chuyến chưa có nhãn. Có thể đối chiếu dự báo với số đo. Chưa thể chấm nhận dạng.</p>}
      {pos<0&&<p className="warning" data-testid="missing">Chưa có mẫu hợp lệ ở mốc này. Tín hiệu đang khởi tạo hoặc bị gián đoạn.</p>}
      <div className="instant22">
        <div>X tại {clock(cur)} · m/s²<b data-testid="actual-now">{fmt(real,4)}</b></div>
        <div>Nhãn tham chiếu<b data-testid="label-now">{label(known)}</b></div>
        <div>Nhận dạng {latest>=0?'· '+clock(idx[latest]):''}<b data-testid="pred-now">{behavior(currentDecision)}</b></div>
        {ids.length>0&&<Select label="Bộ nhận dạng" small value={classifier} choices={decision?ids:[classifier,...ids]}
          display={s=>modelName(s)+(d.pred[s]?'':' · thiếu kết quả')} onChange={v=>{setPlaying(false);state.setClassifier(v)}}/>}
      </div>
      {!decision&&<p className="warning">Chưa có kết quả {modelName(classifier)} cho chuyến này. Chọn một bộ nhận dạng khác để xem.</p>}
    </Panel>

    {hasForecast?<Panel className="predictions22" title={(pinned?'Đã ghim mốc phát ':'Dự báo phát lúc ')+clock(issued)}
      desc={currentModel+' · Mỗi hàng ghép cùng một dự báo với số đo đúng lúc đến đích. Đơn vị m/s².'}
      action={<div className="row">
        <button type="button" className="plain" onClick={()=>setPin(issued===cur&&pinned?-1:cur)}><Pin size={16}/>{pinned&&issued===cur?'Bỏ ghim':'Ghim mốc hiện tại'}</button>
        {pinned&&issued!==cur&&<button type="button" className="plain" onClick={()=>setPin(-1)}>Bỏ ghim</button>}
      </div>}>
      <table className="pairs22" aria-label="Dự báo ở ba mốc">
        <thead><tr><th>Phát lúc</th><th>Đích</th><th>Dự báo</th><th>Đo được</th><th>Sai số tuyệt đối</th><th>Nhãn tại đích</th></tr></thead>
        <tbody>{pairs.map(p=><tr key={p.h} className={p.h===h?'selected22':''} data-testid={'pair-'+p.h} data-origin={p.issued} data-target={p.target}>
          <td data-label="Phát lúc">{clock(p.issued)}</td>
          <td data-label="Đích">{clock(p.target)} <small>+{sec(p.h)}</small></td>
          <td data-label="Dự báo" data-testid={p.h===h?'future-now':'forecast-'+p.h}>{p.noPrediction||fmt(p.pred,4)}</td>
          <td data-label="Đo được" data-testid={'true-'+p.h}>{p.status||fmt(p.measured,4)}</td>
          <td data-label="Sai số tuyệt đối" data-testid={'err-'+p.h} title={p.status==='Đang chờ'?'Chưa tới thời điểm đo':p.status||undefined}>{fmt(p.error,4)}</td>
          <td data-label="Nhãn tại đích">{p.targetLabel==null?'—':label(p.targetLabel)}</td>
        </tr>)}</tbody>
      </table>
      <div className="row proof22">
        {active.error!=null?<p data-testid="worked-error">
          Ở đích {clock(active.target)}, |{fmt(active.pred,7)} − ({fmt(active.measured,7)})| ≈ <b>{fmt(active.error,4)} m/s²</b>. Đây là sai số của một dự báo.
        </p>:<p>{active.status==='Đang chờ'?'Hàng được tô là đích sau '+sec(h)+'. Xem thực tế sẽ đưa đồng hồ đến '+clock(active.target)+'.':
          active.noPrediction==='Thiếu lịch sử'?'Cần 50 mẫu liên tục trong cùng đoạn để mở lần dự báo này.':
          active.status==='Khác đoạn'?'Mốc phát và đích nằm trên hai đoạn khác nhau nên không tính sai số.':
          active.noPrediction==='Cuối chuyến'?'Chuyến kết thúc trước thời điểm đích.':'Chưa đủ dữ liệu để đối chiếu ở đích này.'}</p>}
        {!whole&&cur<issued+20&&issued+20<=max&&pairs[2].pred!=null&&
          <button type="button" className="link" onClick={()=>reveal(20)}>Xem sau 2 giây</button>}
      </div>
      <div className="input22">
        <span>Cửa sổ chung · 50 mẫu <b>{originPos>=0&&time.history[originPos]>=50?clock(idx[originPos-49])+' – '+clock(issued):'Chưa đủ mẫu'}</b></span>
        <span>Nhãn lúc phát <b>{originPos<0?'—':label(d.label[originPos])}</b></span>
        <span>Nhận dạng lúc phát <b>{behavior(decision?.[historicalDecision])}</b></span>
      </div>
      <p className="mini-note">{historyHint(model)}</p>
      <details className="source22" onToggle={e=>{if(e.currentTarget.open)setPlaying(false)}}>
        <summary>Đối chiếu sáu kênh gốc và sau lọc tại {clock(issued)}</summary>
        {originPos<0?<p>Không có mẫu hợp lệ tại mốc này.</p>:<>
          <Table caption="Sáu kênh tại mốc phát" headers={['Kênh','Mẫu gốc gần nhất','Sau lọc','Đơn vị']}
            rows={channels.map((channel,i)=>[channel,fmt(d.raw[i][originPos],5),fmt(d.signals[i][originPos],5),i<3?'m/s²':'rad/s'])}/>
          <p>Trục đo thuộc điện thoại. Gia tốc gồm ảnh hưởng của trọng lực. Mẫu gốc là giá trị gần nhất đã đến. Bộ lọc nhân quả có thể tạo độ trễ.</p>
          {code&&<p>Nguồn <code>acc_{code}_SMC.csv</code> và <code>gyr_{code}_SMC.csv</code>. Mốc phát cách đầu chuyến {fmt(issued/10,1)} giây.</p>}
        </>}
      </details>
      <div className="row foot-actions">
        {knownGap&&<button className="link" onClick={()=>jump(knownGap.start)}>Xem khoảng mất mẫu</button>}
        <Term id="axis">Trục đo</Term><Term id="filter">Lọc tín hiệu</Term><Term id="window">Cửa sổ</Term><Term id="horizon">Mốc đích</Term>
      </div>
    </Panel>:<Blank text={'Chưa có dự báo '+currentModel+' cho chuyến này. Chọn chuyến hoặc mô hình có dữ liệu.'}/>}
    <Note>{(classifier==='ET'||classifier==='ET-hold')&&'Bộ nhận dạng thuộc thí nghiệm thăm dò V2.1. '}
      {state.index.mode==='continuous'?'Cửa sổ nhận dạng dài 2 giây, cập nhật mỗi 0,2 giây. ':state.index.mode==='segment'?'Quyết định chỉ có khi đoạn kết thúc. ':''}
      Đại lượng dự báo là gia tốc X sau lọc. Một điểm âm chưa đủ để kết luận xe đang phanh. Tua về trước mốc ghim sẽ bỏ ghim.
    </Note>
  </>
}
