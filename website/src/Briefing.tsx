import {useEffect,useRef,useState,type ReactNode} from 'react'
import {ArrowLeft,ArrowRight,ArrowUpRight,Expand,Info,List,Shrink,X} from 'lucide-react'
import {clock,count,fmt,label,load,pct,validate,type AppState,type Detail,type Extension} from './data'
import type {Lab} from './experiment'
import {attachSegments} from './extension'
import {extract,key,models,origin} from './guideFigures'
import {persist,usePreference} from './prefs'
import mark from './mark.svg'
import './briefing.css'

type Props={state:AppState;ext:Extension;lab:Lab;close:()=>void;advanced:()=>void}
type Panel='agenda'|'help'|'fullscreen'
type Example=NonNullable<ReturnType<typeof extract>>
const issue=clock(origin), target=clock(origin+10)
const demoName='20240730_Aggressive_ami_db_2_46680'
const titles=['Dữ liệu','Một dự báo','So sánh','Nhận dạng','Kết luận']
const questions=['Điện thoại ghi lại gì khi lái xe?','Sau một giây, gia tốc X là bao nhiêu?','Mô hình nào dự báo sát hơn?','Mô hình tìm được bao nhiêu sự kiện?','Khi phanh, dự báo còn đáng tin đến đâu?']
// Repeating a chapter advances the graph, without spending a separate page on controls.
const routes=[[0,1,1,2,2,3,4],[0,2,2,3,4]]
const axisName='Gia tốc X của điện thoại · m/s²'
const num=(n:number,p=3)=>fmt(n,p).replace('-','−')
const rate=(hits:number,n:number)=>n?pct(hits/n):'Chưa có dữ liệu'
const best=(v:number[])=>models[v.indexOf(Math.min(...v))]

function Caption({title,children}:{title:string;children:ReactNode}){
 return <div><h2>{title}</h2><div className="br-detail">{children}</div></div>
}
function Trace({detail,example,forecast}:{detail:Detail;example:Example;forecast:boolean}){
 const {i,pred,y}=example
 const svg=useRef<SVGSVGElement>(null)
 const [width,setWidth]=useState(520)
 useEffect(()=>{
   const watcher=new ResizeObserver(([entry])=>{if(entry.contentRect.width)setWidth(entry.contentRect.width)})
   watcher.observe(svg.current!)
   return ()=>watcher.disconnect()
 },[])
 // The interval after the origin stays blank until the presenter reveals it.
 const values=detail.signals[0].slice(i-49,i+(y!=null?11:1))
 const small=width<450, w=Math.max(width,214), h=small?219:263
 const left=small?26:36,right=w-(forecast?(small?27:36):10),bottom=h-36
 const x=(k:number)=>left+(right-left)*k/(forecast?59:49)
 const mapY=(a:number)=>33+(2-a)*(bottom-33)/10
 const ticks=forecast?(small?[0,23,49,59]:[0,16,32,49,59]):(small?[0,25,49]:[0,15,32,49])
 const desc='Gia tốc X lúc '+issue+' là '+num(values[49]!)+' m/s².'+
  (forecast?' Dự báo cho '+target+' là '+num(pred)+' m/s².':' Nhãn tại mốc này là '+label(detail.label[i])+'.')+
  (y==null?'':' Số đo tại đích là '+num(y)+' m/s².')
 return <>
  <div className="br-cap"><Caption title={axisName}>D1 · Chuyến {detail.session.split('_').at(-1)} · {y!=null?target:issue}</Caption>
   {!forecast&&<strong>RF · {label(detail.pred.RF?.[i])}</strong>}</div>
  <svg ref={svg} className="br-plot" role="img" aria-label={desc} viewBox={'0 0 '+w+' '+h} fontSize={small?13:16} fill="#405975" textAnchor="middle">
   {forecast&&<rect x={x(49)} y={33} width={right-x(49)} height={bottom-33} fill="#fbeadb"/>}
   {[-8,-6,-4,-2,0,2].map(n=><g key={n}>
    <line x1={left} x2={right} y1={mapY(n)} y2={mapY(n)} stroke={n?'#ccdaed':'#809db9'} strokeWidth={1.4}/>
    <text x={left-7} y={mapY(n)+5} textAnchor="end">{n}</text>
   </g>)}
   {ticks.map(k=><text key={k} x={x(k)} y={h-9} textAnchor={k===0?'start':k===49?'end':'middle'}>{clock(origin-49+k)}</text>)}
   <polyline fill="none" data-testid="brief-trace" stroke="#0955c9" strokeWidth="3.4" strokeLinejoin="round" points={values.map((v,k)=>x(k)+','+mapY(v!)).join(' ')}/>
   <line x1={x(49)} x2={x(49)} y1={32} y2={bottom} stroke="#16416d" strokeWidth={1.8} strokeDasharray="6 5"/>
   <text x={x(49)-6} y={19} textAnchor="end" fill="#123e73">{forecast?'Lúc phát':'Nhãn · '+label(detail.label[i])}</text>
   <circle cx={x(49)} cy={mapY(values[49]!)} r={5.5} fill="#0955c9" stroke="#fff" strokeWidth={2}/>
   {forecast&&<>
    <text x={right} y={19} fill="#9a4109">Đích</text>
    {y!=null&&<>
     <line x1={right} x2={right} y1={mapY(pred)} y2={mapY(y)} stroke="#9a4109" strokeDasharray="4 3" strokeWidth={2}/>
     <circle cx={right} cy={mapY(y)} r={5.5} fill="#0955c9" stroke="white" strokeWidth={2}/>
    </>}
    <rect x={-6} y={-6} width={12} height={12} transform={'translate('+right+','+mapY(pred)+') rotate(45)'} fill="#a74408" stroke="white"/>
   </>}
  </svg>
  <div className="br-legend"><span>Số đo sau lọc</span>{forecast?<span>Dự báo</span>:'10 mẫu mỗi giây'}</div>
 </>
}

function Scores({values,pooled,scale}:{values:number[];pooled:boolean;scale:number}){
 return <>
  <Caption title="Sai số RMSE · m/s²">Thanh ngắn hơn là tốt hơn.</Caption>
  <div className="br-columns">{values.map((v,i)=><div key={i} className={v===Math.min(...values)?'br-best':''}>
    <div className="br-pair"><span>{models[i]}</span><b>{fmt(v,4)}</b></div>
    <div className="br-track" aria-hidden="true"><i style={{width:(100*v/scale)+'%'}}/></div>
  </div>)}
   <div className="br-pair br-axis"><span>0</span><span>{fmt(scale,1)} m/s²</span></div>
  </div>
  <p className="br-note">{pooled?'Mỗi mốc':'Mỗi tài xế'} có trọng số như nhau.</p>
 </>
}
function Ratio({name,hits,n,unit,target=false,risk=false}:{name:string;hits:number;n:number;unit:string;target?:boolean;risk?:boolean}){
 return <div className={'br-ratio '+(risk?'br-risk':'')}>
  <div className="br-pair"><span>{name}</span><b>{rate(hits,n)}</b></div>
  <div className="br-track" aria-hidden="true"><i style={{width:(n?100*hits/n:0)+'%'}}/>{target&&<em/>}</div>
  <div className="br-detail">{count(hits)} / {count(n)} {unit}</div>
 </div>
}

export function Briefing({state,ext,lab,close,advanced}:Props){
 const [saved,setPos]=usePreference('brief.step',0)
 const [short,setShort]=usePreference('brief.short',false)
 const route=routes[Number(short)]
 const pos=Number.isSafeInteger(saved)&&saved>=0&&saved<route.length?saved:0
 const scene=route[pos], second=pos>0&&scene===route[pos-1]
 const menu=Array.from(new Set(route))
 const [panel,setPanel]=useState<Panel>('agenda')
 const [full,setFull]=useState(!!document.fullscreenElement)
 const [loaded,setLoaded]=useState<Detail>()
 const [failure,setFailure]=useState('')
 const popup=useRef<HTMLDialogElement>(null)
 const stepTitle=useRef<HTMLHeadingElement>(null)
 const {index}=state
 const session=index.sessions.find(s=>s.driver==='D1'&&s.session===demoName)
 const current=state.detail?.session===session?.session?state.detail:null
 const detail=current??loaded
 const example=detail&&extract(detail,scene===1&&second)
 const ready=detail&&example&&detail.signals[0].slice(example.i-49,example.i+1).every(Number.isFinite)
 const gap=second&&example&&(example.reason||detail?.signals[0].slice(example.i+1,example.i+11).some(v=>v==null))
 const unavailable=failure||(!session?'Thiếu chuyến minh họa.':detail&&!ready?'Thiếu lịch sử hoặc dự báo.':gap?'Thiếu số đo liên tục trong đoạn dự báo.':'')
 useEffect(()=>{
   if(!session||loaded||current||failure||scene>1)return
   const controller=new AbortController()
   load<Detail>(session.session,controller.signal).then(d=>{
     if(!controller.signal.aborted)setLoaded(attachSegments(validate(d,index,session),ext))
   }).catch(e=>{if(!controller.signal.aborted)setFailure(e.message)})
   return ()=>controller.abort()
 },[session,loaded,current,failure,scene,index,ext])
 const drivers=ext.drivers.All
 const tagged=index.sessions.filter(s=>s.annotated).length
 const rows=index.forecast.filter(r=>r.scenario==='All'&&r.h===10&&r.label===-2&&r.model==='AR')
 const n=rows.find(r=>r.driver==='Mean')?.n??ext.coverage[0][1]
 const d2=rows.find(r=>r.driver==='D2')?.n
 const held=lab.scores.find(r=>r.model==='ET-hold'&&r.driver==='All')!
 const rf=lab.scores.find(r=>r.model==='RF'&&r.driver==='All')!
 const {detected:hits,missed,false_alarms:unmatched}=held
 const total=hits+missed,reported=hits+unmatched
 const values=second?ext.rmse.pooled:ext.rmse.macro
 const scale=Math.max(.1,Math.ceil(Math.max(...ext.rmse.macro,...ext.rmse.pooled)*10)/10)
 const [[allHit,allN],[brakeHit,brakeN]]=ext.coverage
 const y=example?.y
 function move(direction:number){
   const dest=pos+direction
   setPos(dest<0||dest>=route.length?0:dest)
 }
 useEffect(()=>{
   function keys(ev:KeyboardEvent){
    if(ev.ctrlKey||ev.altKey||ev.shiftKey||ev.metaKey||ev.repeat||ev.defaultPrevented||document.querySelector('dialog[open]')||
      (ev.target as HTMLElement)?.closest?.('input,select,textarea,[contenteditable=true],[role=slider]'))return
    if(ev.key==='ArrowRight'||ev.key==='ArrowLeft'){
     ev.preventDefault()
     move(ev.key==='ArrowRight'?1:-1)
    }
   }
   window.addEventListener('keydown',keys)
   return ()=>window.removeEventListener('keydown',keys)
 })
 useEffect(()=>{
   if(!popup.current?.open)stepTitle.current?.focus({preventScroll:true})
   window.scrollTo(0,0)
 },[pos,scene])
 useEffect(()=>{
   const changed=()=>setFull(!!document.fullscreenElement)
   document.addEventListener('fullscreenchange',changed)
   return ()=>document.removeEventListener('fullscreenchange',changed)
 },[])
 function show(p:Panel){setPanel(p);popup.current?.showModal()}
 async function toggleFull(){
   try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}
   catch{show('fullscreen')}
 }
 function changeTime(fast:boolean){
   if(fast===short)return
   const newRoute=routes[Number(fast)]
   const match=newRoute.indexOf(scene)
   setShort(fast)
   setPos(match<0?newRoute.findIndex(ch=>ch>scene):match+Number(second))
 }
 function study(){
   popup.current?.close()
   persist('lab.section','Kết quả V2.3')
   persist('study.h',10);persist('study.scope',scene===2&&second?'All':'Mean');persist('study.driver','All')
   state.go('lab')
 }
 function evidence(){
   if(scene<=1){
     state.setFcKey(key)
     state.go('replay',demoName,origin+(scene===1&&second?10:0),'RF')
     persist('replay.pin.'+demoName,origin)
   }else if(scene===2){
     persist('compare.dimension','Mô hình');persist('compare.h',10);persist('compare.seed',-1)
     persist('compare.weight',second?'All':'Mean');persist('compare.driver',second?'All':'Mean')
     persist('compare.extra',false);state.go('compare')
   }else if(scene===3){
     persist('recognition.driver','All');persist('recognition.unit','Sự kiện')
     state.go('recognition',undefined,undefined,'ET-hold')
   }else{
     persist('lab.section','Dải dự báo');persist('lab.h',10)
     persist('lab.position.'+demoName+'.10',-1);state.setFcKey(key)
     state.go('lab',session?.session)
   }
 }
 const nextText=[short?'So sánh mô hình':'Xem dự báo',second?'So sánh mô hình':'Xem số đo sau 1 giây',second?'Xem nhận dạng':'Thử gộp các mốc','Đến kết luận','Về mở đầu'][scene]
 const lead=[
   <>Từ chuyển động của điện thoại, mô hình có nhận ra lúc xe phanh và dự báo được gia tốc sau một giây?</>,
   second&&y!=null&&!gap?<>{'Lúc '}<b>{target}</b>, điện thoại đo được <b>{num(y)} m/s²</b>. Mô hình đã dự báo {num(example!.pred)} m/s².</>:
     <>Lúc <b>{issue}</b>, LSTM dùng 50 mẫu gần nhất để dự báo cho <b>{target}</b>.</>,
   second?<>Khi gộp <b>{count(n)} mốc</b>, {d2?'tài xế D2 đóng góp '+rate(d2,n)+' số mốc và ảnh hưởng nhiều hơn đến kết quả.':'tài xế ghi nhiều mốc hơn có ảnh hưởng lớn hơn.'}</>:
     <>Tính sai số dự báo trước <b>1 giây</b> riêng cho từng tài xế, rồi lấy trung bình {drivers} người.</>,
   <>Trên {tagged} chuyến có nhãn, mô hình ET-hold tìm được <b>{hits} trong {total} sự kiện</b> tăng tốc, phanh và vào cua.</>,
   <>Trong tất cả các mốc, <b>{rate(allHit,allN)}</b> số đo nằm trong dải dự báo. Khi xét riêng mốc có nhãn phanh tại đích, tỷ lệ này là <b>{rate(brakeHit,brakeN)}</b>.</>
 ][scene]
 const answer=[
   <><strong className="br-scope">{index.sessions.length} chuyến · {drivers} người · 1 xe</strong>Chỉ {tagged} chuyến có nhãn sự kiện.</>,
   unavailable||(!example?'Đang đọc dự báo…':second&&example.error!=null?
      <><strong>Lệch {num(example.error)} <small>m/s²</small></strong>Đây là sai số của một lần dự báo.</>:
      <><strong className="br-pred">{num(example.pred)} <small>m/s²</small></strong>Hình thoi màu cam là dự báo tại đích.</>),
   <><strong>{best(values)}</strong>Sai số thấp nhất trong ba mô hình khi {second?'gộp tất cả các mốc.':'tính đều từng người.'}</>,
   <><strong>{missed} lần bỏ sót</strong>Còn {unmatched} lần mô hình báo nhưng không ghép được với nhãn.</>,
   <><strong className="br-scope">Cần thử trên xe khác</strong>Cả {drivers} người đều lái cùng một xe. Kết quả hiện tại chưa đủ để dùng làm cảnh báo.</>
 ][scene]
 const qa=[
   ['Vì sao chỉ chấm nhận dạng trên '+tagged+' chuyến?',
    'Để chấm dự báo cần đủ lịch sử và số đo ở đích. Để chấm nhận dạng còn cần nhãn tham chiếu. Chỉ '+tagged+' chuyến lái gấp có nhãn. Không thể mặc định các chuyến khác là lái bình thường.',
    'Ở 10 Hz, mỗi giây có 10 mẫu. Nhận dạng dùng 20 mẫu gần nhất, cập nhật mỗi 0,2 giây. Gia tốc X còn phụ thuộc hướng điện thoại và trọng lực. Chỉ nhìn giá trị âm chưa đủ để kết luận xe phanh.'],
   ['Mô hình biết gì lúc phát dự báo?',
    'LSTM sáu kênh, seed 42, dùng 50 mẫu của gia tốc kế và con quay hồi chuyển đến '+issue+'. Giữ giá trị cuối chỉ cần một mẫu, AR dùng số mẫu theo bậc đã chọn. Tất cả được chấm trên các mốc có đủ 50 mẫu.',
    unavailable||(!example?'Đang tải ví dụ.':y==null?'Dự báo cho '+target+' là '+num(example.pred,4)+' m/s². Đến mốc đó mới được đối chiếu số đo.':
     'Dự báo '+num(example.pred,4)+' m/s² và số đo '+num(y,4)+' m/s². Tính độ lớn chênh lệch trước khi làm tròn được '+num(example.error!,4)+' m/s². Nhãn lúc phát là '+label(detail?.label[example.i])+', tại đích là '+label(detail?.label[example.i+10])+'.')],
   ['Vì sao thứ hạng có thể đổi?',
    'RMSE là căn bậc hai của trung bình bình phương sai số. Lỗi lớn có ảnh hưởng mạnh. Tính đều theo người là lấy trung bình RMSE của từng người, còn gộp mốc là tính một RMSE trên mọi sai số.',
    'Mỗi lượt có ba người để học, một người xác thực và một người kiểm thử. Với LSTM, tính riêng cho seed 42, 43, 44 rồi bình quân. '+(d2?'D2 đóng góp '+count(d2)+' / '+count(n)+' mốc.':'')],
   ['Thế nào là một lần khớp?',
    'Hai đoạn cùng lớp trong cùng chuyến và vùng chấm phải có thời lượng giao chia cho thời lượng hợp từ 30% trở lên. Mỗi đoạn chỉ ghép một lần.',
    'Tỷ lệ tìm thấy (Recall) = '+hits+' / '+total+'. Tỷ lệ báo đúng (Precision) = '+hits+' / '+reported+'. Random Forest ghép được '+rf.detected+' sự kiện với '+rf.false_alarms+' báo nhầm. ET-hold dùng lại bộ dữ liệu đã khảo sát, nên kết quả có tính thăm dò.'],
   ['Dải 90% có ý nghĩa gì?',
    'Lấy phân vị 90% của sai số tuyệt đối trên người xác thực. Cộng và trừ giá trị này vào dự báo để tạo dải. Chỉ dùng nhãn phanh ở thời điểm đích để đánh giá.',
    'Độ phủ chung là '+fmt(100*allHit/allN,2)+'%, riêng mốc phanh là '+fmt(100*brakeHit/brakeN,2)+'%. Một lần phanh có thể kéo dài nhiều mốc. Đây là tỷ lệ theo mốc.']
 ][scene]
 const panelTitle=panel==='agenda'?'Nội dung':panel==='fullscreen'?'Toàn màn hình':qa[0]
 return <main className="br-page" data-testid="brief" data-step={pos} data-scene={scene} data-short={String(short)}>
   <div className="br-wrap">
    <header className="br-head">
     <div className="br-brand"><img width={35} height={35} src={mark} alt=""/>Driving Behavior</div>
     <div className="br-actions">
      <button data-testid="brief-agenda" className="br-menu" onClick={()=>show('agenda')} aria-label="Nội dung và thời lượng" aria-haspopup="dialog"><List/><span>Nội dung</span></button>
      {document.fullscreenEnabled&&<button className="br-icon" data-testid="brief-full" title={full?'Thoát toàn màn hình':'Toàn màn hình'} aria-label={full?'Thoát toàn màn hình':'Toàn màn hình'} onClick={toggleFull}>{full?<Shrink/>:<Expand/>}</button>}
      <button className="br-icon" data-testid="brief-close" title="Thoát trình bày" aria-label="Thoát trình bày" onClick={close}><X/></button>
     </div>
    </header>
    <section className="br-stage">
      <div className="br-copy" aria-live="polite" aria-atomic="true">
       <div className="br-topic">{menu.indexOf(scene)+1} / {menu.length} · {titles[scene]}{!scene?' · Q-Motion':''}</div>
       <h1 tabIndex={-1} ref={stepTitle}>{questions[scene]}</h1>
       <p className="br-lead">{lead}</p>
       <div data-testid="brief-answer" className="br-answer">{answer}</div>
      </div>
      <div className="br-figure">
       {scene<=1&&(detail&&example&&ready&&!unavailable?
         <Trace detail={detail} example={example} forecast={scene===1}/>:
         <div role="status">{unavailable||'Đang tải tín hiệu…'}{failure&&<button onClick={()=>setFailure('')}>Thử lại</button>}</div>)}
       {scene===2&&<Scores values={values} pooled={second} scale={scale}/>}
       {scene===3&&<>
        <Caption title={'Cùng '+hits+' lần khớp, hai cách tính'}>ET-hold · Thí nghiệm thăm dò</Caption>
        <Ratio name="Trong số sự kiện có nhãn" hits={hits} n={total} unit="sự kiện được tìm thấy"/>
        <Ratio name="Trong số lần mô hình báo" hits={hits} n={reported} unit="lần báo khớp với nhãn"/>
        <p className="br-note">Chỉ tính trên {fmt(ext.scoredMinutes,3)} phút đủ điều kiện chấm.</p>
       </>}
       {scene===4&&<>
        <Caption title="Số đo nằm trong dải dự báo">LSTM 6 kênh · Dự báo trước 1 giây · Seed 42</Caption>
        <Ratio name="Tất cả các mốc" hits={allHit} n={allN} unit="mốc" target/>
        <Ratio name="Đích có nhãn phanh" hits={brakeHit} n={brakeN} unit="mốc" target risk/>
        <p className="br-note">Vạch đứt là mục tiêu hiệu chỉnh 90%.</p>
       </>}
      </div>
    </section>
    <div className="br-nav">
     <div className="br-actions br-tools">
      <button data-testid="brief-details" aria-haspopup="dialog" onClick={()=>show('help')}><Info/>Giải thích</button>
      <button data-testid="brief-evidence" disabled={scene<=1&&(!ready||!!unavailable)} onClick={evidence}>Xem chi tiết<ArrowUpRight/></button>
     </div>
     <div className="br-actions br-move">
      <div className="br-progress" aria-hidden="true">{menu.map(i=><i key={i} className={i<=scene?'br-past':''}/>)}</div>
      <button data-testid="brief-back" className="br-icon" aria-label="Quay lại" title="Quay lại" disabled={!pos} onClick={()=>move(-1)}><ArrowLeft/></button>
      <button data-testid="brief-next" className="br-next" onClick={()=>move(1)}>{nextText}<ArrowRight/></button>
     </div>
    </div>
   </div>
   <dialog ref={popup} aria-labelledby="br-dialog-title">
    <div className="br-head"><h2 id="br-dialog-title">{panelTitle}</h2>
     <button className="br-icon" data-testid="brief-dismiss" aria-label="Đóng" onClick={()=>popup.current?.close()}><X/></button></div>
    {panel==='agenda'&&<>
      <div className="br-actions br-switch">
       <button data-testid="brief-180" aria-pressed={!short} onClick={()=>changeTime(false)}>3 phút</button>
       <button data-testid="brief-90" aria-pressed={short} onClick={()=>changeTime(true)}>90 giây</button>
      </div>
      {menu.map((ch,i)=><button key={ch} data-testid={'brief-jump-'+ch} className="br-jump" aria-current={ch===scene?'step':undefined} onClick={()=>{popup.current?.close();setPos(route.indexOf(ch))}}><b>0{i+1}</b>{titles[ch]}</button>)}
      <button className="br-more" data-testid="brief-study" onClick={study}>Thí nghiệm GRU và XGBoost<ArrowUpRight/></button>
      <button className="br-more" data-testid="brief-advanced" onClick={()=>{popup.current?.close();advanced()}}>Phân tích chi tiết<ArrowUpRight/></button>
    </>}
    {panel==='help'&&<><p>{qa[1]}</p><p>{qa[2]}</p>
      {(scene===2||scene===3)&&<button className="br-more" data-testid="brief-study-qa" onClick={study}>
        {scene===2?'So sánh thêm với GRU':'Xem kết quả khi đổi sang XGBoost'}<ArrowUpRight/></button>}
    </>}
    {panel==='fullscreen'&&<p>Trình duyệt không cho phép bật chế độ này. Trên máy tính, bạn có thể bấm F11.</p>}
   </dialog>
 </main>
}

