import {useEffect,useState} from 'react'
import {count,fmt,load,modelName,sec,type AppState} from './data'
import type {Lab} from './experiment'
import {Blank,More,Panel,Select,Table,Tabs} from './ui'
import {persist,usePreference} from './prefs'

type Stats={support:number;detected:number;missed:number;false_alarms:number;macro_f1:number;precision:number;recall:number}
type Row={driver:string;baseline:Stats;tuned:Stats;xgb:Stats}
type Study={version:string;exploratory:boolean;base_run:string;run_id:string;rows:Row[]}
const methods=['baseline','tuned','xgb'] as const
const labels={baseline:'ET-hold',tuned:'Đổi ngưỡng',xgb:'XGB-hold'}
const models=['GRU-6','LSTM-6','LSTM-1','AR','ARIMA','Persistence']
const title=(m:string)=>m==='Persistence'?'Giữ nguyên':modelName(m)
const near=(a:number,b:number)=>Math.abs(a-b)<1e-6

function consistent(data:Study,lab:Lab){
  if(data?.exploratory!==true||data.version!=='2.3'||data.base_run!==lab.base_run||data.run_id!==lab.run_id||
    !Array.isArray(data.rows)||data.rows.length!==6)return false
  const all=data.rows.find(r=>r.driver==='All')
  if(!all)return false
  for(const ref of lab.scores.filter(s=>s.model==='ET-hold')){
    const r=data.rows.find(d=>d.driver===ref.driver)
    if(!r||r.baseline.detected!==ref.detected||r.baseline.missed!==ref.missed||r.baseline.false_alarms!==ref.false_alarms)return false
    for(const k of methods){
      const v=r[k]
      if(![v.support,v.detected,v.missed,v.false_alarms].every(n=>Number.isSafeInteger(n)&&n>=0)||
        v.support!==ref.detected+ref.missed||v.detected+v.missed!==v.support||
        ![v.macro_f1,v.precision,v.recall].every(n=>Number.isFinite(n)&&n>=0&&n<=1)||
        !near(v.detected/v.support,v.recall)||!near(v.detected/(v.detected+v.false_alarms),v.precision))return false
    }
  }
  const drivers=data.rows.filter(r=>r.driver!=='All')
  return methods.every(k=>near(all[k].macro_f1,drivers.reduce((n,r)=>n+r[k].macro_f1,0)/5)&&
    all[k].false_alarms===drivers.reduce((n,r)=>n+r[k].false_alarms,0)&&all[k].detected===drivers.reduce((n,r)=>n+r[k].detected,0))
}

function Prediction({state}:{state:AppState}){
  const [h,setH]=usePreference('study.h',10)
  const [scope,setScope]=usePreference('study.scope','Mean')
  const rows=state.index.forecast.filter(f=>f.h===h&&f.driver===scope&&f.label===-2&&f.scenario==='All')
  const scores=models.map(model=>{
    const group=rows.filter(r=>r.model===model&&r.rmse!=null)
    const rmse=group.reduce((s,r)=>s+r.rmse!,0)/group.length
    return {model,rmse,n:group[0]?.n}
  })
  const [gru,lstm]=scores
  if(!gru.n||scores.some(v=>!Number.isFinite(v.rmse)||v.n!==gru.n))return <Blank text="Thiếu kết quả GRU tương thích. Các mô hình gốc vẫn có trong mục So sánh."/>
  const delta=(1-gru.rmse/lstm.rmse)*100
  scores.sort((a,b)=>a.rmse-b.rmse)
  const maximum=scores[scores.length-1].rmse
  const key='GRU-6:42:'+h
  return <Panel title="GRU dự báo sát hơn LSTM không?" desc="Gia tốc trục X · RMSE tính bằng m/s² · Thấp hơn là tốt hơn">
    <div className="row study-switch">
      <Tabs label="Dự báo trước" choices={[5,10,20]} display={sec} value={h} onChange={setH}/>
      <Tabs label="Cách tính RMSE" choices={['Mean','All']} display={s=>s==='Mean'?'Đều từng người':'Gộp mốc'} value={scope} onChange={setScope}/>
    </div>
    <div className="study-bars" data-testid="study-bars">
      {scores.map(({model,rmse},i)=><div key={model} data-testid={'score-'+model} className={i===0?'study-best':''}>
        <span>{title(model)}</span><i><span style={{width:100*rmse/maximum+'%'}}/></i><b>{fmt(rmse,4)}</b>
      </div>)}
    </div>
    <p className="study-summary" data-testid="gru-delta" aria-live="polite">Ở mốc {sec(h)}, RMSE của GRU {delta>0?'thấp':'cao'} hơn LSTM 6 kênh <b>{fmt(Math.abs(delta))}%</b>. {title(scores[0].model)} có sai số thấp nhất.</p>
    <p className="mini-note">{count(gru.n)} mốc chung. Với GRU và LSTM, lấy trung bình điểm của 3 lần học. {scope==='Mean'?'Mỗi tài xế có trọng số 20%.':'Người có nhiều mốc ảnh hưởng nhiều hơn.'}</p>
    {state.detail?.forecast[key]&&<More onClick={()=>{state.setFcKey(key);state.go('forecast')}}>Xem GRU trên chuyến đi</More>}
  </Panel>
}

function change(n:number,verb:string,unit:string){
  if(!n)return unit==='lần'?'giữ nguyên số lần '+verb:'phát hiện cùng số sự kiện'
  return verb+(n>0?' thêm ':' ít hơn ')+count(Math.abs(n))+' '+unit
}

function Detection({lab}:{lab:Lab}){
  const [rows,setRows]=useState<Row[]>()
  const [driver,setDriver]=usePreference('study.driver','All')
  useEffect(()=>{
    const c=new AbortController()
    load<Study>('v23/study',c.signal).then(data=>{
      if(!c.signal.aborted)setRows(consistent(data,lab)?data.rows:[])
    }).catch(()=>{if(!c.signal.aborted)setRows([])})
    return ()=>c.abort()
  },[lab])
  const row=rows?.find(r=>r.driver===driver)??rows?.[0]
  if(!rows||!row)return <Blank busy={!rows} text={rows?'Thiếu dữ liệu nhận dạng tương thích. Hãy xem kết quả ET-hold trong mục Nhận dạng.':'Đang đọc kết quả nhận dạng…'}/>
  const {baseline,tuned,xgb}=row
  return <Panel title="Đổi mô hình có giảm báo nhầm?" desc={count(baseline.support)+' sự kiện có nhãn · Ghép cùng lớp với IoU từ 30%'}
      action={<Select small id="study-driver" label="Tài xế nhận dạng" choices={rows.map(r=>r.driver)} value={row.driver}
      display={d=>d==='All'?'Tất cả tài xế':d} onChange={setDriver}/>}>
    <Table caption="Nhận dạng V2.3" headers={['Cách làm','Khớp','Bỏ sót','Báo nhầm','Macro-F1']}
      rows={methods.map(k=>[labels[k],count(row[k].detected),count(row[k].missed),count(row[k].false_alarms),<b>{fmt(row[k].macro_f1,4)}</b>])}/>
    <div className="study-summary" data-testid="study-delta" aria-live="polite">
      <p><b>XGBoost</b> {change(xgb.detected-baseline.detected,'phát hiện','sự kiện')} và {change(xgb.false_alarms-baseline.false_alarms,'báo nhầm','lần')} so với ET-hold.</p>
      <p><b>Đổi ngưỡng tăng tốc</b>{tuned.false_alarms===baseline.false_alarms&&tuned.missed===baseline.missed?
        ' giữ nguyên số lần báo nhầm và bỏ sót.':
        ' giúp giảm '+count(baseline.false_alarms-tuned.false_alarms)+' lần báo nhầm, '+(tuned.missed===baseline.missed?'số lần bỏ sót giữ nguyên.':'nhưng bỏ sót thêm '+count(tuned.missed-baseline.missed)+' sự kiện.')}</p>
    </div>
    <p className="mini-note">{row.driver==='All'?'Số lần được cộng trên 5 người. Macro-F1 là trung bình điểm của từng người. ':' '}Báo nhầm là đoạn dự đoán không ghép được với nhãn tham chiếu.</p>
    <More onClick={()=>{persist('lab.driver',row.driver);persist('lab.model','ET-hold')
      persist('lab.kind',0);persist('lab.event',-1);persist('lab.filter','Tất cả kết quả')
      persist('errors23.open',true);persist('lab.section','Nhận dạng')
      requestAnimationFrame(()=>document.querySelector('.ec23')?.scrollIntoView({block:'center'}))}}>Phân tích lỗi của ET-hold</More>
  </Panel>
}

export function Study23({state,lab}:{state:AppState;lab:Lab}){
  return <>
    <div className="study23" data-testid="study23">
      <Prediction state={state}/>
      <Detection lab={lab}/>
    </div>
    <details className="study-method">
      <summary>Thiết kế thí nghiệm và giới hạn kết luận</summary>
      <p>Trong mỗi lượt, 3 tài xế để học, 1 người để chọn cấu hình và 1 người để kiểm thử. Đổi vai trò qua 5 lượt. GRU và LSTM 6 kênh cùng đọc 50 mẫu trong 5 giây gần nhất, dùng các seed 42, 43 và 44.</p>
      <p>ET-hold và XGB-hold duy trì nhãn qua các cửa sổ liên tiếp. Phương án đổi ngưỡng chỉ chỉnh ngưỡng tăng tốc của ET-hold trên người xác thực. Giữ ET-hold làm mốc so sánh. Không thể kết luận mô hình sẽ đạt cùng kết quả trên xe khác.</p>
    </details>
  </>
}
