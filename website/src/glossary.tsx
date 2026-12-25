import {useEffect,useRef,useState,type ReactNode} from 'react'
import {ArrowLeft,ArrowUpRight,BookOpen,Search,X} from 'lucide-react'
import words from '../../planning/v2.2/sources/terms.vi.json'
import {titles,type Page} from './data'

export function pause(){document.dispatchEvent(new Event('v22:pause'))}
export function Term({id='',children,className='definition'}:{id?:string;children?:ReactNode;className?:string}){
 return <button type="button" className={className} aria-haspopup="dialog" onClick={()=>{
   pause();document.dispatchEvent(new CustomEvent('v22:term',{detail:id}))
 }}>{children??<><BookOpen size={18}/>Thuật ngữ</>}</button>
}
const fold=(v:string)=>v.normalize('NFD').toLowerCase().replace(/[\u0300-\u036f]/g,'').replaceAll('đ','d').replace(/[^a-z0-9]/g,'')
function link(id:string):Page{
 if(['rolling','stationarity','difference','acf','pacf','adf','kpss','psd','ccf','pelt'].includes(id))return 'analysis'
 if(['et','et-hold','coverage','false-hour','delay','iou'].includes(id))return 'lab'
 if(['lr','rf','window','event','accuracy','precision','recall','macro-f1'].includes(id))return 'recognition'
 if(['axis','hz','filter','label'].includes(id))return 'explore'
 if(['horizon','lstm','mae','seed'].includes(id))return 'forecast'
 return id==='split'?'overview':'compare'
}
export function Glossary({go,blocked,lab}:{go:(p:Page)=>void;blocked:boolean;lab:boolean}){
 const ref=useRef<HTMLDialogElement>(null)
 const [term,setTerm]=useState(''),[query,setQuery]=useState('')
 const [visible,setVisible]=useState(false)
 const focus=useRef<HTMLElement|null>(null)
 useEffect(()=>{
   const show=(e:Event)=>{
     focus.current=document.activeElement as HTMLElement
     setVisible(true);setTerm((e as CustomEvent<string>).detail);setQuery('')
     ref.current?.showModal()
   }
   document.addEventListener('v22:term',show)
   return ()=>document.removeEventListener('v22:term',show)
 },[])
 const current=words.find(w=>w.id===term)
 const dest=link(term)
 const matches=words.filter(t=>fold([t.id,t.name,t.group,t.meaning].join(' ')).includes(fold(query)))
 useEffect(()=>{
   if(!visible)return
   const box=ref.current!
   box.scrollTop=0;box.querySelector<HTMLElement>(current?'header button':'input')?.focus()
 },[term,visible,current])
 return <dialog className="help lex" ref={ref} aria-labelledby="lex-title" onCancel={()=>ref.current?.close()} onClose={()=>{
   setVisible(false);focus.current?.focus({preventScroll:true})
 }} onKeyDown={e=>{if(e.key==='Escape'){e.preventDefault();ref.current?.close()}}}>
   <header><h2 id="lex-title">{current?.name??words.length+' thuật ngữ'}</h2><button className="icon-button" aria-label="Đóng từ điển" onClick={()=>ref.current?.close()}><X/></button></header>
   {visible&&(current?<article>
    <p className="meaning">{current.meaning}</p>
    <h3>Cách đọc và tính</h3><p>{current.how}</p>
    <h3>Ví dụ minh họa riêng</h3><p>{blocked?'Đang mô phỏng tuần tự. Ví dụ lấy từ toàn chuyến được ẩn để tránh tiết lộ kết quả tương lai. Mở trang bằng chứng khi muốn xem lại.':current.example}</p>
    <h3 className="bad">Điểm dễ nhầm</h3><p>{blocked&&current.id==='et-hold'?'Quy tắc giữ trạng thái có thể kéo dài đoạn báo. Cần đối chiếu sau khi sự kiện kết thúc.':current.caution}</p>
    <div className="row"><button className="plain" onClick={()=>setTerm('')}><ArrowLeft size={16}/>Tra tiếp</button>
      {dest!=='lab'||lab?<button className="primary" onClick={()=>{ref.current?.close();go(dest)}}>{titles[dest]}<ArrowUpRight size={16}/></button>:<span>Thiếu dữ liệu thí nghiệm.</span>}</div>
   </article>:<>
     <label className="lex-search"><Search size={19}/><input type="search" placeholder="RMSE, vào cua, bao nham…" aria-label="Tìm thuật ngữ" value={query} onChange={e=>setQuery(e.target.value)}/></label>
     {!matches.length&&<p role="status">Chưa thấy thuật ngữ phù hợp. Thử “sai số” hoặc “ACF”.</p>}
     {matches.map(t=><button className="lex-item" key={t.id} onClick={()=>setTerm(t.id)}><b>{t.name}</b><small>{t.group}</small></button>)}
   </>)}
 </dialog>
}
