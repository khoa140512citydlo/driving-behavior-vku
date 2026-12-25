import {useMemo} from 'react'
import {ArrowRight} from 'lucide-react'
import {gaps,line,Plot} from './chart'
import {blue,clock,count,fmt,label,orange,pct,readKey,sec,sessionName,type AppState,type Detail} from './data'
import {bandKey,horizons,targetPairs,type Band,type Lab} from './experiment'
import {Blank,Controls,DetailView,Note,Panel,Select,Stats,Table,Tabs} from './ui'
import {usePreference} from './prefs'
import {Term} from './glossary'

const fraction=(hits:number,n:number)=>count(hits)+' / '+count(n)
const precise=(hits:number,n:number)=>n?fmt(100*hits/n)+'%':'Chưa đủ dữ liệu'

export function ForecastIntervals({state,lab,drivers}:{state:AppState;lab:Lab;drivers:string[]}){
  const startH=readKey(state.fcKey).h
  const [h,setH]=usePreference('lab.h',horizons.includes(startH)?startH:10)
  const {driver,session}=state.session
  const sessions=state.index.sessions.filter(s=>s.driver===driver)
  const band=lab.bands.find(b=>b.driver===driver&&b.h===h)!
  const peers=lab.bands.filter(b=>b.h===h)
  const total=peers.reduce((n,b)=>n+b.n,0),hits=peers.reduce((n,b)=>n+b.hits,0)
  const brake=lab.by_label.find(r=>r.driver==='All'&&r.h===h&&r.label===2)
  const changeDriver=(id:string)=>state.go('lab',state.index.sessions.find(s=>s.driver===id)!.session)
  if(!band||!brake||!total)return <Blank text="Chưa có dải dự báo đã hiệu chỉnh cho bộ lọc này."/>
  const gap=brake.n?100*(brake.hits/brake.n-hits/total):null
  return <>
    <Controls>
      <Select label="Tài xế" id="band-driver" value={driver} choices={drivers} onChange={changeDriver}/>
      <Select label="Chuyến đi" id="band-session" wide value={session} choices={sessions.map(s=>s.session)}
        display={id=>sessionName(sessions.find(s=>s.session===id)!)} onChange={s=>state.go('lab',s)}/>
      <div><div className="field">Dự báo sau</div><Tabs label="Khoảng dự báo" choices={horizons} value={h} onChange={setH} display={sec}/></div>
    </Controls>
    <div className="insight22" data-testid="coverage-summary" aria-live="polite">
      <strong>Sau {sec(h)}, dải bao phủ được bao nhiêu mốc phanh?</strong> LSTM 6 kênh · seed 42 · gộp {peers.length} tài xế.
      <div>Tất cả mốc · {fraction(hits,total)} = <b>{precise(hits,total)}</b>.
        {' '}Đích có nhãn phanh · {fraction(brake.hits,brake.n)} = <b>{precise(brake.hits,brake.n)}</b>.</div>
      {gap!=null&&<>Khi phanh, <Term id="coverage">độ phủ</Term> {gap<0?'thấp hơn':gap>0?'cao hơn':'bằng mức chung'}
        {gap!==0&&' '+fmt(Math.abs(gap))+' điểm phần trăm so với mức chung'}. </>}
      Nhiều mốc có thể thuộc cùng một lần phanh. Mức 90% là mục tiêu hiệu chỉnh.
    </div>
    <DetailView state={state}>{d=><IntervalPlot key={d.session+'-'+h} state={state} d={d} band={band} pooled={hits/total}/>}</DetailView>
    <div className="pairs lab-pairs">
      <Panel title={'Độ phủ theo nhãn đích · '+sec(h)} desc="Tỷ lệ gia tốc X thực tế nằm trong dải. Vạch dọc đánh dấu mục tiêu 90%.">
        <div className="coverage-axis"><span>Nhãn</span><span>Gộp mốc</span><span>{driver}</span></div>
        {([0,2,1,3,-1]).map(l=>{
          const rows=['All',driver].map(id=>lab.by_label.find(r=>r.driver===id&&r.h===h&&r.label===l)!)
          return <div key={l} className="coverage-axis coverage-row" data-testid={'coverage-'+l}>
            <b>{label(l)}</b>
            {rows.map(r=><div key={r.driver}>
              <div className="coverage-meter"><i style={{width:100*(r.coverage??0)+'%'}}/></div>
              <b>{pct(r.coverage)}</b> <small>{fraction(r.hits,r.n)} mốc</small>
            </div>)}
          </div>
        })}
        <p className="mini-note">Mỗi mốc có cùng trọng số. Đọc số mốc nằm trong dải trên tổng số mốc của từng nhãn tại đích. Một mốc thiếu nhãn vẫn có thể có số đo gia tốc.</p>
      </Panel>
      <Panel title={'Hiệu chỉnh theo tài xế · '+sec(h)} desc="Mỗi lượt dùng một tài xế khác để xác thực và xác định bán kính q.">
        <Table caption="Độ phủ theo tài xế" headers={['Kiểm thử','Xác thực','q (m/s²)','Trong dải','Số mốc','Độ phủ']}
          rows={peers.map(b=>[<span className={b.driver===driver?'lab-active':''}>{b.driver}</span>,b.cal_driver,fmt(b.q,3),count(b.hits),count(b.n),<b>{pct(b.coverage)}</b>])}/>
        <p className="mini-note">Độ phủ gộp đạt {pct(hits/total)} trên {count(total)} mốc. Tập xác thực cũng đã dùng để chọn lần huấn luyện. Các cửa sổ có thể chồng lấn.</p>
      </Panel>
    </div>
    <Note>Độ phủ đo trên dữ liệu đã xem. Mỗi dải là dự báo điểm ± phân vị 90% của sai số tuyệt đối trên tập xác thực. Dải này không bảo đảm độ phủ 90% trên dữ liệu mới.</Note>
  </>
}

function IntervalPlot({state,d,band,pooled}:{state:AppState;d:Detail;band:Band;pooled:number}){
  const {h,q}=band
  const key=bandKey(h)
  const pairs=useMemo(()=>targetPairs(d,key,h),[d,key,h])
  const hits=useMemo(()=>pairs.filter(p=>Math.abs(p.err)<=q).length,[pairs,q])
  const worst=useMemo(()=>pairs.reduce((a,b,i)=>Math.abs(b.err)>Math.abs(pairs[a].err)?i:a,0),[pairs])
  const selected=pairs.findIndex(p=>d.idx[p.i]===state.tick)
  const brake=pairs.findIndex(p=>d.label[p.j]===2)
  const first=selected>=0?selected:brake>=0?brake:Math.floor(pairs.length/2)
  const [stored,setPosition]=usePreference('lab.position.'+d.session+'.'+h,first)
  const position=pairs[stored]?stored:first
  if(!pairs.length)return <Blank text="Chưa có dự báo ghép được với quan sát ở chuyến này."/>
  const {i,j,pred,err}=pairs[position],inBand=Math.abs(err)<=q
  const target=d.idx[j],origin=d.idx[i]
  const forecast=Array<number|null>(d.idx.length).fill(null)
  for(const pair of pairs)forecast[pair.j]=pair.pred
  const to=Math.min(d.idx.at(-1)!,Math.max(d.idx[0]+300,target+150))
  const from=Math.max(d.idx[0],to-300)
  const fraction=100*position/Math.max(1,pairs.length-1)
  return <>
    <Stats items={[
      ['Bán kính dải · m/s²','±'+fmt(q,4),count(band.cal_n)+' mốc xác thực · '+band.cal_driver],
      ['Độ phủ chuyến này',<span data-testid="trip-coverage">{pct(hits/pairs.length)}</span>,count(hits)+' / '+count(pairs.length)+' mốc'],
      ['Độ phủ tài xế '+band.driver,pct(band.coverage),'Tất cả chuyến · '+sec(h)],
      ['Độ phủ gộp',pct(pooled),'Mọi tài xế · '+sec(h)]
    ]}/>
    <Panel title="Dải dự báo gia tốc X" className="band-panel"
      desc={'Xem lại · LSTM 6 kênh · seed 42 · Bán kính lấy từ sai số xác thực trên '+band.cal_driver+'. Vạch dọc đánh dấu đích.'}
      action={<button className="plain" onClick={()=>setPosition(worst)}>Mốc sai số lớn nhất</button>}>
      <Plot name="Dải 90% và gia tốc X tại đích" height={250} now={target} from={from} to={to} spans={gaps(d.idx,from,to,d.seg)}
        layers={[
          {name:'Quan sát',color:blue,data:line(d.idx,d.signals[0],from,to,0,d.seg),point:[target,d.signals[0][j]]},
          {name:'Dự báo +'+sec(h),color:orange,dashed:true,radius:q,data:line(d.idx,forecast,from,to,0,d.seg),
            issuedAfter:h,symbol:'diamond',point:[target,pred]}
        ]}/>
      <div className="scrubber">
        <time>{clock(d.idx[pairs[0].j])}</time>
        <input aria-label="Chọn mốc đích" type="range" min={0} max={pairs.length-1} step={1} value={position}
          aria-valuetext={clock(target)} onChange={e=>setPosition(+e.target.value)}
          style={{background:'linear-gradient(to right, '+blue+' '+fraction+'%, #dce4f0 '+fraction+'%)'}}/>
        <time>{clock(d.idx[pairs.at(-1)!.j])}</time>
      </div>
      <div className="interval-readout" data-testid="band-target" data-origin={origin} data-target={target}>
        <span>Phát lúc <b>{clock(origin)}</b></span>
        <span>Đích · {label(d.label[j])} <b>{clock(target)}</b></span>
        <span>Dự báo <b>{fmt(pred,4)}</b></span>
        <span>Dải (m/s²) <b>[{fmt(pred-q,4)} · {fmt(pred+q,4)}]</b></span>
        <span>Quan sát <b>{fmt(d.signals[0][j],4)}</b></span>
        <span>Sai số tuyệt đối <b className={inBand?'good':'bad'}>{fmt(Math.abs(err),4)} · {inBand?'Trong dải':'Ngoài dải'}</b></span>
      </div>
      <div className="row event-cta">
        <p>Kéo thanh để chọn đích. Mở Phát lại để lùi về lúc phát và xem khi nào số đo xuất hiện.</p>
        <button className="link" onClick={()=>{state.setFcKey(key);state.go('replay',d.session,origin)}}>Phát lại từ lúc dự báo<ArrowRight size={16}/></button>
      </div>
    </Panel>
  </>
}
