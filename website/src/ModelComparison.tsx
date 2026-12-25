import {useEffect, useRef, useState} from 'react'
import {
  ArrowDown, ArrowLeft, ArrowUp, BookOpen, ChartBar, Expand, Info, Shrink, Table2,
} from 'lucide-react'
import {count, fmt, pct} from './data'
import {
  eventCount, forecastCounts, forecastRows, horizons, recognitionRows,
  type ForecastRow, type Horizon,
} from './comparisonData'
import story from './story24.json'
import './modelComparison.css'

const modes = [
  ['chart', 'Biểu đồ', ChartBar],
  ['table', 'Bảng số liệu', Table2],
  ['guide', 'Cách đọc', BookOpen],
] as const
type Mode = typeof modes[number][0]
type Rank = {model:string, name:string, score:number}
const detections = [...recognitionRows].sort((a,b)=>b.f1-a.f1)
const tuned = detections.find(r=>r.model==='tuned')!
const et = detections.find(r=>r.model==='ET-hold')!
const xgb = detections.find(r=>r.model==='XGB-hold')!
const lstm = forecastRows.find(r=>r.model==='LSTM-6')!
const last = forecastRows.find(r=>r.model==='Persistence')!
const time = (h:Horizon)=>h===0.5?'0,5':String(h)
const score = (n:number)=>fmt(n,4)

function Ranking({rows, label, limit}:{rows:Rank[], label:string, limit:number}){
  return <ol className="mc-rank" aria-label={label}>
    {rows.map(({model,name,score:value},index)=>
      <li key={model} data-testid={'rank-'+model}>
        <span className="mc-order" aria-hidden="true">{index+1}</span>
        <span className="mc-name">{name}</span>
        <span className="mc-track" aria-hidden="true"><i style={{width:100*value/limit+'%'}}/></span>
        <strong>{score(value)}</strong>
      </li>)}
  </ol>
}

function DetectionTable(){
  return <table aria-label="Kết quả nhận dạng sự kiện">
    <thead><tr><th scope="col">Phương án</th><th scope="col">Đúng</th><th scope="col">Bỏ sót</th>
      <th scope="col">Báo nhầm</th><th scope="col">Macro-F1</th></tr></thead>
    <tbody>{detections.map(r=>
      <tr key={r.model} data-testid={'row-'+r.model}>
        <th scope="row">{r.name}</th><td>{count(r.detected)}</td><td>{count(r.missed)}</td>
        <td>{count(r.falseAlarms)}</td><td><strong>{score(r.f1)}</strong></td>
      </tr>)}</tbody>
  </table>
}

function ForecastTable({rows, horizon}:{rows:ForecastRow[], horizon:Horizon}){
  return <table aria-label="Sai số RMSE theo khoảng dự báo, đơn vị mét trên giây bình phương">
    <thead><tr><th scope="col">Phương pháp</th>
      {horizons.map(h=><th key={h} scope="col" aria-sort={h===horizon?'ascending':undefined}>{time(h)} giây</th>)}
    </tr></thead>
    <tbody>{rows.map(r=>
      <tr key={r.model} data-testid={'row-'+r.model}><th scope="row">{r.name}</th>
        {horizons.map(h=><td key={h}>{h===horizon?<strong>{score(r.rmse[h])}</strong>:score(r.rmse[h])}</td>)}
      </tr>)}</tbody>
  </table>
}

function DetectionGuide(){
  return <div className="mc-guide">
    <div><h3>Thế nào là một lần nhận đúng?</h3>
      <p>Máy phải báo đúng hành động, với độ trùng thời gian ít nhất 30%. Ví dụ, nếu hai đoạn phanh bao phủ tổng cộng 10 giây thì chúng phải trùng ít nhất 3 giây. Mỗi sự kiện chỉ được ghép một lần.</p></div>
    <div><h3>Hai cách nhìn vào {et.detected} lần báo đúng</h3>
      <p>ET-hold tìm được <b>{et.detected}/{eventCount}</b> sự kiện có nhãn (Recall {pct(et.recall)}). Trong {et.detected+et.falseAlarms} lần máy báo, chỉ <b>{et.detected}</b> lần khớp (Precision {pct(et.precision)}).</p></div>
    <div><h3>Vì sao xếp hạng theo Macro-F1?</h3>
      <p>F1 xét cả báo nhầm lẫn bỏ sót. Nhóm tính F1 cho từng loại hành động có nhãn rồi lấy trung bình. Nhờ vậy, hành động xuất hiện nhiều không lấn át các hành động ít gặp.</p></div>
  </div>
}

function ForecastGuide(){
  return <div className="mc-guide">
    <div><h3>Máy dự báo điều gì?</h3>
      <p>Từ 5 giây gần nhất, LSTM và GRU dự báo gia tốc X của điện thoại sau 0,5, 1 và 2 giây. Nhóm so từng dự báo với số đo thực tế tại đúng thời điểm đó.</p></div>
    <div><h3>Một kênh và sáu kênh khác nhau thế nào?</h3>
      <p>LSTM 1 kênh chỉ đọc gia tốc X. LSTM và GRU 6 kênh đọc cả ba trục gia tốc và ba trục vận tốc góc. AR và ARIMA dùng lịch sử gia tốc X.</p></div>
    <div><h3>RMSE cho biết điều gì?</h3>
      <p>RMSE đo độ lệch giữa dự báo và số đo thực tế. Nhóm bình phương từng sai lệch, lấy trung bình rồi lấy căn bậc hai. Vì thế, những lần dự báo lệch nhiều ảnh hưởng mạnh hơn.</p></div>
  </div>
}

function returnToPage(origin?:'story'|'research'){
  if(origin)history.back()
  else location.hash='story'
}

export function ModelComparison({origin}:{origin?:'story'|'research'}){
  const [mode, setMode] = useState<Mode>('chart')
  const [h, setH] = useState<Horizon>(1)
  const [full, setFull] = useState(!!document.fullscreenElement)
  const [fullscreenHint,setFullscreenHint] = useState(false)
  const title = useRef<HTMLHeadingElement>(null)
  const forecasts = [...forecastRows].sort((a,b)=>a.rmse[h]-b.rmse[h])
  const winner = forecasts[0]
  const gain = (other:ForecastRow)=>100*(1-winner.rmse[h]/other.rmse[h])
  const back = origin==='research'?'Về nghiên cứu':'Về bài trình bày'

  useEffect(()=>{
    window.scrollTo(0,0)
    title.current?.focus({preventScroll:true})
    const oldTitle=document.title
    document.title='So sánh mô hình · Driving Behavior V2.4'
    return ()=>{ document.title=oldTitle }
  },[])

  useEffect(()=>{
    function syncFull(){setFull(!!document.fullscreenElement)}
    function keys(e:KeyboardEvent){
      if(e.defaultPrevented||e.repeat||e.ctrlKey||e.metaKey||e.altKey||e.shiftKey)return
      if(e.key==='Escape'&&!document.fullscreenElement)returnToPage(origin)
      if(mode==='guide'||(e.key!=='ArrowRight'&&e.key!=='ArrowLeft'))return
      e.preventDefault()
      const direction=e.key==='ArrowRight'?1:-1
      setH(prev=>horizons[(horizons.indexOf(prev)+direction+horizons.length)%horizons.length])
    }
    document.addEventListener('fullscreenchange',syncFull)
    window.addEventListener('keydown',keys)
    return ()=>{
      document.removeEventListener('fullscreenchange',syncFull)
      window.removeEventListener('keydown',keys)
    }
  },[origin,mode])

  async function toggleFullscreen(){
    try {
      if(document.fullscreenElement)await document.exitFullscreen()
      else await document.documentElement.requestFullscreen()
    } catch {setFullscreenHint(true)}
  }

  return <main className="mc" data-testid="model-comparison" data-mode={mode}>
    <div className="mc-frame">
      <header className="mc-toolbar">
        <button className="mc-icon" title={back} aria-label={back} data-testid="models-back"
          onClick={()=>returnToPage(origin)}><ArrowLeft/></button>
        <h1 ref={title} tabIndex={-1}>So sánh mô hình</h1>
        <div className="mc-switch mc-views" role="group" aria-label="Cách hiển thị">
          {modes.map(([id,name,Icon])=><button key={id} aria-pressed={mode===id}
            data-testid={'view-'+id} onClick={()=>setMode(id)}><Icon/>{name}</button>)}
        </div>
        {document.fullscreenEnabled&&<button className="mc-icon mc-full" title={full?'Thu nhỏ':'Toàn màn hình'}
          aria-label={full?'Thu nhỏ':'Toàn màn hình'} onClick={toggleFullscreen}>{full?<Shrink/>:<Expand/>}</button>}
        {fullscreenHint&&<p role="status">Dùng F11 để chuyển sang toàn màn hình.</p>}
      </header>
      <div className="mc-pair" data-enter="">
        <section className="mc-rec" aria-labelledby="mc-rec-title">
          <div className="mc-head">
            <h2 id="mc-rec-title">Nhận dạng sự kiện</h2>
            <span>{eventCount} sự kiện · {story.annotated} chuyến</span>
          </div>
          <div className="mc-rule">
            <b><ArrowUp/>Macro-F1</b><span>Càng cao càng tốt</span>
          </div>
          {mode==='chart'?<Ranking label="Xếp hạng theo Macro-F1" limit={0.5}
            rows={detections.map(r=>({...r,score:r.f1}))}/>:mode==='table'?<DetectionTable/>:<DetectionGuide/>}
          <div className="mc-takeaway">
            {mode==='chart'?<>
              <h3>{detections[0].name} dẫn đầu</h3>
              <p>Khi chỉnh ngưỡng tăng tốc, ET-hold giảm <b>{et.falseAlarms-tuned.falseAlarms} lần báo nhầm</b> nhưng bỏ sót thêm <b>{tuned.missed-et.missed} sự kiện</b>.</p>
            </>:mode==='table'?<>
              <h3>Vì sao XGB-hold không đứng đầu?</h3>
              <p>XGBoost giữ trạng thái phát hiện đúng <b>{xgb.detected}/{eventCount} sự kiện</b>, nhiều nhất trong nhóm. Mô hình báo nhầm <b>{xgb.falseAlarms} lần</b>, nhiều hơn ET-hold {xgb.falseAlarms-et.falseAlarms} lần.</p>
            </>:<>
              <h3>ET-hold giữ nhãn để làm gì?</h3>
              <p>Khi xe đang phanh, điểm của Extra Trees có thể giảm thoáng qua. ET-hold giữ nhãn thêm một lúc để tránh tách một lần phanh thành nhiều đoạn.</p>
            </>}
          </div>
        </section>
        <section className="mc-fc" aria-labelledby="mc-fc-title">
          <div className="mc-head">
            <h2 id="mc-fc-title">Dự báo gia tốc X</h2>
            {mode!=='guide'?<div className="mc-switch" role="group" aria-label="Khoảng dự báo">
              {horizons.map(value=><button key={value} onClick={()=>setH(value)}
                data-testid={'horizon-'+value} aria-pressed={h===value}
                aria-label={time(value)+' giây'}>{time(value)} s</button>)}
            </div>:<span>{story.trips} chuyến</span>}
          </div>
          <div className="mc-rule">
            <b><ArrowDown/>RMSE (m/s²)</b><span>Càng thấp càng tốt</span>
          </div>
          {mode==='chart'?<Ranking label="Xếp hạng theo RMSE" limit={1}
            rows={forecasts.map(r=>({...r,score:r.rmse[h]}))}/>:mode==='table'?<ForecastTable rows={forecasts} horizon={h}/>:<ForecastGuide/>}
          <div className="mc-takeaway" aria-live="polite" aria-atomic="true">
            {mode==='guide'?<>
              <h3>Vì sao cần mốc “Giữ số đo cuối”?</h3>
              <p>Phương pháp Persistence lấy gia tốc hiện tại làm dự báo. So với mốc này, ta biết một mô hình phức tạp hơn có thực sự giảm sai số hay không.</p>
            </>:<>
              <h3>{winner.name} dự báo sát nhất ở mốc {time(h)} giây</h3>
              {mode==='chart'?<p>Trên {count(forecastCounts[h])} mốc, RMSE thấp hơn <b>{fmt(gain(lstm))}%</b> so với LSTM 6 kênh và <b>{fmt(gain(last),1)}%</b> so với giữ số đo cuối.</p>:
              <p>Từ 0,5 đến 2 giây, sai số của cả sáu phương pháp đều tăng. RMSE của {winner.name} tăng từ <b>{score(winner.rmse[0.5])}</b> lên <b>{score(winner.rmse[2])} m/s²</b>.</p>}
            </>}
          </div>
        </section>
      </div>
      <div className="mc-context">
        <Info aria-hidden="true"/>
        <p>Mỗi tài xế có trọng số như nhau. Kết quả dựa trên <b>{story.drivers} tài xế và một xe</b>. Cần thử thêm trên người và xe khác trước khi dùng để cảnh báo.</p>
      </div>
    </div>
  </main>
}
