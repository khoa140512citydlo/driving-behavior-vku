import {useCallback,useEffect,useRef,useState} from 'react'
import {createRoot} from 'react-dom/client'
import {Activity,ArrowLeftRight,ArrowUpRight,AudioLines,ChartColumn,ChartNoAxesCombined,ChevronRight,CircleHelp,Database,FlaskConical,LayoutDashboard,Menu,MonitorPlay,ScanLine,X} from 'lucide-react'
import {getKey,load,titles,validate,type AppState,type Detail,type Index,type Page} from './data'
import {Overview,Explore,SeriesAnalysis} from './overview'
import {Compare,Forecast,Recognition} from './results'
import {Replay} from './replay'
import {loadExperiment,withExperiment,type Lab} from './experiment'
import {Experiments} from './lab'
import {Blank} from './ui'
import '@fontsource-variable/manrope'
import {Term,Glossary,pause} from './glossary'
import {attachSegments,extension} from './extension'
import {usePreference,preference,persist} from './prefs'
import {Presentation} from './presentation'
import {addGruForecast,addGruScores} from './gru23'
import {Story24,resetStory} from './Story24'
import {ModelComparison} from './ModelComparison'
import {Briefing} from './Briefing'
import './theme.css'
import './v22.css'
import './v23.css'
import mark from './mark.svg'

const pages={overview:Overview,explore:Explore,analysis:SeriesAnalysis,recognition:Recognition,forecast:Forecast,compare:Compare,replay:Replay,lab:Experiments}
const icons={overview:LayoutDashboard,explore:AudioLines,analysis:Activity,recognition:ScanLine,forecast:ChartNoAxesCombined,compare:ArrowLeftRight,replay:MonitorPlay,lab:FlaskConical}
const navGroups:[string,Page[]][]=[['Dữ liệu',['overview','explore','analysis']],['Thực nghiệm',['recognition','forecast','compare','lab']],['Trình diễn',['replay']]]
type View=Page|'present'|'brief'|'story'|'models'
function currentPage(lab?:Lab):View {
  const name=location.hash.slice(1)
  if((!name||name==='story')&&lab)return 'story'
  if((name==='present'||name==='brief'||name==='models')&&lab)return name
  if(name==='study'&&lab)return 'lab'
  if(name==='lab'&&!lab)return 'overview'
  return Object.hasOwn(pages,name)?name as Page:'overview'
}
function Root(){
  const [index,setIndex]=useState<Index>()
  const [lab,setLab]=useState<Lab>()
  const [error,setError]=useState('')
  useEffect(()=>{
    const controller=new AbortController()
    load<Index>('index',controller.signal).then(async i=>{
      if(!i.run_id||!i.sessions?.length)throw Error('Chưa có phiên hợp lệ trong danh mục.')
      const experiment=await loadExperiment(i,controller.signal)
      const ext=await extension(i,experiment,controller.signal)
      if(controller.signal.aborted)return
      const merged=ext?{...i,ext,recognition:i.recognition.concat(ext.recognition),examples:i.examples.concat(ext.examples)}:i
      const ready=await addGruScores(merged,controller.signal)
      if(controller.signal.aborted)return
      setLab(ext?experiment:undefined)
      setIndex(ready)
    }).catch(e=>{if(!controller.signal.aborted)setError(e.message)})
    return ()=>controller.abort()
  },[])
  return index?<Application index={index} lab={lab}/>:<main className="waiting"><img src={mark} width={44} height={44} alt=""/><h1>Driving Behavior</h1>
    <Blank busy={!error} text={error||'Đang mở danh mục Q-Motion…'}/>
    {error&&<button className="primary" onClick={()=>location.reload()}>Tải lại dữ liệu</button>}</main>
}
function Application({index,lab}:{index:Index;lab?:Lab}){
  const brake=index.examples.find(e=>e.kind==='brake')
  const first=index.sessions.find(s=>s.session===brake?.session)??index.sessions.find(s=>s.events>0)??index.sessions[0]
  const [view,setView]=useState<View>(()=>currentPage(lab))
  const page=view==='story'||view==='present'||view==='brief'||view==='models'?'overview':view
  const modelOrigin=useRef<'story'|'research'|undefined>(undefined)
  const [selected,setSelected]=usePreference('session',first.session)
  const session=index.sessions.find(s=>s.session===selected)??first
  const anchor=index.examples.find(e=>e.session===session.session&&e.kind==='brake')?.idx??100
  const [tick,updateTick]=usePreference('time.'+session.session,anchor)
  const [detail,setDetail]=useState<Detail|null>(null)
  const [chosen,setClassifier]=usePreference('classifier',brake?.model??'RF')
  const classifier=index.recognition.some(r=>r.model===chosen)?chosen:'RF'
  const [fcKey,setFcKey]=usePreference('forecast','LSTM-6:42:10')
  const [error,setError]=useState('')
  const [message,notify]=useState('')
  const [open,setOpen]=useState(false)
  const [returnTo,setReturnTo]=usePreference('from.show',false)
  const [returnStory,setReturnStory]=usePreference('from.story',false)
  const [returnBrief,setReturnBrief]=usePreference('from.brief',false)
  const info=useRef<HTMLDialogElement>(null)
  const menu=useRef<HTMLDialogElement>(null)
  const pageRef=useRef<HTMLElement>(null)
  const setTick=useCallback((n:number)=>updateTick(n),[updateTick])
  function navigate(dest:View){
    if(location.hash!=='#'+dest)location.hash=dest
    setView(dest);setOpen(false)
  }
  function story(fresh=false){
    if(!lab)return
    pause()
    if(fresh)resetStory()
    setReturnTo(false);setReturnBrief(false);setReturnStory(false);navigate('story')
  }
  function present(fresh=false){
    if(!lab)return
    pause()
    if(fresh){persist('scene',0);persist('show.reveal',false);persist('show.pooled',false);persist('show.overlay','Tắt')}
    setReturnTo(false);setReturnBrief(false);setReturnStory(false);navigate('present')
  }
  function brief(fresh=false){
    if(!lab)return
    pause()
    if(fresh){persist('brief.step',0);persist('brief.short',false)}
    setReturnTo(false);setReturnBrief(false);setReturnStory(false);navigate('brief')
  }
  function closeShow(){
    setReturnBrief(false);setReturnTo(false);setReturnStory(false);navigate('overview')
  }
  const go=useCallback<AppState['go']>((dest,name,t,clf)=>{
    if(dest==='lab'&&!lab){notify('Thiếu dữ liệu thí nghiệm. Hãy chọn một trang khác.');return}
    const next=name?index.sessions.find(s=>s.session===name):session
    if(!next||!Object.hasOwn(pages,dest)){notify('Liên kết không hợp lệ. Hãy chọn lại chuyến đi.');return}
    if(clf&&!index.recognition.some(r=>r.model===clf)){notify('Chưa có mô hình này trong bản dữ liệu.');return}
    if(next!==session){setSelected(next.session);setDetail(null);setError('')}
    if(t!=null){
      persist('time.'+next.session,t)
      if(dest==='replay'){
        persist('replay.mode.'+next.session,'step')
        persist('replay.pin.'+next.session,t)
      }
    }
    if(clf)setClassifier(clf)
    if(view==='present'||view==='brief'||view==='story'){
      setReturnTo(true);setReturnBrief(view==='brief');setReturnStory(view==='story')
    }
    notify('');navigate(dest)
  },[index,lab,session,view,setReturnTo,setReturnBrief,setReturnStory,setClassifier,setSelected])
  useEffect(()=>{
    const handle=(event?:HashChangeEvent)=>{
      const name=location.hash.slice(1)
      const target=currentPage(lab)
      if(target==='models'&&event){
        const previous=new URL(event.oldURL).hash
        modelOrigin.current=previous===''||previous==='#story'?'story':'research'
        setOpen(false)
        pause()
      }
      if(name==='study'&&lab){
        persist('lab.section','Kết quả V2.3')
        history.replaceState(null,'','#lab')
      }else if(name&&target!==name)notify('Không mở được liên kết này. Hãy chọn một trang có sẵn.')
      setView(target)
    }
    handle()
    window.addEventListener('hashchange',handle)
    return ()=>window.removeEventListener('hashchange',handle)
  },[lab])
  useEffect(()=>{
    if(open){pause();menu.current?.showModal()}
    else menu.current?.close()
  },[open])
  useEffect(()=>{
    if(view==='models')return
    document.title=(view==='story'?'Từ điện thoại đến hành vi lái xe':view==='brief'?'Trình bày nhanh':view==='present'?'Trình bày chi tiết':titles[page])+' · Driving Behavior V2.4'
    window.scrollTo(0,0)
    pageRef.current?.focus({preventScroll:true})
  },[view,page])
  useEffect(()=>{
    const controller=new AbortController()
    load<Detail>(encodeURIComponent(session.session),controller.signal).then(async d=>{
      if(controller.signal.aborted)return
      const base=attachSegments(withExperiment(validate(d,index,session),lab),index.ext)
      const next=await addGruForecast(base,index,controller.signal)
      if(controller.signal.aborted)return
      setDetail(next)
      const k=preference('forecast','LSTM-6:42:10')
      const alt=getKey(Object.keys(next.forecast),k)
      if(alt&&alt!==k){notify('Chuyến này thiếu cấu hình '+k+'. Đang hiển thị '+alt+'.');setFcKey(alt)}
      const moment=preference('time.'+session.session,anchor)
      if(moment<0||moment>session.duration*10||!Number.isSafeInteger(moment)){
        setTick(anchor);notify('Mốc nằm ngoài chuyến. Đã trở về mốc minh họa.')
      }
      if(chosen!==classifier||selected!==session.session)notify('Lựa chọn cũ không có trong bản này. Hãy kiểm tra lại chuyến và bộ nhận dạng.')
    }).catch(e=>{if(!controller.signal.aborted)setError(e.message)})
    return ()=>controller.abort()
  },[index,session,lab])
  const state:AppState={index,lab,session,tick,setTick,detail:detail?.session===session.session?detail:null,error,go,classifier,setClassifier,fcKey,setFcKey,present:()=>present(true),brief:()=>brief(true),story:()=>story(true)}
  const [scene]=usePreference<number>('scene',0)
  if(view==='models'&&lab)return <ModelComparison origin={modelOrigin.current}/>
  if(view==='story'&&lab&&index.ext)return <Story24 state={state}/>
  if(view==='brief'&&lab&&index.ext)return <Briefing state={state} ext={index.ext} lab={lab} close={closeShow} advanced={()=>present(true)}/>
  if(view==='present'&&lab&&index.ext)return <>
    <Presentation state={state} ext={index.ext} lab={lab} close={closeShow}/>
    <Glossary go={go} blocked={scene===1} lab/>
  </>
  const Page=pages[page]
  const sidebar=<>
    <div className="brand"><img src={mark} alt="" width={34} height={34}/><span>Driving Behavior</span>
      <button className="icon-button mobile" onClick={()=>setOpen(false)} aria-label="Đóng điều hướng"><X/></button></div>
    <nav aria-label="Điều hướng">{navGroups.map(([name,items])=><div className="nav-group" key={name}>
      <h2>{name}</h2>
      {lab&&items.includes('compare')&&<a href="#models" data-testid="nav-models"><ChartColumn size={19}/>So sánh mô hình</a>}
      {items.filter(id=>id!=='lab'||lab).map(id=>{const Icon=icons[id];return <a key={id} href={'#'+id} data-testid={'nav-'+id}
        aria-current={id===page?'page':undefined} onClick={e=>{if(!e.ctrlKey&&!e.metaKey){e.preventDefault();go(id)}}}>
        <Icon size={19}/>{titles[id]}</a>})}</div>)}
    </nav>
    <div className="nav-bottom">
      <button onClick={()=>{pause();setOpen(false);info.current?.showModal()}}><CircleHelp size={18}/>Phương pháp</button>
      <div className="local-data"><Database size={18}/><div><b>Q-Motion V1</b><span>Ngoại tuyến · V2.4</span></div></div>
    </div>
  </>
  return <>
    <a href="#content" className="skip" onClick={e=>{e.preventDefault();pageRef.current?.focus()}}>Đi đến nội dung</a>
    <aside className="sidebar">{sidebar}</aside>
    <dialog ref={menu} className="drawer" onClose={()=>setOpen(false)} aria-label="Điều hướng di động">{open&&sidebar}</dialog>
    <div className="workspace">
      <div className="topbar">
        <button className="icon-button mobile" onClick={()=>setOpen(true)} aria-expanded={open} aria-label="Mở điều hướng"><Menu/></button>
        <div className="crumb"><span>Phân tích chuỗi thời gian</span><ChevronRight size={15}/><b>{titles[page]}</b></div>
        <div className="top-tools">{lab&&<button className="link" data-testid="resume-show" onClick={()=>!returnTo||returnStory?story():returnBrief?brief():present()}><MonitorPlay size={18}/>{returnTo?'Về bài trình bày':'Trình bày'}</button>}
        <Term className="link"/>
        <button className="run-tag" onClick={()=>{pause();info.current?.showModal()}} title={index.run_id}><span className={index.smoke?'amber':''}/>{index.smoke?'Chạy thử':'Kết quả kiểm thử'}<ArrowUpRight size={14}/></button></div>
      </div>
      <main id="content" ref={pageRef} tabIndex={-1} className={'screen-'+page}>
        {index.smoke&&<div className="dev-note">Bản chạy thử trên dữ liệu phát triển. Các chỉ số chưa phải kết quả đánh giá chính thức.</div>}
        {!lab&&!index.smoke&&<p className="dev-note" role="status">Thiếu dữ liệu bổ sung tương thích. Bảy trang gốc vẫn hoạt động. Trình bày và thí nghiệm tạm ẩn.</p>}
        {message&&<p className="dev-note" role="status">{message} <button className="link" onClick={()=>notify('')}>Đã hiểu</button></p>}
        <Page state={state}/>
        <footer><span>Q-Motion V1 · Mariana Fernandes và cộng sự · CC BY-NC 4.0</span><span>Lần chạy {index.run_id}{lab?' · '+lab.run_id:''}</span></footer>
      </main>
    </div>
    <Glossary go={go} blocked={page==='replay'} lab={!!lab}/>
    <dialog ref={info} className="help" aria-labelledby="help-title">
      <header><h2 id="help-title">Phương pháp và nguồn dữ liệu</h2><button aria-label="Đóng" className="icon-button" onClick={()=>info.current?.close()}><X/></button></header>
      <p>Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động</p>
      <h3>Dữ liệu</h3>
      <p>Mariana Fernandes và cộng sự, Q-Motion V1, DOI 10.17632/p5376m6xfc.1, CC BY-NC 4.0. Tín hiệu điện thoại được đồng bộ từ quá khứ, lọc thông thấp 3 Hz và ghi trên lưới 10 Hz.</p>
      <h3>Vì sao chọn 10 Hz và cửa sổ 2 hoặc 5 giây?</h3>
      <p>Cứ 0,1 giây có một mốc để so các cảm biến. Ở 10 Hz, giới hạn Nyquist là 5 Hz. Bộ lọc 3 Hz giảm thành phần biến thiên nhanh trước khi lấy mẫu lại. Lọc chỉ dùng hiện tại và quá khứ nên có thể làm trễ, làm thấp đỉnh và tăng tương quan giữa các mốc gần nhau.</p>
      <p>Nhận dạng dùng 20 mẫu (2 giây) để mô tả chuyển động gần nhất, cập nhật sau mỗi 0,2 giây. LSTM trong so sánh chính dùng 50 mẫu (5 giây) để có thêm bối cảnh trước khi dự báo. Đây là lựa chọn của giao thức. Thử lịch sử 2, 5 và 10 giây trên tập xác thực chỉ giúp đánh giá độ nhạy với lựa chọn này.</p>
      <h3>Đánh giá</h3>
      <p>{index.smoke?'Bản chạy thử chỉ dùng dữ liệu phát triển.':'Mỗi lượt giữ riêng một tài xế để kiểm thử và một người khác để xác thực. Tất cả chuyến đi của một người nằm cùng tập trong lượt đó.'} Những cửa sổ chồng lấn có liên hệ với nhau. Dữ liệu một xe chưa chứng minh kết quả sẽ giữ nguyên trên xe khác.</p>
      <h3>Chú thích</h3>
      <p>Chỉ xét các phiên có cột event. Một mốc là nền khi event ghi chuỗi None và driving_behaviour đồng thời ghi normal. Chú thích có thể chưa bao phủ hết tình huống thực tế. Những vùng chưa xác định được giữ riêng.</p>
      <h3>Cách đọc kết quả</h3>
      <p>Đích dự báo là gia tốc trục X điện thoại sau lọc, có ảnh hưởng của trọng lực. Nhãn dùng để phân tích sai số sau đánh giá. Dấu gạch ngang biểu thị chỉ số hoặc mẫu chưa có. Các mốc thời gian tính từ đầu phiên theo phút, giây và phần mười giây.</p>
      <h3>Vì sao tách theo tài xế?</h3><p>Các cửa sổ liền nhau dùng phần lớn mẫu giống nhau. Trong mỗi lượt, 3 người để học, 1 người để chọn cấu hình và 1 người để kiểm thử. Mỗi người là người kiểm thử đúng một lần.</p>
      <p>Giao diện V2.4 · Nguồn <code>{index.run_id}</code>{lab?' và '+lab.run_id+' (thăm dò)':''}</p>
    </dialog>
  </>
}
createRoot(document.getElementById('root')!).render(<Root/>)
