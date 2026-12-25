import {useEffect,useRef,useState,type ReactNode} from 'react'
import {ArrowLeft,ArrowRight,ArrowUpRight,Clock3,Info,X,RotateCcw,CornerDownLeft} from 'lucide-react'
import {type AppState,type Extension,type Detail,load,validate,count,fmt,clock,pct,label} from './data'
import {type Lab} from './experiment'
import {attachSegments} from './extension'
import {persist,usePreference} from './prefs'
import {Term} from './glossary'
import {Blank,Tabs} from './ui'
import {Signal,Errors,Overlap,Scores,Cover,extract,origin,key,models} from './guideFigures'
import mark from './mark.svg'

const routes=[[0,2,4,6],[0,1,2,3,4,6],[0,1,2,3,4,5,6],[0,1,2,3,4,5,6]]
const durations=['90 giây','3 phút','5 phút','8 phút']
const chapters=['Mở bài','Một dự báo','So sánh sai số','Ghép đoạn phanh','Nhận dạng','Độ phủ','Kết luận']
const headlines=['Điện thoại ghi lại điều gì khi lái xe?','Sau một giây, gia tốc X sẽ là bao nhiêu?','Cách tính có làm đổi mô hình đứng đầu?','Vì sao đã báo phanh mà vẫn tính bỏ sót?','Tìm thêm sự kiện thì phải đánh đổi điều gì?','Khi phanh, dải dự báo còn đáng tin đến đâu?','Điều gì đã được kiểm chứng?']
const topics=['Q-Motion V1 · Hai câu hỏi nghiên cứu','D1 · Chuyến 46680 · LSTM 6 kênh · Seed 42','Dự báo sau 1 giây · 5 tài xế','D1 · Chuyến 46680 · Xem lại một sự kiện khác','Nhận dạng · Chuyến có nhãn · Thăm dò','LSTM 6 kênh · Seed 42 · Dự báo sau 1 giây','Kết luận · Phạm vi một xe']
const terms=[
 [['label','Nhãn'],['split','Chia theo người']], [['axis','Trục X'],['horizon','Mốc đích'],['lstm','LSTM']],
 [['rmse','RMSE'],['ar','AR'],['pooled','Giải thích cách gộp']], [['iou','IoU'],['rf','RF'],['et-hold','ET-hold']],
 [['macro-f1','Macro-F1'],['false-hour','Báo nhầm/giờ']], [['coverage','Độ phủ'],['seed','Seed']], [['split','Tập kiểm thử'],['gain','Giảm lỗi']]
]
export function Presentation({state,lab,ext,close}:{state:AppState;lab:Lab;ext:Extension;close:()=>void}){
 const [scene,setScene]=usePreference<number>('scene',0)
 const [route,setRoute]=usePreference<number>('duration',1)
 const [shown,setShown]=usePreference('show.reveal',false)
 const [pooled,setPooled]=usePreference('show.pooled',false)
 const [overlay,setOverlay]=usePreference('show.overlay','Tắt')
 const [panel,selectPanel]=useState<'route'|'detail'>('route')
 const dialog=useRef<HTMLDialogElement>(null),heading=useRef<HTMLHeadingElement>(null)
 const [detail,setDetail]=useState<Detail>()
 const [error,setError]=useState('')
 const session=state.index.sessions.find(s=>s.session.endsWith('_46680')&&s.driver==='D1')!
 const driverCount=ext.drivers.All
 const rows=state.index.forecast.filter(f=>f.h===10&&f.label===-2&&f.scenario==='All'&&f.model==='AR')
 const n=rows.find(r=>r.driver==='Mean')!.n
 const tagged=state.index.sessions.filter(s=>s.annotated)
 const score=(m:string)=>lab.scores.find(r=>r.model===m&&r.driver==='All')!
 const held=score('ET-hold'),rf=score('RF')
 const total=held.detected+held.missed,reports=held.detected+held.false_alarms
 const rmse=pooled?ext.rmse.pooled:ext.rmse.macro
 const [ref,short,long]=ext.intervals
 const union=(pair:number[])=>Math.max(ref[1],pair[1])-Math.min(ref[0],pair[0])
 const intersection=(pair:number[])=>Math.min(ref[1],pair[1])-Math.max(ref[0],pair[0])
 const coverage=ext.coverage.map(([hits,m])=>fmt(hits/m*100,2)+'%')
 const example=detail&&extract(detail,shown)
 const itinerary=routes[route]??routes[1]
 useEffect(()=>{
  if(scene!==1||detail)return
  const controller=new AbortController()
  load<Detail>(session.session,controller.signal).then(d=>{
    if(!controller.signal.aborted){
      const checked=attachSegments(validate(d,state.index,session),ext)
      if(!extract(checked))throw Error('Ví dụ thiếu lịch sử hoặc dự báo.')
      setDetail(checked)
    }
  }).catch(e=>{if(!controller.signal.aborted)setError(e.message)})
  return ()=>controller.abort()
 },[session,scene,ext,state.index,detail])
 function jump(i:number){
  if(i<0||i>6)return
  if(i!==scene&&i===1)setShown(false)
  setScene(i)
 }
 function step(direction:number){
  const next=direction>0?itinerary.find(i=>i>scene):[...itinerary].reverse().find(i=>i<scene)
  if(next!=null)jump(next)
 }
 useEffect(()=>{
  const keys=(e:KeyboardEvent)=>{
   if(e.altKey||e.metaKey||e.ctrlKey||e.repeat||document.querySelector('dialog[open]')||
     (e.target as HTMLElement).closest('input,select,textarea,[role=slider],[contenteditable=true]'))return
   if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();step(e.key==='ArrowRight'?1:-1)}
  }
  window.addEventListener('keydown',keys);return ()=>window.removeEventListener('keydown',keys)
 })
 useEffect(()=>{heading.current?.focus({preventScroll:true});window.scrollTo(0,0)},[scene])
 function modal(p:'route'|'detail'){selectPanel(p);dialog.current?.showModal()}
 function evidence(){
  if(scene===1){
   state.setFcKey(key);state.go('replay',session.session,origin+(shown?10:0),'RF')
   persist('replay.pin.'+session.session,origin)
  }else if(scene===2){
   persist('compare.dimension','Mô hình');persist('compare.h',10);persist('compare.seed',-1)
   persist('compare.weight',pooled?'All':'Mean');persist('compare.driver',pooled?'All':'Mean');persist('compare.extra',false);state.go('compare')
  }else if(scene===3){
   persist('lab.driver','D1');persist('lab.section','Nhận dạng');persist('lab.model','ET-hold');persist('lab.baseline','RF')
   persist('lab.kind',2);persist('lab.filter','Khác đối chứng');persist('lab.event',0)
   state.go('lab',session.session,Math.round(ref[0]*10),'ET-hold')
  }else if(scene===4){
   persist('recognition.driver','All');persist('recognition.unit','Sự kiện')
   state.go('recognition',undefined,undefined,'ET-hold')
  }else if(scene===5){
   persist('lab.section','Dải dự báo');persist('lab.h',10);persist('lab.position.'+session.session+'.10',-1);state.setFcKey(key);state.go('lab',session.session)
  }else state.go('overview')
 }
 const hints=[
  'Một chuỗi gồm số đo nối tiếp theo thời gian. Hãy tách tín hiệu máy ghi được và những đoạn đã có người chú thích.',
  shown?'Đọc hai điểm tại cùng mốc đích. Độ dài đoạn thẳng đứng là độ lớn sai số.':'Trục ngang là thời gian, trục dọc là gia tốc. Đường xanh là số đo. Hình thoi là dự báo sau vạch dọc một giây.',
  'Thanh càng ngắn, sai số càng nhỏ. RMSE phạt nặng những lần lệch lớn. Hãy đổi cách tính để so thứ hạng.',
  'Chọn phần giao rồi phần hợp. IoU là thời lượng chung chia cho tổng thời gian có ít nhất một đoạn. Ngưỡng ghép là 30%.',
  'Đọc ngang từng hàng. So số lần ghép đúng với số lần báo không khớp nhãn. Macro-F1 kết hợp tỷ lệ báo đúng và tỷ lệ tìm được theo lớp.',
  'Thanh cho biết tỷ lệ số đo thật nằm giữa hai biên. Vạch đứt là mục tiêu khi hiệu chỉnh trên người xác thực.',
  'Các thử nghiệm bổ sung dùng lại năm người đã xem kết quả. Mỗi người được giữ riêng để kiểm thử một lần.'
 ]
 const detailText=[
  'Dữ liệu cảm biến dùng để nhận dạng hành động hiện tại và dự báo gia tốc X sau một giây.',
  shown&&example?.reason?'Thiếu số đo hoặc mốc đích nằm ngoài đoạn dự báo.':shown&&example?'Số đo sau một giây là '+fmt(example.y,4)+' m/s². Sai số được tính trước khi làm tròn. Nhãn khi dự báo là '+label(detail?.label[example.i])+', tại đích là '+label(detail?.label[example.i+10])+'.':'LSTM dùng 50 mẫu gần nhất trên sáu kênh. Hình thoi biểu diễn giá trị dự báo.',
  'Trong ba mô hình, '+models[ext.rmse.macro.indexOf(Math.min(...ext.rmse.macro))]+' đứng đầu khi tính đều từng người. Khi gộp mọi mốc, '+models[ext.rmse.pooled.indexOf(Math.min(...ext.rmse.pooled))]+' có RMSE nhỏ nhất. Điểm LSTM là trung bình của ba lần học với seed 42, 43 và 44.',
  'RF có báo phanh nhưng chỉ trùng '+fmt(intersection(short),1)+' giây. Đoạn thật không ghép được tạo ra một bỏ sót. Đoạn báo không ghép được cũng bị tính là một báo nhầm.',
  'So với RF, ET-hold tìm thêm '+(held.detected-rf.detected)+' sự kiện và báo nhầm thêm '+(held.false_alarms-rf.false_alarms)+' lần. Cần đọc cả hai số trước khi chọn mô hình.',
  'Trên mọi mốc, dải phủ '+coverage[0]+'. Khi chỉ xét mốc có nhãn phanh tại đích, tỷ lệ còn '+coverage[1]+'. Một lần phanh có thể gồm nhiều mốc.',
  'Kết quả cho thấy khả năng dự báo tín hiệu ngắn hạn. Với nhận dạng, cần giảm báo nhầm và đánh giá trên người và xe mới trước khi đề xuất dùng cho cảnh báo.'
 ]
 const questions=[
  ['Vì sao chỉ một phần dữ liệu có thể chấm nhận dạng?','Để chấm sự kiện cần nhãn tham chiếu. Dự báo chỉ cần số đo thật tại đích và đủ lịch sử ở cùng đoạn.'],
  ['Giá trị X âm có nghĩa là xe đang phanh?','Chưa đủ cơ sở. Trục X thuộc điện thoại và còn chịu ảnh hưởng của hướng đặt máy và trọng lực.'],
  ['Vì sao hai thứ hạng khác nhau?','D2 góp '+count(rows.find(r=>r.driver==='D2')!.n)+' trong '+count(n)+' mốc. Cách gộp theo mốc làm tăng trọng số của người ghi nhiều dữ liệu.'],
  ['Đạt IoU có đồng nghĩa phát hiện ngay?','Không. ET-hold bắt đầu trễ '+fmt(long[0]-ref[0],1)+' giây. IoU đo phần chồng lấn của cả hai đoạn.'],
  ['Macro-F1 có phải tỷ lệ đúng?','Không. Lấy F1 từng lớp có nhãn thật, bình quân theo lớp rồi theo người. Tính gộp sự kiện sẽ cho kết quả khác.'],
  ['Vì sao độ phủ chung ít phản ánh lúc phanh?','Chỉ '+fmt(100*ext.coverage[1][1]/ext.coverage[0][1],2)+'% số mốc dự báo có nhãn phanh tại đích. Nhiều chuyến thiếu nhãn nên chưa biết tỷ lệ phanh thực tế.'],
  ['Vì sao phải thử trên xe mới?','Năm tài xế cùng sử dụng một xe. Đổi xe và cách gắn máy có thể làm thay đổi tín hiệu.']
 ]
 const extra:Record<number,string>={
   2:'Mỗi lượt dành ba người để học, một người để xác thực và một người khác để kiểm thử. Chia ngẫu nhiên cửa sổ có thể đưa các mẫu chồng lấn vào hai tập.',
   3:'Ngưỡng phát của ET và ET-hold có thể khác nhau. Khi dùng cùng ngưỡng trên xác thực, Macro-F1 trung bình thay đổi từ '+fmt(ext.shared.reduce((s,v)=>s+v.et,0)/ext.shared.length,4)+' lên '+fmt(ext.shared.reduce((s,v)=>s+v.hold,0)/ext.shared.length,4)+'. Đây là phép kiểm tra bổ sung.',
   5:'Tại mỗi lượt và khoảng dự báo, lấy phân vị 90% của sai số tuyệt đối trên người xác thực, rồi cộng và trừ bán kính ấy vào dự báo trên người kiểm thử. Không thể hứa dải phủ 90% trong mọi tình huống.'
 }

 function explanation():[ReactNode,ReactNode]{
   switch(scene){
    case 1:return shown&&example?.reason?[example.reason,'Chỉ tính sai số nếu mốc đích có số đo trong cùng đoạn.']:shown&&example?[<>Lệch {fmt(example.error,4)} <small>m/s²</small></>,<>Số đo tại {clock(origin+10)} là <b>{fmt(example.y,4)} m/s²</b>. Đây là sai số tuyệt đối của một dự báo, tính trước khi làm tròn.</>]:
     [example?<>{fmt(example.pred,4)} <small>m/s²</small></>:'Đang đọc…',<>Phát lúc <b>{clock(origin)}</b> cho <b>{clock(origin+10)}</b>. Phải đến đích mới tính được sai số.</>]
    case 2:return [models[rmse.indexOf(Math.min(...rmse))],pooled?'Sai số thấp nhất khi mỗi mốc có trọng số bằng nhau. Người có nhiều mốc ảnh hưởng lớn hơn.':'Sai số thấp nhất khi mỗi tài xế có trọng số bằng nhau, dù số mốc của từng người khác nhau.']
    case 3:return [<>RF · {fmt(short[2]*100,1)}%</>,<>RF chỉ trùng {fmt(intersection(short),1)} trên {fmt(union(short),1)} giây, nên hụt ngưỡng. ET-hold đạt {fmt(intersection(long),1)} / {fmt(union(long),1)} = {fmt(long[2]*100,1)}%, dù báo trễ {fmt(long[0]-ref[0],1)} giây.</>]
    case 4:return ['ET-hold',<>Tìm được <b>{held.detected} / {total}</b> sự kiện ({pct(held.detected/total)}). Trong <b>{reports}</b> lần báo, chỉ <b>{held.detected}</b> lần đúng ({pct(held.detected/reports)}). Bỏ sót {held.missed} sự kiện.</>]
    case 5:return [coverage[1],<>Khi phanh, hơn một nửa số đo nằm ngoài dải. Độ phủ chung {coverage[0]} che khuất điểm yếu này.</>]
    case 6:return ['Một xe',<>Cần kiểm chứng trên xe mới và giảm báo nhầm trước khi đề xuất ứng dụng cảnh báo.</>]
    default:return [driverCount+' tài xế',<>Cùng một xe. Chỉ {tagged.length} chuyến lái gấp có nhãn. Không thể mặc định những chuyến thiếu nhãn là lái bình thường.</>]
   }
 }
 const [metric,lesson]=explanation()
 const figures=[
   <div className="g-opening">
    <div><b>{state.index.sessions.length} chuyến · Dự báo</b><h2>Sau một giây, gia tốc X của điện thoại thay đổi thế nào?</h2><p>So dự báo với số đo thực tại cùng thời điểm.</p></div>
    <div><b>{tagged.length} chuyến có nhãn · Nhận dạng</b><h2>Mô hình tìm được bao nhiêu lần tăng tốc, phanh và vào cua?</h2><p>Đối chiếu {total} sự kiện và đếm số lần báo nhầm.</p></div>
   </div>,
   detail&&example?<Signal detail={detail} shown={shown&&!example.reason}/>:<Blank text={error||'Đang đọc đoạn ghi…'} busy={!error}/>,
   <Errors values={rmse} pooled={pooled} toggle={setPooled} n={n}/>,
   <Overlap ext={ext} mode={overlay} set={setOverlay}/>,
   <Scores lab={lab} ext={ext}/>,<Cover ext={ext}/>,
   <div className="g-opening">
    <div><b>Dự báo sau 1 giây · RMSE trung bình người</b><h2>LSTM {fmt(ext.rmse.macro[0],4)} so với giữ nguyên {fmt(ext.rmse.macro[2],4)} m/s²</h2><p>Gộp mốc thì AR có sai số thấp nhất trong ba mô hình so sánh.</p></div>
    <div><b>Nhận dạng · ET-hold</b><h2>{held.detected} / {total} sự kiện được ghép đúng</h2><p>Còn {held.false_alarms} lần báo không ghép được với nhãn trong {fmt(ext.scoredMinutes,3)} phút chấm.</p></div>
   </div>]
 const changeRoute=(i:number)=>{
   setRoute(i)
   if(!routes[i].includes(scene))jump(routes[i].find(j=>j>scene)??6)
   dialog.current?.close()
 }
 return <div className="guide">
  <header className="g-toolbar"><div className="g-wrap">
   <button className="g-logo" onClick={close} aria-label="Về tổng quan"><img src={mark} width={32} alt=""/>Driving Behavior</button>
   <div className="g-actions"><button onClick={()=>modal('route')} data-testid="duration"><Clock3 size={18}/>Lộ trình · {durations[route]}</button><Term className="g-word"/><button onClick={close} aria-label="Thoát trình bày"><X size={21}/></button></div>
  </div></header>
  <main className="g-wrap" data-scene={scene}>
    <nav className="g-steps" aria-label="Chọn cảnh">{chapters.slice(1,6).map((v,k)=>
      <button key={v} data-testid={'scene-'+(k+1)} aria-label={'Cảnh '+(k+1)+' · '+v} aria-current={scene===k+1?'step':undefined} className={itinerary.includes(k+1)?'included':''} onClick={()=>jump(k+1)}><b>{k+1}</b><span>{v}</span></button>
    )}</nav>
    <div className="g-topic">{topics[scene]}{scene===1&&<time data-testid="show-clock">{clock(origin+(shown?10:0))}</time>}</div>
    <h1 tabIndex={-1} ref={heading}>{headlines[scene]}</h1>
    <section className="g-body">
     <div className="g-figure">{figures[scene]}</div>
     <aside>
       <h2>{scene===0?'Phạm vi dữ liệu':scene===6?'Giới hạn':'Cách đọc'}</h2>
       <p>{hints[scene]}</p>
       <div className="g-read" aria-live="polite"><strong>{metric}</strong><p>{lesson}</p></div>
       {scene===1&&example&&<button data-testid="reveal" className="primary" onClick={()=>setShown(!shown)}>{shown?'Tua về lúc phát':'Xem thực tế'}{shown?<RotateCcw size={17}/>:<ArrowRight size={17}/>}</button>}
       <div className="g-terms">{terms[scene].map(([id,name])=><Term key={id} id={id}>{name}</Term>)}</div>
     </aside>
    </section>
    <div className="g-control">
      <div className="g-actions">
       <button className="plain" onClick={()=>modal('detail')}><Info size={17}/>Giải thích</button>
       <button data-testid="evidence" onClick={evidence}>Xem chi tiết<ArrowUpRight size={16}/></button>
      </div>
      <div className="g-actions">
       {scene!==6&&<button onClick={()=>jump(6)}>Đến kết luận</button>}
       <button className="plain" title="Quay lại" aria-label="Quay lại" onClick={()=>scene===0?close():step(-1)}><ArrowLeft size={18}/></button>
       <button className="primary" data-testid="next" onClick={()=>scene===6?close():step(1)}>{scene===6?'Về tổng quan':scene===0?'Bắt đầu':'Tiếp theo'}{scene===6?<CornerDownLeft size={18}/>:<ArrowRight size={18}/>}</button>
      </div>
    </div>
    <p className="g-source">Q-Motion V1 · {driverCount} tài xế cùng một xe · {state.index.sessions.length} chuyến, {tagged.length} có nhãn · {ext.base_run} và {ext.run_id} (thăm dò)</p>
   </main>
   <dialog ref={dialog} className="help lex" aria-label={panel==='route'?'Chọn lộ trình':'Giải thích'}>
    <header><h2>{panel==='route'?'Chọn lộ trình':'Giải thích · '+chapters[scene]}</h2><button className="icon-button" aria-label="Đóng" onClick={()=>dialog.current?.close()}><X/></button></header>
    {panel==='route'?<>
     {routes.map((r,i)=><button key={i} className="lex-item" data-testid={'plan-'+i} onClick={()=>changeRoute(i)}>
      <b>{durations[i]} · Cảnh {r.slice(1,-1).join(' → ')}</b><small>{['Hai kết quả chính','Thêm hai ví dụ cụ thể','Đủ năm cảnh','Phân tích sâu ở mục 2, 3 và 5'][i]}</small></button>)}
    </>:<>
      <p className="meaning">{detailText[scene]}</p><h3>{questions[scene][0]}</h3><p>{questions[scene][1]}</p>
      {route===3&&extra[scene]&&<><h3>Phương pháp</h3><p>{extra[scene]}</p></>}
    </>}
   </dialog>
 </div>
}
