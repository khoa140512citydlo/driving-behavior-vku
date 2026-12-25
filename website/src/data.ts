export type N = number | null
export type Session = {
  session: string; driver: string; scenario: string; duration: number; points: number
  annotated: boolean; events: number; labelCounts: number[]; forecastAvailable?:boolean; knownRows?:number
}
export type Example = {
  session: string; idx: number; y: number; pred:number; model:string
  kind:'brake'|'error'|'correct'|'confusion'|'missed'; raw:number; filtered:number
}
export type ForecastRow = {
  model:string; driver:string; h:number; seed:number; n:number
  mae:N; rmse:N; gain:N; scenario:string; label:number
}
export type RecognitionRow = {
  model:string; driver:string; accuracy:N; macro_f1:N; cm:number[][]
  event_f1?:N; false_per_hour?:N; delay?:N
  missed?:N; detected?:N; delay_p90_s?:N; covered_hours?:N; false_alarms?:N
}
export type Analysis = {
  session:string; fold:number; driver:string; start:number; end:number
  adf:N; kpss:N; adf_diff:N; kpss_diff:N; acf:number[]; pacf:number[]
  freq:number[]; psd:number[]; ccf:number[]; changes:number[]; rolling_idx:number[]
  mean:number[]; std:number[]; interpretation:string; pelt_1:number;pelt_3:number;pelt_6:number;dominant_hz:number
}
export type Extension={
  version:string; base_run:string; run_id:string; recognition:RecognitionRow[]; examples:Example[]
  drivers:Record<string,number>; shared:{fold:number;threshold:number;et:number;hold:number}[]
  perClass:{driver:string;model:string;label:number;tp:number;fp:number;fn:number}[]
  segments:Record<string,[number,number,number][]>
  intervals:[number,number,number][];rmse:{macro:number[];pooled:number[]};coverage:[number,number][];scoredMinutes:number
}
export type Index = {
  ext?:Extension
  run_id:string; smoke:boolean; mode:'continuous'|'segment'|'none'; sessions:Session[]
  quality:{total:number; rawHours:number; validHours:number; labelHours:number; excluded:string[]}
  forecast:ForecastRow[]; recognition:RecognitionRow[]; examples:Example[]; analysis:Analysis[]
  outlier?:{session:string;idx:number;model:string;seed:number;h:number;y:number;pred:number}
}
export type Detail = {
  seg?:number[]
  session:string; run_id:string; idx:number[]; signals:N[][]; raw:N[][]
  label:number[]; pred:Record<string,number[]>; forecast:Record<string,N[]>
  events:{start:number; end:number; label:number}[]
}
export const titles = {
  overview:'Tổng quan', explore:'Khám phá dữ liệu', analysis:'Phân tích chuỗi',
  recognition:'Nhận dạng', forecast:'Dự báo', compare:'So sánh dự báo', replay:'Phát lại',lab:'Thí nghiệm'
}
export type Page = keyof typeof titles
export type AppState = {
  index:Index; session:Session; detail:Detail|null; error:string
  lab?:import('./experiment').Lab
  go:(page:Page, session?:string, tick?:number, classifier?:string)=>void
  setTick:(value:number)=>void
  present:()=>void
  brief:()=>void
  story:()=>void
  tick:number; classifier:string; setClassifier:(v:string)=>void
  fcKey:string; setFcKey:(v:string)=>void
}
export const channels=['Gia tốc X','Gia tốc Y','Gia tốc Z','Vận tốc góc X','Vận tốc góc Y','Vận tốc góc Z']
export const labels=['Nền','Tăng tốc','Phanh','Vào cua']
export const label=(v?:number)=> v===-2?'Tất cả vùng':labels[v??-1]??'Chưa có nhãn'
export const behavior=(v?:number)=>labels[v??-1]??'Chưa có kết quả'
export const scenarios:Record<string,string>={Baseline:'Cơ sở',Pressure:'Thay đổi áp suất lốp','Aggressive Driving':'Lái gấp',All:'Tất cả kịch bản'}
export const scenario=(v:string)=>scenarios[v]||v
export const fcNames:Record<string,string>={'GRU-6':'GRU 6 kênh','LSTM-6':'LSTM 6 kênh','LSTM-1':'LSTM 1 kênh',RF:'Random Forest',Majority:'Lớp phổ biến',LR:'Logistic Regression',ET:'Extra Trees','ET-hold':'ET-hold'}
export const historyHint=(model:string)=>model==='Persistence'?'Phương pháp giữ nguyên chỉ dùng số đo cuối cùng.':
  model==='AR'?'AR dùng các mẫu cuối theo bậc đã chọn trên người xác thực.':
  model==='ARIMA'?'ARIMA dùng lịch sử gia tốc X trong cửa sổ này.':
  model==='GRU-6'?'GRU dùng 50 mẫu trong 5 giây gần nhất trên 6 kênh. Đây là thí nghiệm thăm dò.':
  model.startsWith('LSTM-')?'LSTM đọc cả 50 mẫu trong 5 giây gần nhất.':''
export const modelName=(s:string)=>fcNames[s]||s
export const colors=['#768599','#008974','#dd6714','#2564db']
export const ink='#122747',blue='#145cda',orange='#d25c0d',teal='#008474',gray='#7b8da6'
export const fmt=(v?:N,precision=2)=>v==null||!Number.isFinite(v)?'—':v.toLocaleString('vi-VN',{minimumFractionDigits:precision, maximumFractionDigits:precision})
export const count=(v?:N)=>fmt(v,0)
export const pct=(v?:N)=>v==null?'—':fmt(v*100,1)+'%'
export const sec=(h:number)=>fmt(h/10,h%10===0?0:1)+' s'
export function clock(tick:number, decimal=true) {
  const t=Math.max(0,Math.round(tick)),pad=(x:number)=>String(x).padStart(2,'0')
  return pad(Math.floor(t/600))+':'+pad(Math.floor(t/10)%60)+(decimal?','+t%10:'')
}
export const unique=<T,>(v:T[])=>Array.from(new Set(v))
export function lowerBound(t:number[],target:number) {
  let left=0,right=t.length
  while(left<right){const mid=(left+right)>>1;if(t[mid]<target) left=mid+1;else right=mid}
  return left
}
export function findTick(t:number[],target:number) {
  const i=lowerBound(t,target)
  return t[i]===target?i:-1
}
export const sessionName=(s:Session)=>s.driver+' · '+scenario(s.scenario)+' · Chuyến '+s.session.split('_').at(-1)
export function readKey(k:string) {
  const [model,seed,h]=k.split(':')
  return {model,seed:+seed,h:+h}
}
export const getKey=(keys:string[],preferred:string)=>{
  const {h}=readKey(preferred)
  return keys.includes(preferred)?preferred:keys.find(k=>readKey(k).h===h)??keys[0]??''
}
export async function load<T>(path:string, signal:AbortSignal) {
  const response=await fetch('/data/'+path+'.json',{cache:'no-store',signal})
  if(!response.ok) throw Error('Không đọc được '+path+'.json ('+response.status+').')
  return response.json() as Promise<T>
}
export function validate(d:Detail,i:Index,s:Session) {
  const n=d.idx.length
  if(d.session!==s.session||d.run_id!==i.run_id) throw Error('Phiên thuộc lần chạy khác. Hãy tải lại dữ liệu.')
  if(!n||d.idx.some((v,k)=>!Number.isInteger(v)||(k>0&&v<=d.idx[k-1]))||
     d.signals.length!==6||d.raw.length!==6||
     [d.label,...d.signals,...d.raw,...Object.values(d.forecast),...Object.values(d.pred)].some(row=>row.length!==n))
    throw Error('Mốc thời gian và số điểm không khớp trong phiên '+s.session+'.')
  return d
}
