import { useMemo, useState } from 'react'
import {Term} from './glossary'
import {persist,usePreference} from './prefs'
import {Activity,ArrowUpRight,MonitorPlay,FlaskConical,ListFilter,Play,ScanLine} from 'lucide-react'
import {blue,channels,clock,colors,count,fmt,gray,label,scenario,teal,unique,type Analysis,type AppState,type Detail,type Session} from './data'
import {gaps,line,Plot,type Span,type XY} from './chart'
import {Blank,Controls,DetailView,More,Note,Panel,Select,SessionSelect,Table,Tabs,Title} from './ui'

const total=(sessions:Session[])=>sessions.reduce((a,s)=>a+s.events,0)
export function Overview({state}:{state:AppState}) {
  const {go,index,session}=state
  const {sessions,quality:q}=index
  const tagged=sessions.filter(s=>s.annotated)
  const sample=index.examples.find(e=>e.kind==='brake')?.session
  const forecasts=sessions.filter(s=>s.forecastAvailable??(!index.smoke||sample===s.session))
  const byLabel=[1,2,3].map(l=>tagged.reduce((a,s)=>a+(s.labelCounts?.[l]??0),0))
  const n=total(tagged)
  const signalCount=sessions.reduce((sum,s)=>sum+s.points,0)
  return <>
    <section className="overview-focus">
      <div className="intro-copy">
        <div className="section-tag">Nghiên cứu · Q-Motion V1 · {unique(sessions.map(s=>s.driver)).length} tài xế · 1 xe</div>
        <h1>{state.lab?'Điện thoại ghi lại điều gì khi lái xe?':'Tổng quan'}</h1>
        <p>Cảm biến có giúp nhận ra lúc xe phanh, tăng tốc hay vào cua? Từ 5 giây vừa qua, mô hình dự báo gia tốc sau 1 giây sát đến đâu?</p>
        <div className="row">
          {state.lab&&<button className="primary" data-testid="start-story" onClick={state.story}><MonitorPlay size={19}/>Bản 5 phút</button>}
          <button className="plain" onClick={()=>go('explore')}>Tự khám phá<ArrowUpRight size={16}/></button>
        </div>
        {state.lab&&<div className="row full-show23">
          <button className="link" data-testid="start-brief" onClick={state.brief}>Bản 3 phút</button>
          <button className="link" data-testid="present" onClick={state.present}>Phân tích chi tiết <ArrowUpRight size={16}/></button>
          <button className="link" data-testid="open-study23" onClick={()=>{persist('lab.section','Kết quả V2.3');persist('study.driver','All');persist('study.h',10);persist('study.scope','Mean');go('lab')}}>GRU và XGBoost <ArrowUpRight size={16}/></button>
        </div>}
      </div>
      <div className="intro-plot">
        <div className="g-head"><h2>Gia tốc X của điện thoại</h2><span>{session.driver} · {scenario(session.scenario)}</span></div>
        <DetailView state={state}>{d=><Preview d={d}/>}</DetailView>
        <div className="g-head">
          <span>Chuyến {session.session.split('_').at(-1)} · {clock(session.duration*10,false)}</span>
          <button className="link" data-testid="open-replay" onClick={()=>go('replay')}><Play size={16} fill="currentColor"/>Phát lại chuyến đi</button>
        </div>
      </div>
    </section>
    <div className="scope-pair">
      <section>
        <h2><Activity size={20}/>Dự báo gia tốc</h2>
        <strong>{forecasts.length} chuyến <small>· {fmt(q.validHours,2)} giờ tín hiệu</small></strong>
        <p>{count(signalCount)} mốc sau lọc ở 10 Hz. Mỗi mốc hợp lệ được đối chiếu với số đo sau 0,5, 1 hoặc 2 giây.</p>
        <More onClick={()=>go('forecast')}>Đối chiếu dự báo với thực tế</More>
      </section>
      <section>
        <h2><ScanLine size={20}/>Nhận dạng sự kiện</h2>
        <strong>{tagged.length} chuyến có nhãn <small>· {n} sự kiện</small></strong>
        <p>{fmt(q.labelHours*60,2)} phút có chú thích{index.ext?' trong kịch bản lái gấp. Sau khi loại mốc thiếu lịch sử, còn '+fmt(index.ext.scoredMinutes,3)+' phút để chấm.':'. Chỉ chấm các mốc có nhãn và đủ lịch sử.'}</p>
        <More onClick={()=>go('recognition')}>Xem các sự kiện nhận đúng và bỏ sót</More>
      </section>
    </div>
    <div className="grid-main">
      <Panel title="Vì sao hai bài toán dùng số chuyến khác nhau?" desc={count(sessions.length)+' trong '+q.total+' phiên nguồn có đủ hai cảm biến.'}>
        <p className="body-copy">Có {sessions.length-tagged.length} chuyến thiếu nhãn. Vẫn có thể so dự báo với số đo gia tốc, nhưng chưa có căn cứ để chấm đúng sai cho từng hành vi.</p>
        <div className="pick-row"><SessionSelect state={state}/></div>
        <div className="row"><Term id="label">Nhãn tham chiếu</Term><Term id="split">Chia theo tài xế</Term>
          {state.lab&&<button className="plain" data-testid="open-lab" onClick={()=>{persist('lab.section','Nhận dạng');go('lab')}}><FlaskConical size={17}/>Thí nghiệm</button>}</div>
      </Panel>
      <Panel title="Phân bố sự kiện" desc={count(n)+' sự kiện trong '+tagged.length+' chuyến có nhãn'} className="distribution">
        {n>0?<><div className="stack" role="img" aria-label="Tỷ lệ sự kiện">{byLabel.map((x,i)=><span key={i} style={{backgroundColor:colors[i+1],width:x/n*100+'%'}}/>)}</div>
          <div className="event-list">{byLabel.map((x,i)=><div key={i}><span><i style={{backgroundColor:colors[i+1]}}/>{label(i+1)}</span><b>{count(x)}</b><span>{fmt(x/n*100,1)}%</span></div>)}</div>
          <p className="mini-note">Mỗi đoạn được đếm một lần, dù kéo dài nhiều mốc.</p></>:<Blank text="Chưa tìm thấy sự kiện có nhãn trong các phiên này."/>}
      </Panel>
    </div>
    <Panel title="Dữ liệu cho từng bài toán" desc="Một phiên có thể góp mặt ở cả hai bài toán.">
      <Table caption="Phạm vi dữ liệu" headers={['Bài toán','Tài xế','Phiên','Phút dữ liệu','Sự kiện']}
        rows={[['Dự báo gia tốc',unique(forecasts.map(s=>s.driver)).length,forecasts.length,fmt(forecasts.reduce((a,s)=>a+s.points,0)/600,1),'—'],
        ['Nhận dạng khi có nhãn',unique(tagged.map(s=>s.driver)).length,tagged.length,fmt(q.labelHours*60,1),count(n)]]}/>
      <p className="mini-note">Nguồn công bố 12,9 giờ. Hai cảm biến trùng thời gian {fmt(q.rawHours)} giờ, còn {fmt(q.validHours)} giờ khi đếm mốc hợp lệ sau xử lý. Chưa xác định được nguyên nhân chênh với công bố.</p>
      <details><summary><ListFilter size={16}/>Các phiên bị loại và giới hạn dữ liệu</summary>
        <p>{count(sessions.length-tagged.length)} phiên có tín hiệu nhưng thiếu nhãn dùng được. Những đoạn thiếu nhãn vẫn dùng được để dự báo nếu tín hiệu đủ liên tục. Số phút trên là thời lượng đầu vào sau xử lý, trước khi loại các mốc chưa đủ lịch sử.</p>
        <ul>{q.excluded.map((x,j)=><li key={j}>{typeof x==='string'?x:JSON.stringify(x)}</li>)}</ul>
        {!q.excluded.length&&<p>Danh mục hiện tại không liệt kê phiên bị loại.</p>}
      </details>
    </Panel>
    <SessionTable state={state}/>
  </>
}
function Preview({d}:{d:Detail}) {
  return <Plot name="Gia tốc X trong chuyến đi" height={162}
    layers={[{name:'Sau lọc · 10 Hz',color:blue,fill:true,data:line(d.idx,d.signals[0],undefined,undefined,0,d.seg)}]} spans={gaps(d.idx,undefined,undefined,d.seg)}/>
}
function SessionTable({state}:{state:AppState}){
  const [driver,setDriver]=useState('All'),[status,setStatus]=useState('Tất cả')
  const {index,go}=state
  const sessions=index.sessions.filter(s=>(driver==='All'||s.driver===driver)&&(status==='Tất cả'||s.annotated===(status==='Có nhãn')))
  return <Panel title="Danh sách chuyến đi" desc={sessions.length+' phiên'} action={<div className="row">
    <Select small label="Tài xế" choices={['All',...unique(index.sessions.map(s=>s.driver)).sort()]} display={x=>x==='All'?'Mọi tài xế':x} value={driver} onChange={setDriver}/>
    <Select small label="Chú thích" choices={['Tất cả','Có nhãn','Chưa có nhãn']} value={status} onChange={setStatus}/></div>}>
    {sessions.length?<Table caption="Danh sách phiên" headers={['Phiên','Tài xế','Kịch bản','Thời lượng','Sự kiện','']}
      rows={sessions.map(s=>[s.session,s.driver,scenario(s.scenario),clock(s.duration*10,false),s.annotated?count(s.events):'Chưa có nhãn',
        <More onClick={()=>go('replay',s.session,0)}>Phát lại</More>])}/>:<Blank text="Không có chuyến đi khớp với bộ lọc."/>}
  </Panel>
}
export function Explore({state}:{state:AppState}) {
  const [channel,setChannel]=usePreference('explore.channel',0)
  return <>
    <Title title="Khám phá dữ liệu" desc="Đối chiếu sáu kênh cảm biến trước và sau lọc."
      action={<More onClick={()=>state.go('replay')}>Phát lại phiên này</More>}/>
    <Controls><SessionSelect state={state}/><Select label="Kênh cảm biến" value={channel} choices={[0,1,2,3,4,5]} display={x=>channels[x]} onChange={setChannel}/></Controls>
    <DetailView state={state}>{d=><ExplorePlot key={d.session} d={d} channel={channel}/>}</DetailView>
  </>
}
function ExplorePlot({d,channel}:{d:Detail;channel:number}) {
  const [start,setStart]=usePreference('explore.start.'+d.session,d.idx[0]),[end,setEnd]=usePreference('explore.end.'+d.session,d.idx.at(-1)!)
  const [view,setView]=usePreference('explore.view','Cả hai')
  const first=d.idx[0],last=d.idx.at(-1)!
  const layers=useMemo(()=>[
    {name:'Mẫu gốc gần nhất',color:gray,thin:true,dashed:true,data:line(d.idx,d.raw[channel],start,end,0,d.seg)},
    {name:'Sau lọc',color:blue,data:line(d.idx,d.signals[channel],start,end,0,d.seg)}
  ].filter((l,i)=>view==='Cả hai'||i===(view==='Sau lọc'?1:0)),[d,start,end,channel,view])
  const missing=gaps(d.idx,start,end,d.seg)
  const counts=[0,0,0,0,0]
  const unknown:Span[]=[]
  for(let j=0;j<d.idx.length;j++){
    const t=d.idx[j]
    if(t<start||t>end)continue
    const l=d.label[j]
    counts[l+1]++
    if(l===-1){
      const prev=unknown.at(-1)
      if(prev?.end===t)prev.end=t+1
      else unknown.push({start:t,end:t+1,color:'#8e9fc01e'})
    }
  }
  const spans:Span[]=[...unknown,...d.events.filter(e=>e.start<=end&&e.end>=start).map(e=>({start:Math.max(start,e.start),end:Math.min(end,e.end+1),color:colors[e.label]+'1e'})),...missing]
  return <>
    <Panel title={channels[channel]} desc="Dùng con lăn hoặc kéo hai đầu thanh dưới đồ thị để phóng to." action={<Tabs label="Loại dữ liệu" choices={['Cả hai','Mẫu gốc','Sau lọc']} value={view} onChange={setView}/>}>
      <div className="row range-fields">
        <label>Từ (s)<input aria-label="Từ giây" type="number" min={first/10} max={(end-1)/10} step=".1" value={start/10} onChange={e=>setStart(Math.max(first,Math.min(end-1,Math.round(+e.target.value*10))))}/></label>
        <label>Đến (s)<input aria-label="Đến giây" type="number" min={(start+1)/10} max={last/10} step=".1" value={end/10} onChange={e=>setEnd(Math.min(last,Math.max(start+1,Math.round(+e.target.value*10))))}/></label>
        <button className="plain" onClick={()=>{setStart(first);setEnd(last);setView('Cả hai')}}>Đặt lại</button>
      </div>
      <Plot name="Tín hiệu gốc và sau lọc" layers={layers} from={start} to={end} height={340} unit={channel<3?'m/s²':'rad/s'} zoom spans={spans}/>
      <div className="legend tags">{[1,2,3].map(l=><span key={l}><i style={{borderColor:colors[l]}}/>{label(l)}</span>)}<span>Mất mẫu hoặc đổi đoạn · {missing.length}</span></div>
      <p className="mini-note">Trong khoảng đã chọn có {count(counts.reduce((a,b)=>a+b,0))} mốc. Nền trắng là {count(counts[1])} mốc nền, vùng xanh xám là {count(counts[0])} mốc chưa rõ nhãn. Đường liền biểu diễn tín hiệu sau lọc, nét đứt biểu diễn mẫu gốc.</p>
      <div className="row"><Term id="axis">Trục đo</Term><Term id="filter">Lọc tín hiệu</Term><Term id="hz">Vì sao dùng 10 Hz?</Term><Term id="label">Cách gán nhãn</Term></div>
      {!d.events.length&&<p className="mini-note">Phiên này không có khoảng sự kiện để đối chiếu.</p>}
    </Panel>
    <Note>Tại mỗi mốc 0,1 giây, đường xám hiển thị mẫu gốc gần nhất đã đến. Đường xanh đi qua bộ lọc thông thấp nhân quả nên có độ trễ. Trục đo thuộc điện thoại, gia tốc gồm cả ảnh hưởng của trọng lực.</Note>
  </>
}
function arr(values:number[],offset=0):XY[]{return values.map((v,i)=>[i+offset,v])}
const pv=(p:number|null,kpss=false)=>p==null?'—':kpss&&p>=0.1?'≥ 0,10':kpss&&p<=0.01?'≤ 0,01':p<0.0001?'< 0,0001':fmt(p,4)
export function SeriesAnalysis({state}:{state:AppState}){
  const rows=state.index.analysis
  const [i,setI]=usePreference('analysis.item',0)
  const a:Analysis|undefined=rows[i]
  return <>
    <Title title="Phân tích chuỗi" desc="Khảo sát từng đoạn liên tục trong tập huấn luyện."/>
    {!a?<Blank text="Lần chạy này chưa có đoạn phân tích."/>:<>
      <Controls><Select label="Đoạn huấn luyện" wide choices={rows.map((_,j)=>j)} display={j=>{const b=rows[j];return 'Lượt '+b.fold+' · '+b.driver+' · '+b.session+' · '+clock(b.start,false)+' – '+clock(b.end,false)}} value={i} onChange={setI}/></Controls>
      <Panel title="Tín hiệu có giữ nguyên mức trung bình?" desc="Cửa sổ trượt 10 giây. Mỗi vạch cam là một điểm thay đổi do PELT gợi ý.">
        <Plot name="Trung bình và độ lệch chuẩn trượt" layers={[{name:'Trung bình',color:blue,data:a.rolling_idx.map((t,j)=>[t,a.mean[j]])},{name:'Độ lệch chuẩn',dashed:true,color:teal,data:a.rolling_idx.map((t,j)=>[t,a.std[j]])}]} zoom markers={a.changes} height={230}/>
        <p className="mini-note">Đọc tại {clock(a.rolling_idx[0])}. Trung bình là {fmt(a.mean[0],4)} m/s², độ lệch chuẩn là {fmt(a.std[0],4)} m/s². Mức dao động thấp chưa đủ để kết luận xe dừng.</p>
        <div className="row"><Term id="rolling">Cửa sổ 10 giây</Term><Term id="pelt">Điểm thay đổi PELT</Term></div>
        <p className="mini-note">PELT tìm thay đổi trên trung bình từng giây. Với mức phạt 1, 3 và 6 lần logarit số giây, thuật toán tìm được lần lượt {a.pelt_1}, {a.pelt_3} và {a.pelt_6} mốc. Đồ thị dùng mức 3. Các mốc này chỉ dùng để diễn giải sau khi ghi.</p>
      </Panel>
      <Panel title="Sau khi lấy sai phân, chuỗi có dừng hơn không?" desc="So sánh p với mức ý nghĩa 0,05.">
        <Table headers={['Dữ liệu','ADF · p','KPSS · p']} rows={[['Sau lọc',pv(a.adf),pv(a.kpss,true)],['Sai phân bậc 1',pv(a.adf_diff),pv(a.kpss_diff,true)]]} caption="Kiểm định tính dừng"/>
        <p className="body-copy">{a.interpretation}</p>
        <div className="row"><Term id="adf">ADF</Term><Term id="kpss">KPSS</Term><Term id="difference">Sai phân</Term><Term id="stationarity">Tính dừng</Term></div>
        <p className="mini-note">p nhỏ ở ADF là bằng chứng bác bỏ nghiệm đơn vị. p nhỏ ở KPSS là bằng chứng bác bỏ tính dừng quanh mức cố định. Hai kiểm định có thể cho tín hiệu trái chiều.</p>
      </Panel>
      <div className="pairs">
        <Panel title="Tín hiệu phụ thuộc quá khứ bao lâu?" desc="ACF đo tương quan ở từng độ trễ. PACF loại phần giải thích được bằng các độ trễ ngắn hơn.">
          <Plot name="ACF và PACF" unit="Hệ số" x="lag" layers={[{name:'ACF',color:blue,data:arr(a.acf),bar:true},{name:'PACF',color:teal,data:arr(a.pacf),bar:true}]}/>
          <p className="mini-note">Ở trễ 0,1 giây, ACF là {fmt(a.acf[1],3)}. Lọc cũng có thể làm các điểm gần nhau giống hơn. Chưa thể suy ra dự báo xa sẽ tốt.</p>
          <div className="row"><Term id="acf">ACF</Term><Term id="pacf">PACF</Term></div>
        </Panel>
        <Panel title="Năng lượng tập trung ở tần số nào?" desc="Phổ Welch của gia tốc X. Đường dọc đánh dấu ngưỡng lọc 3 Hz.">
          <Plot name="Mật độ phổ công suất" unit="(m/s²)²/Hz" x="frequency" log markers={[3]} layers={[{name:'Welch',color:blue,data:a.freq.map((v,j)=>[v,a.psd[j]>0?a.psd[j]:null])}]}/>
          <p className="mini-note">Đỉnh phổ ngoài tần số 0 nằm gần {fmt(a.dominant_hz,3)} Hz. Đỉnh này chưa cho biết số lần phanh.</p><Term id="psd">Phổ Welch</Term>
        </Panel>
      </div>
      <Panel title="Hai cảm biến thay đổi cùng nhau ở độ trễ nào?" desc="Tương quan chéo giúp khảo sát quan hệ giữa hai tín hiệu. Chưa thể suy ra quan hệ nhân quả.">
        <Plot name="Tương quan chéo" unit="Hệ số" x="lag" layers={[{name:'Gia tốc X và vận tốc góc Z',color:teal,data:arr(a.ccf,-Math.floor(a.ccf.length/2)),bar:true}]}/>
      <p className="mini-note">Tại trễ 0 giây, hệ số là {fmt(a.ccf[Math.floor(a.ccf.length/2)],3)}. Trễ dương xét chuyển động xoay muộn hơn gia tốc.</p><Term id="ccf">Tương quan chéo</Term>
      </Panel>
    </>}
  </>
}
