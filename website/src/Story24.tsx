import {useEffect,useRef,useState} from 'react'
import {ArrowLeft,ArrowRight,ArrowUpRight,BookOpen,ChartColumn,CheckCircle2,CircleX,Expand,FlaskConical,Info,List,Pause,Play,RotateCcw,Shrink,X} from 'lucide-react'
import {ModelComparison} from './ModelComparison'
import {clock,count,fmt,modelName,type AppState} from './data'
import {usePreference} from './prefs'
import {CarScene,PhoneAxes} from './DriveIllustrations'
import {brake,clipNames,EventBars,labelAt,lesson as d,ModelBars,numberText,Trace24,type Clip} from './StoryCharts'
import {chapters,evidence,nextActions,project,prompts,resetStory,sequence} from './storyGuide'
import mark from './mark.svg'
import './story24.css'

export {resetStory}
type DialogName='list'|'about'|'fullscreen'
const sensorIndex=brake.tick-brake.first
const value=brake.x[sensorIndex+10]
const gru=d.ranking.find(r=>r.model==='GRU-6')!
const lstm=d.ranking.find(r=>r.model==='LSTM-6')!
const lessonName=(name:string)=>name==='Persistence'?'Giữ số đo cuối':modelName(name)

function Sensors({spin,change}:{spin:boolean;change:(n:number)=>void}){
  const values=spin?[brake.gx,brake.gy,brake.gz]:[brake.x,brake.y,brake.z]
  return <>
    <div className="t24-options" role="group" aria-label="Hai cảm biến">
      <button onClick={()=>change(1)} aria-pressed={!spin}>Gia tốc kế</button>
      <button onClick={()=>change(2)} aria-pressed={spin}>Con quay hồi chuyển</button>
    </div>
    <p className="t24-lead">{spin?'Khi xe vào cua, điện thoại xoay theo. Cảm biến này đo tốc độ xoay quanh ba trục.':'Khi xe phanh, vận tốc thay đổi. Gia tốc kế ghi lại chuyển động theo ba trục và cả ảnh hưởng của trọng lực.'}</p>
    <div className="t24-sample">
      <p>Google Pixel 6 · {clock(brake.tick)} · {spin?'rad/s':'m/s²'}</p>
      <div>{values.map((a,i)=><span key={i}><b>{'XYZ'[i]}</b>{numberText(a[sensorIndex],spin?4:3)}</span>)}</div>
    </div>
    <p className="t24-small">{spin?<>Xếp sáu số đo ở từng mốc theo thứ tự thời gian, ta có <strong>chuỗi thời gian</strong>.</>:<>Hai cảm biến × ba trục = <strong>sáu kênh dữ liệu.</strong></>}</p>
  </>
}

function KindPicker({kind,select,extra=false}:{kind:string;select:(k:string)=>void;extra?:boolean}){
  const names=extra?['brake','accel','turn','miss']:['brake','accel','turn']
  return <div role="group" className="t24-options" aria-label="Chọn ví dụ">
    {names.map(k=><button key={k} data-testid={'story-kind-'+k} aria-pressed={k===kind} onClick={()=>select(k)}>{clipNames[k]}</button>)}
  </div>
}
function LiveAnswer({clip,tick}:{clip:Clip;tick:number}){
  const i=tick-clip.first,rf=clip.rf[i],truth=clip.truth[i]
  const same=rf===truth,Icon=same?CheckCircle2:CircleX
  return <div className="t24-answer" data-correct={same}>
    <div><span>AI nhận dạng</span><b data-testid="story-rf">{labelAt(rf)}</b></div>
    <div><span>Nhãn thực tế</span><b data-testid="story-truth">{labelAt(truth)}</b></div>
    <strong data-testid="story-verdict"><Icon size={22}/>{same?'Khớp tại mốc này':'Chưa khớp tại mốc này'}</strong>
  </div>
}

function LiveTrace({clip,tick,setTick,playing,play}:{clip:Clip;tick:number;setTick:(n:number)=>void;playing:boolean;play:(v:boolean)=>void}){
  const min=clip.tick-20
  function toggle(){
    if(!playing&&tick>=clip.tick)setTick(min)
    play(!playing)
  }
  return <>
    <Trace24 clip={clip} mode="live" tick={tick}/>
    <div className="t24-player">
      <button aria-label={playing?'Tạm dừng':'Phát lại đoạn'} className="t24-round" onClick={toggle} data-testid="story-play">
        {playing?<Pause size={20} fill="currentColor"/>:<Play size={20} fill="currentColor"/>}
      </button>
      <input type="range" min={min} max={clip.tick} step="2" value={tick} aria-label="Tua giữa các lần nhận dạng" data-testid="story-seek"
        aria-valuetext={clock(tick)} onChange={e=>{play(false);setTick(Number(e.target.value))}}/>
      <strong data-testid="story-clock">{clock(tick)}</strong>
    </div>
    <p className="t24-mini">Chuyến 46680 · Phát chậm 0,5× · Mỗi 0,2 giây có một dự đoán.</p>
  </>
}

function Conclusion(){
  return <div className="t24-end">
    <div><span>01</span><div><h2>Ứng dụng</h2><p>Xem lại hành trình và tìm những đoạn có thể đã phanh, tăng tốc hoặc vào cua.</p></div></div>
    <div><span>02</span><div><h2>Giới hạn</h2><p>Cả {d.drivers} tài xế đều lái cùng một xe. Cách đặt điện thoại cũng ảnh hưởng đến số đo.</p></div></div>
    <div><span>03</span><div><h2>Bước tiếp theo</h2><p>Thu thêm các lần phanh, rồi kiểm tra trên người lái và xe mới.</p></div></div>
  </div>
}

// The portable file has no research router. Keep its one extra page bookmarkable too.
export function StandaloneStory(){
  const [models,setModels]=useState(location.hash==='#models')
  const [fromStory,setFromStory]=useState(false)
  useEffect(()=>{
    function route(){
      setFromStory(true)
      setModels(location.hash==='#models')
    }
    window.addEventListener('hashchange',route)
    return ()=>window.removeEventListener('hashchange',route)
  },[])
  return models?<ModelComparison origin={fromStory?'story':undefined}/>:<Story24/>
}

export function Story24({state}:{state?:AppState}){
  const [stored,setStep]=usePreference('story.step',0)
  const [choice,setChoice]=usePreference('story.kind','brake')
  const [saved,setTick]=usePreference('story.tick',brake.tick)
  const [playing,play]=useState(false)
  const [full,setFull]=useState(!!document.fullscreenElement)
  const [panel,setPanel]=useState<DialogName>('list')
  const popup=useRef<HTMLDialogElement>(null),heading=useRef<HTMLHeadingElement>(null)
  const step=Number.isInteger(stored)&&stored>=0&&stored<sequence.length?stored:0
  const chapter=sequence[step],spin=step===2,shown=step===6
  const clip=d.clips.find(c=>c.kind===choice&&(step===4||choice!=='miss'))??brake
  const tick=(saved>=clip.tick-20&&saved<=clip.tick&&(clip.tick-saved)%2===0)?saved:clip.tick
  const question=step===8?'Bao nhiêu lần báo là đúng?':prompts[chapter]
  function select(k:string){
    const c=d.clips.find(a=>a.kind===k)??brake
    play(false);setChoice(c.kind);setTick(c.tick)
  }
  function change(n:number){
    play(false)
    if(n>=sequence.length){resetStory();return}
    if(n<0)return
    if(n===3&&choice==='miss')select('brake')
    setStep(n)
  }
  function show(name:DialogName){
    play(false);setPanel(name);popup.current?.showModal()
  }
  async function fullscreen(){
    try{
      if(document.fullscreenElement)await document.exitFullscreen()
      else await document.documentElement.requestFullscreen()
    }catch{show('fullscreen')}
  }
  useEffect(()=>{
    if(!playing||step!==4)return
    if(tick>=clip.tick){play(false);return}
    const id=window.setTimeout(()=>setTick(tick+2),400)
    return ()=>window.clearTimeout(id)
  },[playing,step,tick,clip,setTick])
  useEffect(()=>{
    function onFull(){setFull(!!document.fullscreenElement)}
    function onVisibility(){if(document.hidden)play(false)}
    document.addEventListener('fullscreenchange',onFull);document.addEventListener('visibilitychange',onVisibility)
    return ()=>{document.removeEventListener('fullscreenchange',onFull);document.removeEventListener('visibilitychange',onVisibility)}
  },[])
  useEffect(()=>{
    const keys=(e:KeyboardEvent)=>{
      if(e.defaultPrevented||e.repeat||e.ctrlKey||e.altKey||e.shiftKey||e.metaKey||popup.current?.open||
        (e.target as HTMLElement)?.closest('input,select,textarea,[contenteditable=true]'))return
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();change(step+(e.key==='ArrowRight'?1:-1))
      }
    }
    window.addEventListener('keydown',keys)
    return ()=>window.removeEventListener('keydown',keys)
  })
  useEffect(()=>{
    if(!popup.current?.open)heading.current?.focus({preventScroll:true})
    window.scrollTo(0,0)
  },[step])
  const panelTitle={list:'Mục lục',about:'Thông tin đề tài',fullscreen:'Toàn màn hình'}[panel]
  const copy=[
    <>
      <p className="t24-lead">Google Pixel 6 ghi lại chuyển động của xe điện Citroën Ami bằng hai cảm biến.</p>
      <div className="t24-goals">
        <div><b>01</b><span>Nhận dạng phanh, tăng tốc và vào cua.</span></div>
        <div><b>02</b><span>Dự báo gia tốc của điện thoại sau 1 giây.</span></div>
      </div>
    </>,
    <Sensors spin={spin} change={change}/>,
    <>
      <p className="t24-lead">Q-Motion có <b>{d.annotated} chuyến ghi rõ thời điểm</b> phanh, tăng tốc hoặc vào cua.</p>
      <dl className="t24-stats">
        {[[d.drivers,'tài xế'],[d.trips,'chuyến đi'],[fmt(d.hours),'giờ tín hiệu'],[d.events,'sự kiện có nhãn']].map(([n,l])=><div key={l}><dt>{l}</dt><dd>{n}</dd></div>)}
      </dl>
      <p className="t24-small">Cả {d.trips} chuyến đều có số đo để kiểm tra dự báo.</p>
    </>,
    <>
      <p className="t24-lead">Random Forest nhận dạng hành động từ <b>2 giây gần nhất</b> trên cả sáu kênh.</p>
      <LiveAnswer clip={clip} tick={tick}/>
      <p className="t24-small">{[clip.truth[tick-clip.first],clip.rf[tick-clip.first]].includes(0)?'“Nền” là lúc lái bình thường.':'Đường xanh biểu diễn một trong sáu kênh.'}</p>
    </>,
    <>
      <p className="t24-lead">Lúc <b>{clock(brake.tick)}</b>, mô hình LSTM dùng 5 giây vừa qua để dự báo cho <b>{clock(brake.tick+10)}</b>.</p>
      <div className="t24-values">
        <div><span>Dự báo</span><b data-testid="story-pred">{numberText(d.prediction)}</b></div>
        {shown&&<div><span>Đo được</span><b data-testid="story-observed">{numberText(value)}</b></div>}
      </div>
      {shown?<p className="t24-key" data-testid="story-error">Lệch {numberText(Math.abs(value-d.prediction))} m/s²</p>:
        <p className="t24-small">Hình thoi cam là dự báo gia tốc X (m/s²).</p>}
      {shown&&<p className="t24-small">Đây là sai số của một lần dự báo.</p>}
    </>,
    step===7?<><p className="t24-lead">So sánh trên cùng <b>{count(d.n)} mốc</b>, dự báo trước 1 giây. Tính sai số riêng cho từng người, rồi lấy trung bình {d.drivers} người.</p>
      <p className="t24-key">{lessonName(d.ranking[0].model)}</p>
      <p className="t24-small">Sai số thấp hơn LSTM 6 kênh <b>{fmt(100*(1-gru.rmse/lstm.rmse))}%</b>. Chênh lệch nhỏ, cần thử thêm trên người mới.</p></>:
    <><p className="t24-lead">ET-hold ghép các dự đoán liên tiếp thành <b>từng sự kiện</b> rồi đối chiếu với nhãn.</p>
      <p className="t24-key">{d.events-d.detected} sự kiện bị bỏ sót</p>
      <p className="t24-small">{d.alarms-d.detected} lần báo không khớp với sự kiện có nhãn.</p></>,
    <>
      <p className="t24-key">Chưa đủ tin cậy.</p>
      <p className="t24-lead">Điện thoại giúp nhận ra một số hành động và dự báo gia tốc trong thời gian ngắn. Số lần báo nhầm vẫn còn cao.</p>
      <p className="t24-small">Dữ liệu Q-Motion V1 · Mariana Fernandes và cộng sự</p>
    </>
  ][chapter]
  return <main className="t24" data-testid="story" data-step={step} data-chapter={chapter} data-standalone={!state}>
    <div className="t24-wrap">
      <div className="t24-top">
        <button className="t24-identity" onClick={()=>show('about')} data-testid="story-about" aria-label="Driving Behavior" title="Thông tin đề tài">
          <img src={mark} width="36" height="36" alt=""/><span>Driving Behavior</span>
        </button>
        <div className="t24-tools">
          <button className="t24-models" data-testid="story-models" aria-label="So sánh mô hình"
            onClick={()=>{play(false);location.hash='models'}}><ChartColumn/><span>So sánh mô hình</span></button>
          <button aria-label="Mục lục" data-testid="story-menu" onClick={()=>show('list')}><List/><span>Mục lục</span></button>
          {state?<button data-testid="story-research" aria-label="Nghiên cứu" onClick={()=>state.go('overview')}><FlaskConical/><span>Nghiên cứu</span></button>:
            <button onClick={()=>show('about')} aria-label="Thông tin đề tài"><Info/><span>Đề tài</span></button>}
          <button className="t24-outline" data-testid="story-full" onClick={fullscreen} aria-label={full?'Thoát toàn màn hình':'Toàn màn hình'} title="Toàn màn hình">
            {full?<Shrink/>:<Expand/>}
          </button>
        </div>
      </div>
      <div className="t24-stage" key={chapter}>
        <section className="t24-copy" aria-labelledby="story-title">
          <div className="t24-label"><span>0{chapter+1} / 07</span><i/>{chapters[chapter]}</div>
          <h1 ref={heading} tabIndex={-1} id="story-title">{question}</h1>
          {copy}
        </section>
        <div className="t24-media">
          {chapter===0&&<CarScene/>}
          {chapter===1&&<PhoneAxes mode={spin?'gyro':'acc'}/>}
          {chapter===2&&<>
            <KindPicker kind={clip.kind} select={select}/>
            <Trace24 mode="record" clip={clip}/>
            <p className="t24-mini">Sau xử lý, mỗi giây có 10 mốc đo.</p>
          </>}
          {chapter===3&&<>
            <KindPicker kind={clip.kind} select={select} extra/>
            <LiveTrace clip={clip} tick={tick} setTick={setTick} playing={playing} play={play}/>
          </>}
          {chapter===4&&<Trace24 clip={brake} mode={shown?'show':'predict'}/>}
          {chapter===5&&<>
            <div className="t24-options" role="group" aria-label="Bài toán">
              <button onClick={()=>change(7)} aria-pressed={step===7}>Dự báo</button>
              <button onClick={()=>change(8)} aria-pressed={step===8}>Nhận dạng</button>
            </div>
            {step===7?<ModelBars/>:<EventBars/>}
          </>}
          {chapter===6&&<Conclusion/>}
        </div>
      </div>
      <div className="t24-bottom">
        {state&&chapter>0&&<button className="t24-detail" data-testid="story-evidence" onClick={()=>evidence(state,step,clip,tick)}>Xem chi tiết<ArrowUpRight/></button>}
        <div className="t24-moves">
          <div className="t24-track" aria-hidden="true">{chapters.map((n,i)=><i key={n} className={i<=chapter?'t24-on':''}/>)}</div>
          <button data-testid="story-back" className="t24-outline" disabled={step===0} aria-label="Quay lại" onClick={()=>change(step-1)}><ArrowLeft/></button>
          <button data-testid="story-next" className="t24-next" onClick={()=>change(step+1)}>{nextActions[step]}{chapter===6?<RotateCcw/>:<ArrowRight/>}</button>
        </div>
      </div>
    </div>
    <dialog ref={popup} aria-labelledby="t24-dialog">
      <div className="t24-dialog-row"><h2 id="t24-dialog">{panelTitle}</h2>
        <button aria-label="Đóng" data-testid="story-close" className="t24-outline" onClick={()=>popup.current?.close()}><X/></button></div>
      {panel==='list'&&<>
        <div className="t24-index">{chapters.map((ch,i)=>
          <button key={ch} onClick={()=>{popup.current?.close();change(sequence.indexOf(i))}}
            className={i===chapter?'t24-selected':''} aria-current={i===chapter?'step':undefined} data-testid={'story-jump-'+i}><b>0{i+1}</b>{ch}<ArrowRight/></button>)}</div>
        <div className="t24-extras">
          <button onClick={()=>show('about')}><BookOpen/>Đề tài và nguồn</button>
          {state&&<button onClick={()=>{popup.current?.close();state.brief()}}>Bản 3 phút / 90 giây<ArrowUpRight/></button>}
        </div>
      </>}
      {panel==='about'&&<>
        <p><b>{project}</b></p>
        <p>Q-Motion V1 · Điện thoại Google Pixel 6 trên xe điện Citroën Ami tại Matosinhos, Bồ Đào Nha. Vị trí điện thoại trong hình chỉ để minh họa.</p>
        <p>Mariana Fernandes và cộng sự · DOI 10.17632/p5376m6xfc.1 · CC BY-NC 4.0</p>
        <p className="t24-mini">Số đo đã qua xử lý. Các dự đoán được tính trước.</p>
      </>}
      {panel==='fullscreen'&&<p>Trình duyệt chưa cho phép toàn màn hình. Bạn có thể dùng phím F11 trên máy tính.</p>}
    </dialog>
  </main>
}
