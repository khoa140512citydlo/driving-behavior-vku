import {useMemo, useState} from 'react'
import {ArrowRight, CheckCircle2, CircleAlert, Play} from 'lucide-react'
import {Bars,Plot,gaps,line} from './chart'
import {bandKey,targetPairs} from './experiment'
import {behavior,blue,clock,count,fmt,historyHint,label,modelName,orange,pct,readKey,scenario,sec,unique,
  type AppState,type Detail,type ForecastRow,type N,type RecognitionRow} from './data'
import {Blank,Controls,DetailView,ForecastControls,More,Note,Panel,Select,SessionSelect,Stats,Table,Tabs,Title} from './ui'
import {Term} from './glossary'
import {usePreference} from './prefs'
import './results22.css'
import {ErrorCases} from './ErrorCases'

const sum=(arr:number[])=>arr.reduce((a,b)=>a+b,0)
const avg=(arr:N[])=>arr.length&&arr.every((v):v is number=>v!=null)?sum(arr)/arr.length:null
const sd=(arr:N[],m:N)=>m!=null&&arr.length>1?Math.sqrt(sum(arr.map(x=>(x!-m)**2))/(arr.length-1)):null
const driverName=(v:string)=>v==='Mean'?'Mỗi tài xế':v==='All'?'Gộp mốc':v
const modelTitle=(name:string)=>name==='Persistence'?'Giữ nguyên':modelName(name)
const part=(a:number,b:number)=>count(a)+' / '+count(b)
const rate=(a:number,b:number)=>b?fmt(100*a/b,2)+'%':'—'
const views=['Cửa sổ','Sự kiện']

export function Recognition({state}:{state:AppState}){
  const {index,classifier:model,setClassifier}=state
  const data=index.recognition
  const models=unique(data.map(r=>r.model))
  const drivers=unique(data.filter(r=>r.model===model&&r.cm).map(r=>r.driver))
  const [driver,setDriver]=usePreference('recognition.driver','All')
  const [unit,setUnit]=usePreference('recognition.unit','Cửa sổ')
  const active=data.find(r=>r.model===model&&r.driver===driver)
  const events=index.mode==='continuous'&&unit==='Sự kiện'
  const scope=driver==='All'?'Gộp tất cả tài xế':driver
  const people=data.filter(r=>r.model===model&&!['All','Mean'].includes(r.driver)&&sum(r.cm.flat())>0)
  const personF1=avg(people.map(r=>r.event_f1??null))
  const pooled=driver==='All'&&people.length>1
  return <>
    <Title title="Nhận dạng sự kiện"
      desc={events?'Một lần phanh có được phát hiện đủ lâu để ghép với nhãn tham chiếu?':'Mô hình nhận đúng bao nhiêu lần ở cuối mỗi cửa sổ?'}
      action={index.mode==='continuous'&&<Tabs label="Đơn vị đánh giá" choices={views} value={unit} onChange={setUnit}/>}/>
    <Controls>
      <Select label="Bộ nhận dạng" choices={models} value={model} display={modelName} onChange={setClassifier}/>
      <Select label="Tài xế" choices={drivers} value={driver} display={d=>d==='All'?'Tất cả tài xế':d} onChange={setDriver}/>
      <p className="lab-explain">{model.startsWith('ET')?'Thăm dò V2.1 · '+state.lab?.run_id:'Kết quả gốc · '+index.run_id} · {scope}.
        {' '}Chỉ chấm trong vùng có nhãn hợp lệ.</p>
    </Controls>
    {!active||!active.cm.length?<Blank text="Chưa đủ dữ liệu cho bộ lọc này. Hãy chọn lại bộ nhận dạng và tài xế."/>:<>
      {events?<EventScores state={state} row={active} mean={pooled?personF1:null}/>:<WindowScores state={state} row={active}/>}
      {events&&model==='ET-hold'&&state.lab&&<ErrorCases state={state} driver={driver}/>}
      {pooled&&<Panel title="Mỗi tài xế ảnh hưởng đến điểm số thế nào?"
        desc="Gộp kết quả làm người có nhiều mẫu đóng góp nhiều hơn. Dòng cuối tính điểm từng người rồi lấy trung bình đều.">
        <Table caption="Nhận dạng theo tài xế" headers={['Tài xế','Cửa sổ','Accuracy · cửa sổ','Macro-F1 · cửa sổ','Macro-F1 · sự kiện']}
          rows={[...people.map(r=>[r.driver,count(sum(r.cm.flat())),pct(r.accuracy),fmt(r.macro_f1,4),fmt(r.event_f1,4)]),
            [<b>TB tài xế</b>,'—',pct(avg(people.map(r=>r.accuracy))),fmt(avg(people.map(r=>r.macro_f1)),4),fmt(personF1,4)]]}/>
      </Panel>}
      <Panel title={'So sánh theo '+(events?'sự kiện':'cửa sổ')} desc={scope+' · '+(events?'Mỗi sự kiện chỉ được ghép một lần.':'Đọc Accuracy cùng Macro-F1 khi các lớp có số mẫu rất khác nhau.')}>
        <Table caption="So sánh nhận dạng" headers={events?
          ['Mô hình','Ghép đúng','Bỏ sót','Báo nhầm','Báo nhầm / giờ chấm','Macro-F1 · sự kiện']:
          ['Mô hình','Số cửa sổ','Accuracy','Macro-F1 · cửa sổ']}
          rows={data.filter(r=>r.driver===driver).map(r=>[
            <span className={r.model===model?'lab-active':''}>{modelName(r.model)}</span>,
            ...(events?[count(r.detected),count(r.missed),count(r.false_alarms),fmt(r.false_per_hour),fmt(r.event_f1,4)]:
              [count(sum(r.cm.flat())),pct(r.accuracy),fmt(r.macro_f1,4)])])}/>
      </Panel>
    </>}
  </>
}

function WindowScores({state,row}:{state:AppState;row:RecognitionRow}){
  const {cm,model,driver}=row
  const {index,go}=state
  const max=Math.max(...cm.flat(),1)
  const classes=cm.map((_,i)=>i+(cm.length===3?1:0))
  const n=sum(cm.flat()),correct=sum(cm.map((r,i)=>r[i]))
  const examples=index.examples.filter(e=>e.model===model&&(driver==='All'||index.sessions.find(s=>s.session===e.session)?.driver===driver))
  const refs=['brake','missed','error','correct'].map(k=>examples.find(e=>e.kind===k)).filter(e=>!!e)
    .filter((e,i,arr)=>arr.findIndex(v=>v.session===e.session&&v.idx===e.idx)===i)
  const background=classes[0]===0?sum(cm[0]):0
  return <>
    <div className="metric-block22" data-testid="window-scope">
      <Stats items={[
        ['Accuracy · cửa sổ',pct(row.accuracy),part(correct,n)+' cửa sổ đúng'],
        ['Macro-F1 · cửa sổ',fmt(row.macro_f1,4),'Trung bình theo lớp có mẫu'],
        ['Tỷ lệ nền',rate(background,n),part(background,n)+' cửa sổ'],
        ['Sự kiện bỏ sót',count(row.missed),'Xem cách ghép ở thẻ Sự kiện']
      ]}/>
      <p className="insight22"><Term id="window">Cửa sổ</Term> dài 2 giây, dịch 0,2 giây. Chấm nhãn ở cuối cửa sổ.
        {' '}Riêng lớp nền đã chiếm <strong>{part(background,n)}</strong> cửa sổ. Vì vậy <Term id="accuracy">Accuracy</Term> cao vẫn có thể đi kèm nhiều lần bỏ sót.</p>
    </div>
    <div className="pairs">
      <Panel title="Ma trận nhầm lẫn" desc="Đọc theo hàng nhãn tham chiếu và cột dự đoán. Chọn ô có số mẫu để phát lại đúng một ví dụ.">
        <div className="scroll"><table className="matrix" aria-label="Ma trận nhầm lẫn">
          <thead><tr><th>Thật ↓</th>{classes.map(l=><th key={l}>{label(l)}</th>)}</tr></thead>
          <tbody>{cm.map((r,i)=><tr key={i}><th>{label(classes[i])}</th>{r.map((v,j)=>{
            const e=examples.find(e=>e.kind==='confusion'&&e.y===classes[i]&&e.pred===classes[j])
            const strength=Math.sqrt(v/max)
            const strong=strength>=.56
            return <td key={j}><button disabled={!e||!v} aria-label={label(classes[i])+' đoán '+label(classes[j])+' · '+v}
                title={e?e.session+' · '+clock(e.idx):v?'Chưa có ví dụ':'Không có mẫu'}
                style={{background:v?'rgba('+(i===j?'7,73,160':'147,47,6')+','+(strong ? .91+.09*strength : .08+.48*strength)+')':'#f2f5fa',color:strong?'white':'#10213c'}}
                onClick={()=>e&&go('replay',e.session,e.idx,e.model)}>{count(v)}</button></td>
          })}</tr>)}</tbody>
        </table></div>
        <p className="mini-note">Đường chéo có {count(correct)} cửa sổ đúng. Chia cho {count(n)} cửa sổ được chấm để tính Accuracy.</p>
      </Panel>
      <Panel title="Cửa sổ theo lớp" desc="Đếm mẫu có nhãn ở từng hàng. F1 càng gần 1 càng tốt.">
        <Table caption="Phân tích từng lớp" headers={['Lớp','Mẫu','Precision','Recall','F1']} rows={cm.map((r,i)=>{
          const support=sum(r),p=sum(cm.map(v=>v[i])),tp=r[i]
          return [label(classes[i]),count(support),rate(tp,p),rate(tp,support),fmt(support+p?2*tp/(support+p):null,4)]
        })}/>
        <p className="mini-note"><Term id="precision">Precision</Term> cho biết bao nhiêu dự đoán của lớp đó là đúng.
          {' '}<Term id="recall">Recall</Term> cho biết tìm được bao nhiêu mẫu có nhãn lớp đó.</p>
      </Panel>
    </div>
    {refs.length>0&&<Panel title="Kiểm tra từng trường hợp" desc="Các ví dụ thuộc bộ lọc hiện tại. Một cửa sổ đúng vẫn có thể nằm trong một sự kiện bị bỏ sót.">
      <div className="examples">{refs.map(e=><button key={e.kind} onClick={()=>go('replay',e.session,e.idx,e.model)}>
        {e.y===e.pred?<CheckCircle2 className="good"/>:<CircleAlert className="bad"/>}
        <span><b>{e.kind==='brake'?'Ví dụ phanh':e.kind==='missed'||(!index.smoke&&e.kind==='error')?'Một sự kiện bị bỏ sót':e.y===e.pred?'Nhận đúng cửa sổ':'Nhận nhầm tại mốc'}</b>
          <span>{clock(e.idx)} · {label(e.y)} → {behavior(e.pred)}</span></span><ArrowRight size={16}/></button>)}</div>
    </Panel>}
  </>
}

function EventScores({state,row,mean}:{state:AppState;row:RecognitionRow;mean:N}){
  const {model,driver,detected:tp,missed:fn,false_alarms:fp,covered_hours:hours}=row
  if(tp==null||fn==null||fp==null||hours==null||hours<=0)return <Blank text="Chưa đủ dữ liệu để ghép đoạn trong vùng có nhãn."/>
  const byClass=state.index.ext?.perClass.filter(c=>c.model===model&&c.driver===driver)
    ??state.lab?.scores.find(c=>c.model===model&&c.driver===driver)?.by_class
  const reconciled=byClass?.length===3&&(['tp','fp','fn'] as const).every(k=>sum(byClass.map(c=>c[k]))===({tp,fp,fn})[k])
  return <div className="metric-block22" data-testid="event-scope">
    <Stats items={[
      ['Tìm thấy · Recall',part(tp,tp+fn),rate(tp,tp+fn)+' · bỏ sót '+count(fn)],
      ['Báo đúng · Precision',part(tp,tp+fp),rate(tp,tp+fp)+' · báo nhầm '+count(fp)],
      ['Báo nhầm / giờ chấm',fmt(row.false_per_hour),fmt(hours*60,3)+' phút đủ điều kiện'],
      ['Macro-F1 · '+(driver==='All'?'gộp':driver),fmt(row.event_f1,4),mean==null?'Trung bình ba lớp':'TB tài xế · '+fmt(mean,4)]
    ]}/>
    <p className="insight22">Ghép một lần cho hai đoạn cùng lớp và cùng chuyến khi
      {' '}<Term id="iou">độ trùng thời gian (IoU)</Term> đạt ít nhất 30%. Nền chỉ dùng khi chấm cửa sổ.
      {' '}<Term id="false-hour">Báo nhầm mỗi giờ</Term> tính bằng {count(fp)} chia cho {fmt(hours,5)} giờ được chấm.</p>
    {reconciled&&byClass?<Panel title="Sự kiện theo lớp" desc="F1 của mỗi lớp lấy hai lần số ghép đúng chia cho tổng số sự kiện tham chiếu và số lần báo.">
      <Table caption="Sự kiện theo lớp" headers={['Lớp','Tham chiếu','Ghép đúng','Bỏ sót','Báo nhầm','Precision','Recall','F1']}
        rows={byClass.map(c=>[label(c.label),count(c.tp+c.fn),count(c.tp),count(c.fn),count(c.fp),rate(c.tp,c.tp+c.fp),rate(c.tp,c.tp+c.fn),
          fmt(2*c.tp+c.fp+c.fn?2*c.tp/(2*c.tp+c.fp+c.fn):null,4)])}/>
      <p className="mini-note"><Term id="macro-f1">Macro-F1</Term> lấy trung bình F1 các lớp có mẫu.
        {mean!=null&&' Khi trung bình theo người, tính riêng từng tài xế trước, rồi cho mỗi người trọng số bằng nhau.'}</p>
    </Panel>:<Note>Chưa đủ dữ liệu đối soát số lần ghép của từng lớp. Chỉ hiện tổng đã xác minh.</Note>}
    <Note>{row.delay==null?'Chưa có lần ghép đúng để tính độ trễ.':
      <>Trong {count(tp)} lần ghép được, <Term id="delay">độ trễ</Term> trung vị là {fmt(row.delay)} s, phân vị 90% là {fmt(row.delay_p90_s)} s. Giá trị âm nghĩa là báo sớm.</>}</Note>
  </div>
}

export function Forecast({state}:{state:AppState}){
  const outlier=state.index.outlier
  return <>
    <Title title="Dự báo gia tốc X" desc="Sau khoảng đã chọn, dự báo lệch bao xa so với số đo của điện thoại?"
      action={<button className="primary" onClick={()=>state.go('replay')}><Play size={16} fill="currentColor"/>Phát lại chuyến đi</button>}/>
    <Controls><SessionSelect state={state}/>{state.detail&&<ForecastControls state={state} d={state.detail}/>}</Controls>
    <DetailView state={state}>{d=><ForecastPanel key={d.session+'-'+state.fcKey} state={state} d={d}/>}</DetailView>
    {outlier&&<Panel title="Ví dụ cố định · Một dự báo sai lớn"
      desc={outlier.session+' · '+modelTitle(outlier.model)+' · seed '+outlier.seed+' · phát lúc '+clock(outlier.idx)+' · đích sau '+sec(outlier.h)}
      action={<More onClick={()=>{state.setFcKey([outlier.model,outlier.seed,outlier.h].join(':'));state.go('replay',outlier.session,outlier.idx)}}>Phát lại mốc này</More>}>
      <p className="body-copy">Tại đích {clock(outlier.idx+outlier.h)}, dự báo {fmt(outlier.pred,4)} m/s², đo được {fmt(outlier.y,4)} m/s².
        {' '}Sai số tuyệt đối <strong>{fmt(Math.abs(outlier.y-outlier.pred),4)} m/s²</strong>. Ví dụ này giữ nguyên khi đổi bộ lọc phía trên.</p>
    </Panel>}
  </>
}

function ForecastPanel({state,d}:{state:AppState;d:Detail}) {
  const [withBand,setBand]=useState(false)
  const key=state.fcKey
  const {model,seed,h}=readKey(key)
  const actual=d.signals[0]
  const pairs=useMemo(()=>targetPairs(d,key,h),[key,h,d])
  const band=key===bandKey(h)?state.lab?.bands.find(b=>b.driver===state.session.driver&&b.h===h):undefined
  if(!pairs.length)return <Blank text="Chưa đủ dữ liệu để ghép lần phát với số đo ở đích trong cùng đoạn liên tục. Kiểm tra chuyến, mô hình và khoảng dự báo."/>
  const n=pairs.length
  const mae=sum(pairs.map(p=>Math.abs(p.err)))/n
  const rmse=Math.sqrt(sum(pairs.map(p=>p.err*p.err))/n)
  const title=modelTitle(model)+(seed?' · seed '+seed:'')
  const worst=pairs.reduce((a,b)=>Math.abs(a.err)>=Math.abs(b.err)?a:b)
  const best=pairs.reduce((a,b)=>Math.abs(a.err)<=Math.abs(b.err)?a:b)
  const selected=pairs.find(p=>d.idx[p.i]===state.tick)
  const rows=Array.from(new Set([...(selected?[selected]:[]),pairs[0],pairs[Math.floor(n/2)],best,worst]))
  // Only draw targets paired by the same key and within the same continuous segment.
  const forecast=Array<N>(actual.length).fill(null)
  for(const p of pairs)forecast[p.j]=p.pred
  const hits=band?pairs.filter(p=>Math.abs(p.err)<=band.q).length:0
  return <>
    <Stats items={[
      ['RMSE chuyến',<span data-testid="session-rmse">{fmt(rmse,4)}</span>,'m/s²'],
      ['MAE chuyến',<span data-testid="session-mae">{fmt(mae,4)}</span>,'m/s²'],
      ['Cặp hợp lệ',count(n),'Cùng đoạn, đủ lịch sử'],
      ['Khoảng dự báo',sec(h),title]
    ]}/>
    <Panel title="Đối chiếu tại thời điểm đích" desc={'Xem lại cả chuyến · '+state.session.driver+' · '+title+'. Đọc khoảng cách giữa hai đường tại cùng thời điểm.'}
      action={<div className="row">
        {band&&<button className="plain band-toggle" aria-pressed={withBand} onClick={()=>setBand(v=>!v)}>Dải 90%</button>}
        <More onClick={()=>state.go('compare')}>So sánh mô hình</More>
      </div>}>
      <Plot name="Gia tốc thực và dự báo" height={280} zoom spans={gaps(d.idx,undefined,undefined,d.seg)} chartKey={key} layers={[
        {name:'Số đo sau lọc',color:blue,data:line(d.idx,actual,undefined,undefined,0,d.seg)},
        {name:title+' · +'+sec(h),color:orange,dashed:true,data:line(d.idx,forecast,undefined,undefined,0,d.seg),
          issuedAfter:h,radius:withBand?band?.q:undefined}
      ]}/>
      <p className="mini-note">Nét đứt là dự báo từ {sec(h)} trước. Để so sánh công bằng, chỉ chấm ở mốc có đủ 50 mẫu liên tục. {historyHint(model)}
        {' '}<Term id="mae">MAE</Term> lấy trung bình sai số tuyệt đối. <Term id="rmse">RMSE</Term> phạt các sai lệch lớn mạnh hơn. Cả hai càng thấp càng tốt.</p>
      {band&&withBand&&<p className="insight22" data-testid="forecast-coverage">Trong chuyến này, <b>{part(hits,n)}</b> mốc nằm trong dải, đạt {rate(hits,n)}.
        {' '}Mức 90% là mục tiêu hiệu chỉnh trên {band.cal_driver}. Độ phủ ở chuyến mới có thể khác.</p>}
    </Panel>
    <Panel title="Sai số của một lần phát" desc="Đọc ngang từng hàng. Sai số tuyệt đối bằng độ lớn hiệu giữa dự báo và số đo tại đích. Ba cột giá trị đều tính bằng m/s².">
      <Table caption="Kiểm tra sai số" headers={['Phát lúc','Đích','Dự báo','Đo được','Sai số tuyệt đối','Nhãn tại đích','']}
        rows={rows.map(({i,j,pred,err})=>[clock(d.idx[i]),clock(d.idx[j]),fmt(pred,4),fmt(actual[j],4),<b>{fmt(Math.abs(err),4)}</b>,label(d.label[j]),
          <More onClick={()=>{state.setFcKey(key);state.go('replay',d.session,d.idx[i])}}>Xem mốc</More>])}/>
      <p className="mini-note">Sai số nhỏ nhất là {fmt(Math.abs(best.err),4)} m/s² lúc {clock(d.idx[best.j])}. Lớn nhất là {fmt(Math.abs(worst.err),4)} m/s² lúc {clock(d.idx[worst.j])}.
        {' '}Đây là hai mốc riêng lẻ. Nhãn tại đích chỉ dùng để phân tích sau dự báo.</p>
    </Panel>
  </>
}

const dimensions=['Mô hình','Tài xế','Seed','Kịch bản','Nhãn tại đích']
const aggregate=['Mean','All']
const byPerson=(r:ForecastRow)=>!aggregate.includes(r.driver)
const mainModels=['LSTM-6','AR','Persistence']
function groups(rows:ForecastRow[],dim:string,source:ForecastRow[],state:AppState) {
  const key=(r:ForecastRow)=>{
    if(dim==='Tài xế')return r.driver
    if(dim==='Seed')return 'Seed '+r.seed
    if(dim==='Kịch bản')return scenario(r.scenario)
    if(dim==='Nhãn tại đích')return label(r.label)
    return modelTitle(r.model)
  }
  return unique(rows.map(key)).map(name=>{
    const r=rows.filter(item=>key(item)===name)
    const rmse=avg(r.map(x=>x.rmse))
    const v=r[0]
    // Count contributing drivers, never seeds. Some scenarios occur in only a subset.
    const contributors=unique(source.filter(x=>byPerson(x)&&x.model===v.model&&x.seed===v.seed&&
      x.label===v.label&&x.scenario===v.scenario&&x.n>0).map(x=>x.driver)).length
    const countByScenario=v.label===-2?state.index.ext?.drivers[v.scenario]:undefined
    const drivers=byPerson(v)?1:countByScenario??contributors
    return {name,drivers,rmse,mae:avg(r.map(x=>x.mae)),gain:avg(r.map(x=>x.gain)),sd:sd(r.map(x=>x.rmse),rmse),
      n:v.n,seeds:r.map(x=>x.seed).filter(Boolean)}
  }).sort((a,b)=>(a.rmse??Infinity)-(b.rmse??Infinity))
}

export function Compare({state}:{state:AppState}) {
  const data=state.index.forecast
  const [dim,setDim]=usePreference('compare.dimension',dimensions[0])
  const [h,setH]=usePreference('compare.h',10)
  const [family,setFamily]=usePreference('compare.model','LSTM-6')
  const [who,setWho]=usePreference('compare.driver','Mean')
  const [weight,setWeight]=usePreference('compare.weight','Mean')
  const [choice,setChoice]=usePreference('compare.seed',-1)
  const [more,setMore]=usePreference('compare.extra',false)
  const byModel=dim==='Mô hình',byDriver=dim==='Tài xế',bySeed=dim==='Seed'
  const models=unique(data.filter(r=>!bySeed||r.seed>0).map(r=>r.model))
  const model=models.includes(family)?family:models[0]
  const main=data.filter(r=>r.h===h&&(dim==='Kịch bản'?r.scenario!=='All':r.scenario==='All')&&
    (dim==='Nhãn tại đích'?r.label!==-2:r.label===-2)&&(byModel?(more||mainModels.includes(r.model)):r.model===model))
  const drivers=[...aggregate,...unique(main.filter(byPerson).map(r=>r.driver)).sort()].filter(d=>main.some(r=>r.driver===d))
  const driver=drivers.includes(who)?who:drivers[0]
  const seeds=unique(main.map(r=>r.seed)).filter(x=>x>0).sort()
  const seed=seeds.includes(choice)?choice:-1
  const filtered=main.filter(r=>(byDriver?byPerson(r):driver===r.driver)&&(seed===-1||!r.seed||r.seed===seed||bySeed))
  const points=groups(filtered,dim,main,state)
  const best=points.find(p=>p.rmse!=null)
  const all=aggregate.includes(driver)
  // One entry for the complete cohort. Retain its weighting during a visit to D1–D5.
  const cohort=all?driver:drivers.includes(weight)&&aggregate.includes(weight)?weight:
    drivers.find(d=>aggregate.includes(d))
  const scopeChoices=[...(cohort?[cohort]:[]),...drivers.filter(d=>!aggregate.includes(d))]
  const selectScope=(d:string)=>{
    if(all)setWeight(driver)
    setWho(d)
  }
  const sameOrigins=byModel||bySeed
  const scope=byDriver?'Từng tài xế':driverName(driver)
  const labelAtTarget=dim==='Nhãn tại đích'
  const familyText=byModel?'':modelTitle(model)+' · '
  const nets=unique(main.filter(r=>r.seed>0).map(r=>r.model.split('-')[0])).join(' và ')
  const measure=bySeed?'Mỗi seed là một lần học.':seeds.length&&seed===-1?
    nets+' lấy trung bình điểm của '+count(seeds.length)+' lần học, không cộng số mốc giữa các seed.':
    seed>0?nets+' dùng seed '+seed+'.':''
  return <>
    <Title title="So sánh dự báo" desc="Sai số thay đổi thế nào khi đổi khoảng dự báo hoặc trọng số từng người?"
      action={!byDriver&&all&&aggregate.every(d=>drivers.includes(d))&&
        <Tabs label="Trọng số" choices={aggregate} value={driver} display={driverName} onChange={setWho}/>}/>
    <Controls>
      <Select label="So sánh theo" id="dimension" value={dim} onChange={setDim} choices={dimensions}/>
      {!byModel&&<Select label="Mô hình" value={model} onChange={setFamily} choices={models} display={modelTitle}/>}
      {!byDriver&&<Select label="Phạm vi" value={driver} onChange={selectScope} choices={scopeChoices}
        display={d=>aggregate.includes(d)?'Tất cả tài xế':d}/>}
      {!bySeed&&seeds.length>0&&<Select label={'Seed '+nets} value={seed} onChange={setChoice} choices={[-1,...seeds]} display={s=>s<0?'Trung bình':String(s)}/>}
      <div><div className="field">Dự báo sau</div><Tabs label="Khoảng dự báo" value={h} choices={[5,10,20]} onChange={setH} display={sec}/></div>
      {byModel&&<button className="plain band-toggle" aria-pressed={more} onClick={()=>setMore(v=>!v)}>{more?'Ẩn':'Thêm'} ARIMA, LSTM 1 kênh{models.includes('GRU-6')?' và GRU':''}</button>}
    </Controls>
    {main.some(r=>r.model==='GRU-6')&&<p className="mini-note">GRU là thử nghiệm bổ sung sau khi đã xem kết quả trên 5 tài xế này.</p>}
    {bySeed&&model!==family&&<Note>{modelTitle(family)} không dùng seed. Đang so sánh các lần học của {modelTitle(model)}.</Note>}
    {!best?<Blank text="Chưa đủ dữ liệu để tính RMSE cho phạm vi này."/>:<>
      <Panel title={'RMSE theo '+dim.toLowerCase()+' · '+scope}
        desc={familyText+sec(h)+' · Thanh ngắn hơn ứng với sai số thấp hơn, tính bằng m/s². '+measure}>
        <div className="insight22" data-testid="rmse-leader" aria-live="polite">
          <strong>{best.name}</strong> có RMSE thấp nhất trong các nhóm đang xem, <strong>{fmt(best.rmse,4)} m/s²</strong> trên {count(best.n)} mốc của {count(best.drivers)} tài xế.
          {' '}{sameOrigins?'Các hàng dùng cùng mốc.':'Các nhóm có thể khác nhau về số mốc và điều kiện lái.'}
          {!byDriver&&all&&(driver==='Mean'?' Mỗi tài xế có trọng số bằng nhau.':' Khi gộp, người có nhiều mốc ảnh hưởng nhiều hơn.')}
        </div>
        <Bars title={'RMSE theo '+dim} labels={points.map(p=>p.name)} values={points.map(p=>p.rmse)} counts={points.map(p=>p.n)}/>
        <Table caption="Chỉ số dự báo" headers={[dim,'Tài xế','Số mốc','RMSE · m/s²','MAE · m/s²','Độ lệch chuẩn RMSE','Cải thiện','Seed']}
          rows={points.map(p=>[p.name,count(p.drivers),count(p.n),<b>{fmt(p.rmse,4)}</b>,fmt(p.mae,4),fmt(p.sd,4),
            p.gain==null?'—':<span className={p.gain>0?'good':p.gain<0?'bad':''}>{fmt(p.gain)}%</span>,p.seeds.join(', ')||'—'])}/>
        <p className="mini-note"><Term id="gain">Cải thiện</Term> là mức giảm RMSE so với giữ nguyên giá trị cuối, tính trước khi lấy trung bình. Giá trị âm nghĩa là sai số tăng.
          {' '}Độ lệch chuẩn giữa các lần học cũng có đơn vị m/s². Dấu gạch ngang nghĩa là không có giá trị tương ứng.</p>
      </Panel>
      <Note><Term id="rmse">RMSE</Term> nhạy với lỗi lớn hơn <Term id="mae">MAE</Term>.
        {labelAtTarget?' Nhãn thuộc thời điểm đích, chỉ mở để phân tích sau dự báo.':' Thứ hạng này chỉ áp dụng cho phạm vi và khoảng dự báo đã chọn.'}
        {dim==='Kịch bản'&&' Số tài xế có thể khác nhau giữa các kịch bản nên chưa thể quy thay đổi sai số cho một yếu tố riêng lẻ.'}
      </Note>
    </>}
  </>
}
