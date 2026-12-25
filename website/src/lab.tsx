import {persist,usePreference} from './prefs'
import {Term} from './glossary'
import {ArrowRight,ChevronLeft,ChevronRight} from 'lucide-react'
import {Chart,axis,chartBase} from './chart'
import {blue,clock,count,fmt,label,pct,unique,type AppState} from './data'
import {models,type Lab,type Model,type EventRow,type Score} from './experiment'
import {Controls,Note,Panel,Select,Stats,Table,Tabs,Title} from './ui'
import {Study23} from './Study23'
import {ErrorCases} from './ErrorCases'
import {ForecastIntervals} from './intervals'

const names:Record<Model,string>={RF:'Random Forest',LR:'Logistic Regression',ET:'Extra Trees','ET-hold':'Extra Trees giữ trạng thái'}
const delta=(v:number,places=4)=>(v>0?'+':'')+fmt(v,places)
const avg=(r:Score[])=>r.reduce((sum,v)=>sum+v.f1,0)/r.length
const offset=(v:number|null,places=2)=>v==null?'—':v===0?'Đúng lúc':(v<0?'Sớm ':'Trễ ')+fmt(Math.abs(v),places)+' s'
const sections=['Nhận dạng','Dải dự báo','Kết quả V2.3']
const outcomes=['Tất cả kết quả','Đã ghép','Bỏ sót','Khác đối chứng']

// Switching cohorts invalidates the selected event's position. A return from
// Replay or a reload, in contrast, should preserve the saved event and filters.
function resetEvent(){
  persist('lab.kind',0)
  persist('lab.filter',outcomes[0])
  persist('lab.event',-1)
}

export function Experiments({state}:{state:AppState}){
  const [section,setSection]=usePreference('lab.section',sections[0])
  const [driver,setDriver]=usePreference('lab.driver','All')
  const [model,setModel]=usePreference<Model>('lab.model','ET-hold')
  const [reference,setReference]=usePreference<Model>('lab.baseline','RF')
  const others=models.filter(m=>m!==model)
  const baseline=others.includes(reference)?reference:others[0]
  const {lab}=state
  if(!lab)return null
  const drivers=unique(lab.bands.map(b=>b.driver)).sort()
  const available=models.includes(model)&&(driver==='All'||drivers.includes(driver))
  return <>
    <Title title="Thí nghiệm" desc="Kết quả thăm dò trên 5 tài xế đã dùng để đánh giá các mô hình ban đầu."
      action={<Tabs label="Bài toán thử nghiệm" value={section} choices={sections} onChange={setSection}/>}/>
    {section===sections[0]?<>
      <Controls>
        <Select id="lab-driver" label="Tài xế" choices={['All',...drivers]} value={driver} onChange={v=>{resetEvent();setDriver(v)}} display={d=>d==='All'?'Tất cả tài xế':d}/>
        <Select id="lab-model" label="Bộ nhận dạng" choices={[...models]} value={model} display={m=>names[m]+' ('+m+')'} onChange={v=>{resetEvent();setModel(v)}}/>
        <Select id="lab-baseline" label="Đối chứng" choices={others} value={baseline} onChange={v=>{resetEvent();setReference(v)}}/>
        <p className="lab-explain">{model==='ET-hold'?'ET-hold duy trì nhãn khi điểm dự đoán giảm, chỉ dùng thông tin đã quan sát.':
          model==='ET'?'ET dùng cùng đặc trưng với ET-hold và quyết định độc lập ở mỗi cửa sổ.':
          'Mô hình gốc từ '+lab.base_run+'. Cả bốn mô hình được đánh giá trên cùng các sự kiện.'}</p>
      </Controls>
      {available?<Detection state={state} lab={lab} model={model} baseline={baseline} driver={driver} drivers={drivers}/>:
        <Note>Chưa có kết quả theo lựa chọn đã lưu. Hãy chọn lại mô hình và tài xế.</Note>}
    </>:section===sections[2]?<Study23 state={state} lab={lab}/>:<ForecastIntervals state={state} lab={lab} drivers={drivers}/>}
  </>
}

function Detection({state,lab,model,baseline,driver,drivers}:{state:AppState;lab:Lab;model:Model;baseline:Model;driver:string;drivers:string[]}){
  const score=(m:Model,d=driver)=>lab.scores.find(r=>r.model===m&&r.driver===d)!
  const staged=score(model),base=score(baseline),all=driver==='All'
  const rows=state.index.recognition.find(r=>r.driver===driver&&r.model===model)
  const hours=rows?.covered_hours
  const reference=staged.detected+staged.missed
  const alarms=staged.detected+staged.false_alarms
  const change=(n:number)=>n===0?'giữ nguyên':n<0?'giảm '+count(-n):'tăng '+count(n)
  const primary=(m:Model)=>all?avg(drivers.map(d=>score(m,d))):score(m).f1
  const diff=primary(model)-primary(baseline)
  const scope=all?'Gộp sự kiện':driver
  const categories=all?drivers:staged.by_class.map(r=>label(r.label))
  const series=([model,baseline] as const).map((m,i)=>({
    type:'bar',name:m,barMaxWidth:32,barGap:'8%',
    data:all?drivers.map(d=>score(m,d).f1):staged.by_class.map(r=>score(m).by_class.find(t=>t.label===r.label)?.f1),
    itemStyle:{color:i?'#8cabc7':blue,borderRadius:[4,4,0,0]}
  }))
  const option={...chartBase,tooltip:{...chartBase.tooltip,valueFormatter:(v:number)=>fmt(v,4)},
    xAxis:{...axis,type:'category',data:categories,splitLine:{show:false},axisLabel:{...axis.axisLabel,interval:0}},
    yAxis:{...axis,type:'value',min:0,max:1,splitNumber:4,axisLabel:{...axis.axisLabel,formatter:(v:number)=>fmt(v,2)}},series}
  return <>
    <Stats items={[
      ['Macro-F1 · '+(all?'TB tài xế':driver),<span data-testid="lab-f1">{fmt(primary(model),4)}</span>,<span className={diff>0?'good':diff<0?'bad':''}>{delta(diff)} so với {baseline}</span>],
      ['Nhận đúng · '+model,count(staged.detected)+' / '+count(staged.detected+staged.missed),count(staged.missed)+' sự kiện bỏ sót'],
      ['Báo nhầm / giờ chấm',fmt(staged.false_per_hour),baseline+' · '+fmt(base.false_per_hour)],
      ['Thời điểm báo · trung vị',offset(staged.delay),baseline+' · '+offset(base.delay)]
    ]}/>
    <div className="insight22" data-testid="lab-tradeoff" aria-live="polite">
      <strong>{model} so với {baseline}</strong> · {scope}. Số sự kiện ghép đúng {change(staged.detected-base.detected)}.
      {' '}Số lần báo nhầm {change(staged.false_alarms-base.false_alarms)}{hours!=null?' trên '+fmt(60*hours,3)+' phút được chấm':''}.
      <div><Term id="recall">Recall</Term> · {count(staged.detected)} / {count(reference)} sự kiện{reference?' = '+fmt(100*staged.detected/reference)+'%':''}.
        {' '}<Term id="precision">Precision</Term> · {count(staged.detected)} / {count(alarms)} lần báo{alarms?' = '+fmt(100*staged.detected/alarms)+'%':''}.</div>
      {all&&<span>Hai tỷ lệ này tính gộp. <Term id="macro-f1">Macro-F1</Term> gộp là {fmt(staged.f1,4)}. Điểm trên cùng cho mỗi người trọng số ngang nhau.</span>}
    </div>
    <div className="pairs lab-pairs">
      <Panel title={all?'Macro-F1 sự kiện theo tài xế':'F1 sự kiện theo lớp · '+driver}
        desc={all?'Mỗi tài xế có cùng trọng số trong điểm trung bình.':'Mỗi cột so sánh số sự kiện nhận đúng với số báo nhầm và bỏ sót.'}>
        <div className="legend">{series.map(s=><span key={s.name}><i style={{borderColor:s.itemStyle.color}}/>{s.name}</span>)}</div>
        <Chart name="Đối chiếu F1 sự kiện" option={option} height={205}/>
        <details><summary>Đọc số trên từng cặp cột</summary>
          <Table caption="Số liệu cột F1 sự kiện" headers={[all?'Tài xế':'Lớp',model,baseline]}
            rows={categories.map((name,i)=>[name,...series.map(s=>fmt(s.data[i],4))])}/>
        </details>
      </Panel>
      <Panel title={'Sự kiện theo lớp · '+model} desc={scope+' · Số sự kiện tham chiếu bằng số ghép đúng cộng số bỏ sót.'}>
        <Table caption="So sánh từng lớp sự kiện" headers={['Lớp','Nhãn','Đúng','Bỏ sót','Báo nhầm','F1']}
          rows={staged.by_class.map(c=>[label(c.label),count(c.support),count(c.tp),count(c.fn),count(c.fp),<b>{fmt(c.f1,3)}</b>])}/>
        <p className="mini-note">Ghép một lần cho hai đoạn cùng lớp, cùng chuyến và cùng phần có nhãn khi
          {' '}<Term id="iou">độ trùng thời gian (IoU)</Term> đạt ít nhất 30%.</p>
      </Panel>
    </div>
    {model==='ET-hold'&&<ErrorCases state={state} driver={driver}/>}
    <Panel title={'So sánh bốn bộ nhận dạng · '+(all?'Tất cả tài xế':driver)}
      desc={all?'Macro-F1 gộp tính trên toàn bộ sự kiện. Số lần nhận đúng, báo nhầm và độ trễ cũng được gộp.':'Thời điểm báo được so với lúc sự kiện thực tế bắt đầu.'}>
      <Table caption="Chỉ số bốn mô hình" headers={['Mô hình',...(all?['F1 · TB tài xế']:[]),'F1 · '+scope,'Đúng','Bỏ sót','Báo nhầm','Báo nhầm / giờ','Báo trung vị']}
        rows={models.map(m=>{
          const v=score(m)
          return [<span className={m===model?'lab-active':''}>{names[m]} · {m}</span>,...(all?[<b>{fmt(primary(m),4)}</b>]:[]),fmt(v.f1,4),count(v.detected),count(v.missed),count(v.false_alarms),fmt(v.false_per_hour),offset(v.delay)]
        })}/>
      <p className="mini-note">RF và LR là hai mô hình gốc của {lab.base_run}. Cả ET và ET-hold dùng Extra Trees với đặc trưng trên các khoảng 0,4 giây, 1 giây và 2 giây. Điểm F1 ở đây tính trên sự kiện. Các quyết định theo cửa sổ có thể khác.</p>
      {lab.sensitivity&&all&&<details><summary>Độ nhạy · Điểm thay đổi thế nào khi tăng ngưỡng IoU?</summary>
        <Table caption="Độ nhạy theo ngưỡng IoU" headers={['Mô hình','IoU ≥ 10%','IoU ≥ 30% · chính','IoU ≥ 50%']}
          rows={models.map(m=>[m,...['0.1','0.3','0.5'].map(t=>fmt(lab.sensitivity?.[m]?.[t],4))])}/>
        <p>Giữ nguyên dự đoán, chỉ thay điều kiện ghép. Với {model}, Macro-F1 trung bình theo người ở 10%, 30% và 50% lần lượt là
          {' '}{['0.1','0.3','0.5'].map(t=>fmt(lab.sensitivity?.[model]?.[t],4)).join(' · ')}. Mốc chính đã định trước là 30%.</p>
      </details>}
    </Panel>
    <SharedThreshold state={state}/>
    <EventInspector key={driver+model+baseline} state={state} model={model} baseline={baseline}
      events={lab.events.filter(e=>all||e.driver===driver)}/>
    <Note>Cả năm tài xế dùng chung một xe. Cần kiểm chứng trên dữ liệu độc lập trước khi kết luận mô hình nào sẽ hoạt động tốt hơn trên chuyến mới.</Note>
  </>
}

function SharedThreshold({state}:{state:AppState}){
  const rows=state.index.ext?.shared
  if(!rows?.length)return null
  const mean=(key:'et'|'hold')=>rows.reduce((sum,r)=>sum+r[key],0)/rows.length
  const better=rows.filter(r=>r.hold>r.et).length
  return <Panel title="Giữ cùng ngưỡng phát thì kết quả ra sao?"
    desc="Đối chiếu riêng ET và ET-hold trên tập xác thực của mọi lượt. Bảng này giữ nguyên khi đổi bộ lọc kiểm thử.">
    <p className="body-copy" data-testid="shared-validation">Với cùng ngưỡng của ET ở mỗi lượt, Macro-F1 sự kiện trung bình của ET là
      {' '}<strong>{fmt(mean('et'),4)}</strong>, của ET-hold là <strong>{fmt(mean('hold'),4)}</strong>.
      {' '}Giữ trạng thái cho điểm cao hơn ở {better}/{rows.length} lượt. Khi kiểm thử, hai cách phát được chọn ngưỡng riêng nên chưa thể quy toàn bộ chênh lệch cho việc giữ trạng thái.</p>
    <details><summary>Xem điểm xác thực tại từng ngưỡng phát</summary>
      <Table caption="Điểm xác thực cùng ngưỡng" headers={['Lượt','Ngưỡng phát','ET','ET-hold','Chênh lệch']}
        rows={rows.map(r=>[r.fold,fmt(r.threshold),fmt(r.et,4),fmt(r.hold,4),delta(r.hold-r.et)])}/>
      <p>Ngưỡng phát quyết định lúc báo một lớp. IoU là điều kiện ghép đoạn sau khi đã có kết quả.</p>
    </details>
  </Panel>
}

function EventInspector({state,model,baseline,events}:{state:AppState;model:Model;baseline:Model;events:EventRow[]}){
  const [kind,setKind]=usePreference('lab.kind',0)
  const [filter,setFilter]=usePreference('lab.filter',outcomes[0])
  const [position,setChosen]=usePreference('lab.event',-1)
  const refs=events.filter(e=>(!kind||e.label===kind)&&(
    filter===outcomes[0]||filter===outcomes[1]&&!!e.matches[model]||filter===outcomes[2]&&!e.matches[model]||
    filter===outcomes[3]&&!!e.matches[model]!==!!e.matches[baseline]))
  const chosen=refs[position]?position:Math.max(0,refs.findIndex(e=>e.matches[model]&&!e.matches[baseline]))
  const event=refs[chosen]
  return <Panel title="Đối chiếu từng sự kiện" desc={'Xem lại · Lọc theo kết quả của '+model+'. Hai mô hình khác nhau khi chỉ một bên ghép được sự kiện tham chiếu.'}
    action={<div className="row">
      <Select small label="Loại sự kiện" choices={[0,1,2,3]} value={kind} display={v=>v?label(v):'Tất cả lớp'} onChange={v=>{setChosen(0);setKind(v)}}/>
      <Select small label="Kết quả ghép" choices={outcomes} value={filter} onChange={v=>{setChosen(0);setFilter(v)}}/>
    </div>}>
    {event?<>
      <div className="row event-choose">
        <Select small wide label="Sự kiện tham chiếu" id="lab-event" choices={refs.map((_,i)=>i)} value={chosen} onChange={setChosen}
          display={i=>[label(refs[i].label),refs[i].driver,refs[i].session,clock(refs[i].start)].join(' · ')}/>
        <button className="icon-button" disabled={!chosen} aria-label="Sự kiện trước" onClick={()=>setChosen(chosen-1)}><ChevronLeft/></button>
        <span aria-live="polite">{chosen+1} / {refs.length}</span>
        <button className="icon-button" disabled={chosen+1===refs.length} aria-label="Sự kiện sau" onClick={()=>setChosen(chosen+1)}><ChevronRight/></button>
      </div>
      <EventTimeline event={event} model={model} baseline={baseline} state={state}/>
      <div className="row event-cta">
        <p>Phát lại từ đầu đoạn tham chiếu để xem quyết định của {model} mỗi 0,2 giây.</p>
        <button className="plain" data-testid="event-replay" onClick={()=>state.go('replay',event.session,event.start,model)}>Phát lại với {model}<ArrowRight size={16}/></button>
      </div>
    </>:<p className="mini-note" role="status">Không có sự kiện khớp bộ lọc này.</p>}
  </Panel>
}

// The supplement stores exactly one unpaired RF call, in seconds. Only attach it
// when both the reference and the independently matched ET-hold spans agree.
function shortCall(state:AppState,event:EventRow){
  const ext=state.index.ext, held=event.matches['ET-hold']
  if(!ext||ext.base_run!==state.index.run_id||ext.run_id!==state.lab?.run_id||
    event.driver!=='D1'||event.session!=='20240730_Aggressive_ami_db_2_46680'||
    event.label!==2||event.start!==1504||event.matches.RF!==null||!held)return
  const spans=ext.intervals.map(([a,b,iou])=>({start:Math.round(a*10),end:Math.round(b*10),iou}))
  const [ref,rf,hold]=spans
  if(!ref||!rf||!hold||ref.start!==event.start||ref.end!==event.end||
    hold.start!==held.start||hold.end!==held.end||Math.abs(hold.iou-held.iou)>1e-9||
    !Number.isFinite(rf.iou)||rf.start>=rf.end)return
  const overlap=Math.min(ref.end,rf.end)-Math.max(ref.start,rf.start)
  const union=Math.max(ref.end,rf.end)-Math.min(ref.start,rf.start)
  if(overlap<=0||!Number.isFinite(overlap)||overlap*10>=union*3||Math.abs(overlap/union-rf.iou)>1e-9)return
  return {...rf,overlap,union}
}

function EventTimeline({event,model,baseline,state}:{event:EventRow;model:Model;baseline:Model;state:AppState}){
  const short=model==='RF'||baseline==='RF'?shortCall(state,event):undefined
  const rows=[{title:'Tham chiếu',span:event,match:null,miss:false},...[model,baseline].map(title=>{
    const match=event.matches[title]
    const extra=title==='RF'?short:undefined
    return {title,span:match??extra,match,miss:!!extra}
  })]
  const left=Math.min(...rows.map(r=>r.span?.start??event.start))-2
  const width=Math.max(...rows.map(r=>r.span?.end??event.end))+2-left
  return <div className="event-timeline" data-testid="lab-timeline" data-event-start={event.start}>
    {rows.map(({title,span,match,miss})=><div key={title}>
      <b>{title}</b><span>{span?clock(span.start)+' – '+clock(span.end):'Bỏ sót'}</span>
      <div className="event-lane">{span&&<i className={miss?'short-call22':''} style={{marginLeft:(span.start-left)*100/width+'%',width:(span.end-span.start)*100/width+'%'}}/>}</div>
      <span>{miss&&short?'IoU '+pct(short.iou)+' · Bỏ sót':match?'IoU '+pct(match.iou)+' · '+offset(match.delay,1):span?label(event.label):'Không có đoạn ghép'}</span>
    </div>)}
    <p className="mini-note">{short?
      <>Đoạn nét đứt là lần RF báo phanh. Phần giao dài {fmt(short.overlap/10,1)} giây trên phần hợp {fmt(short.union/10,1)} giây.
        {' '}IoU {pct(short.iou)} thấp hơn ngưỡng 30%. Đoạn tham chiếu bị tính bỏ sót và đoạn RF được tính là một báo nhầm.</>:
      rows.some(r=>!r.span)?
        'Hàng trống nghĩa là không có đoạn được ghép. Mô hình có thể đã báo quá ngắn, sai lớp hoặc lệch thời điểm. Cần xem lại từng quyết định để phân biệt.':
        'Cả hai mô hình đều ghép được sự kiện. So sánh độ trùng IoU và lúc báo so với thời điểm bắt đầu trong nhãn tham chiếu.'}</p>
  </div>
}
