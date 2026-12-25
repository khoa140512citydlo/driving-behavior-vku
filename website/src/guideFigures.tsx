import {useEffect,useRef,useState} from 'react'
import {clock,fmt,count,type Detail,type Extension} from './data'
import type {Lab} from './experiment'
import {Tabs} from './ui'

export const origin=2467
export const key='LSTM-6:42:10'
export function extract(detail:Detail,shown=false){
 const i=detail.idx.indexOf(origin)
 if(i<49||detail.idx[i-49]!==origin-49||detail.seg?.[i-49]!==detail.seg?.[i])return
 const pred=detail.forecast[key]?.[i]
 if(pred==null)return
 if(!shown)return {i,pred,y:null,error:null,reason:''}
 const j=detail.idx.indexOf(origin+10)
 const reason=j<0||detail.signals[0][j]==null?'Thiếu số đo':j-i!==10||detail.seg?.[i]!==detail.seg?.[j]?'Khác đoạn':''
 const y=reason?null:detail.signals[0][j]
 return {i,pred,y,error:y===null?null:Math.abs(pred-y),reason}
}
export function Signal({detail,shown}:{detail:Detail;shown:boolean}){
 const svg=useRef<SVGSVGElement>(null)
 const [width,resize]=useState(640)
 useEffect(()=>{
  const observer=new ResizeObserver(entries=>{const w=entries[0].contentRect.width;if(w>0)resize(w)})
  observer.observe(svg.current!)
  return ()=>observer.disconnect()
 },[])
 const {i,pred}=extract(detail)!
 const raw=detail.signals[0].slice(i-49,shown?i+11:i+1)
 const small=width<460
 const W=Math.max(width,220), H=small?226:245,L=small?25:37,R=small?27:38
 const X=(k:number)=>L+(W-L-R)*k/59,Y=(v:number)=>33+(H-70)*(2-v)/10
 const end=X(59), now=X(49)
 return <>
  <div className="g-head"><b>Gia tốc X sau lọc · m/s²</b>
   <div className="g-legend"><span>━ Đo được</span><span>◆ Dự báo</span></div></div>
  <svg ref={svg} className="g-plot" width="100%" height={H} role="img" aria-label={'Gia tốc X đo đến '+clock(origin+(shown?10:0))+'. Dự báo cho '+clock(origin+10)+' là '+fmt(pred,4)+' m/s².'} fontWeight={650} fontSize={small?12:16} fill="#425d7c" textAnchor="middle">
   <rect x={now} y={33} width={end-now} height={H-70} fill="#fff4e6"/>
   {[-8,-6,-4,-2,0,2].map(n=><g key={n}><line x1={L} x2={end} y1={Y(n)} y2={Y(n)} stroke={n?'#dce4ef':'#93a9bf'}/><text x={L-6} y={Y(n)+5} textAnchor="end">{n}</text></g>)}
   {(small?[0,22,49,59]:[0,14,28,49,59]).map(k=><text key={k} x={X(k)} y={H-10} textAnchor={k===49?'end':k===0?'start':'middle'}>{clock(origin-49+k)}</text>)}
   <line x1={now} x2={now} y1={26} y2={H-37} stroke="#132e52" strokeWidth={2} strokeDasharray="5 4"/>
   <text x={now-5} y={18} textAnchor="end" fill="#132e52">Phát dự báo</text><text x={end} y={18} fill="#ad4106">Đích</text>
   <polyline data-testid="trace" points={raw.map((v,k)=>X(k)+','+Y(v!)).join(' ')} fill="none" stroke="#105bd9" strokeWidth={3} strokeLinejoin="round"/>
   <circle cx={now} cy={Y(raw[49]!)} r={5.5} fill="#105bd9" stroke="white" strokeWidth={2}/>
   {shown&&<><line x1={end} x2={end} y1={Y(pred)} y2={Y(raw[59]!)} stroke="#ad4106" strokeWidth={2} strokeDasharray="4 3"/><circle cx={end} cy={Y(raw[59]!)} r={5.5} fill="#105bd9" stroke="white" strokeWidth={2}/></>}
   <rect x={-6} y={-6} width={12} height={12} transform={'translate('+end+','+Y(pred)+') rotate(45)'} fill="#ad4106" stroke="white"/>
  </svg>
  <p>Đo lúc {clock(origin)} <b>{fmt(raw[49],4)} m/s²</b> · Dự báo cho {clock(origin+10)} <b>{fmt(pred,4)} m/s²</b></p>
 </>
}
export const models=['LSTM 6 kênh','Tự hồi quy (AR)','Giữ nguyên']
function Bar({amount,color,threshold=false}:{amount:number;color:string;threshold?:boolean}){
 return <div className="g-bar" aria-hidden="true"><i style={{width:amount+'%',background:color}}/>{threshold&&<em style={{left:'90%'}}/>}</div>
}
export function Errors({values,pooled,toggle,n}:{values:number[];pooled:boolean;toggle:(b:boolean)=>void;n:number}){
 const scale=Math.ceil(Math.max(...values)*10)/10
 return <>
  <div className="g-head"><b>RMSE · m/s²</b><Tabs label="Cách tính RMSE" value={pooled?1:0} choices={[0,1]} display={v=>v?'Gộp mốc':'Mỗi tài xế'} onChange={v=>toggle(v===1)}/></div>
  <div className="g-bars">{values.map((v,k)=><div key={k}><div className="g-line"><b>{models[k]}</b><b>{fmt(v,4)}</b></div>
   <Bar amount={v/scale*100} color={v===Math.min(...values)?'#1459cd':'#68809d'}/></div>)}</div>
  <p>Thang 0–{fmt(scale,1)} m/s² · {count(n)} mốc · LSTM lấy trung bình 3 lần chạy</p>
 </>
}
export function Overlap({ext,mode,set}:{ext:Extension;mode:string;set:(m:string)=>void}){
 const [a,b]=ext.intervals[0],begin=Math.floor(a),end=Math.ceil(Math.max(...ext.intervals.map(r=>r[1])))
 const x=(v:number)=>(v-begin)*100/(end-begin)
 return <>
  <div className="g-head"><b>Thời gian · giây</b><Tabs label="Vùng đối chiếu" value={mode} choices={['Tắt','Phần giao','Phần hợp']} onChange={set}/></div>
  <div className="g-bars">{ext.intervals.map(([l,r,iou],i)=>{
   const [s,t]=mode==='Phần giao'?[Math.max(l,a),Math.min(b,r)]:[Math.min(a,l),Math.max(b,r)]
   return <div key={i}><div className="g-line"><b>{['Nhãn phanh','RF','ET-hold'][i]}</b><span>{fmt(l,1)}–{fmt(r,1)} s</span><b>{i?'IoU '+fmt(iou*100,1)+'%':fmt(b-a,1)+' s'}</b></div>
   <div className="g-bar"><i style={{left:x(l)+'%',width:x(r)-x(l)+'%',background:['#1459cd','#b1450b','#007064'][i]}}/>
   <em style={{left:x(a)+'%'}}/><em style={{left:x(b)+'%'}}/>
   {mode!=='Tắt'&&i!==0&&<strong className="g-overlay" style={{left:x(s)+'%',width:x(t)-x(s)+'%'}}>{fmt(t-s,1)} s</strong>}</div></div>
  })}</div>
  <p>{mode==='Tắt'?'Hai vạch đứt đánh dấu lúc bắt đầu và kết thúc phanh theo nhãn.':'Vạch đậm biểu diễn '+mode.toLowerCase()+' của từng dự đoán với nhãn phanh.'} Trục {begin}–{end} giây.</p>
 </>
}
export function Scores({lab,ext}:{lab:Lab;ext:Extension}){
 return <>
  <div className="g-head"><b>Ghép đúng và báo nhầm</b><span>IoU từ 30%</span></div>
  <div className="scroll"><table className="g-score" aria-label="So sánh ghép sự kiện"><thead><tr>
    {['Mô hình','Macro-F1','Đúng','Báo nhầm','Nhầm/giờ'].map(v=><th key={v}>{v}</th>)}
   </tr></thead><tbody>{['RF','ET','ET-hold'].map(m=>{
    const rows=lab.scores.filter(r=>r.model===m&&r.driver!=='All')
    const r=lab.scores.find(r=>r.model===m&&r.driver==='All')!
    return <tr key={m}><th>{m}</th><td>{fmt(rows.reduce((n,s)=>n+s.f1,0)/rows.length,4)}</td><td>{r.detected}</td><td>{r.false_alarms}</td><td>{fmt(r.false_per_hour,2)}</td></tr>
   })}</tbody></table></div>
  <p>Macro-F1 trung bình theo người. Gộp trước khi tính, ET-hold đạt {fmt(lab.scores.find(s=>s.model==='ET-hold'&&s.driver==='All')?.f1,4)}. Thời gian chấm {fmt(ext.scoredMinutes,3)} phút.</p>
 </>
}
export function Cover({ext}:{ext:Extension}){
 return <>
  <div className="g-head"><b>Độ phủ thực đo</b><span>┊ Mục tiêu 90%</span></div>
  <div className="g-bars">{ext.coverage.map(([k,n],i)=><div key={i}><div className="g-line"><b>{i?'Đích có nhãn phanh':'Tất cả các mốc'}</b><b>{fmt(100*k/n,2)}%</b></div>
    <Bar amount={100*k/n} color={i?'#ae480f':'#1459cd'} threshold/><p>{count(k)} / {count(n)} mốc nằm trong dải</p>
  </div>)}</div>
  <p>Thang 0–100% · Một lần phanh có thể chứa nhiều mốc thời gian.</p>
 </>
}
