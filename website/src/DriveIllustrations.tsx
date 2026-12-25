import {useId} from 'react'
import './drive-illustrations.css'

// Reusable instrument body, in its own 144 x 284 portrait coordinates.
function Phone({id,signals}:{id:string;signals?:boolean}){
  return <>
    <defs>
      <linearGradient id={id+'metal'} x2="0.35" y2="1">
        <stop stopColor="#c0d4e3"/><stop offset=".26" stopColor="#667f9c"/>
        <stop offset=".64" stopColor="#243c56"/><stop offset=".94" stopColor="#617c97"/><stop offset="1" stopColor="#233954"/>
      </linearGradient>
      <linearGradient id={id+'glass'} x2=".55" y2="1">
        <stop stopColor="#fff"/><stop offset="1" stopColor={signals?'#e8f4ff':'#cfebff'}/>
      </linearGradient>
      <pattern id={id+'grid'} width="13" height="13" patternUnits="userSpaceOnUse" x="7" y="5">
        <path d="M13 0H0V13" fill="none" stroke="#adcce2" strokeWidth=".85"/>
      </pattern>
    </defs>
    <g fill={'url(#'+id+'metal)'}>
      <rect x="-2" y="49" width="5" height="17" rx="2"/><rect x="-2" y="73" width="5" height="30" rx="2"/>
      <rect x="141" y="62" width="5" height="36" rx="2"/>
      <rect width="144" height="284" rx="24" stroke="#142c47" strokeWidth="1.4"/>
    </g>
    <rect x="2" y="2" width="140" height="280" rx="22" fill="#0d223c" stroke="#abc4d9" strokeWidth=".75"/>
    <rect x="7" y="7" width="130" height="270" rx="18" fill={'url(#'+id+'glass)'}/>
    <rect x="11" y="35" width="122" height="212" fill={'url(#'+id+'grid)'} opacity={signals?'.84':'.58'}/>
    <path d="M22 7H112L7 156V24Q7 10 22 7" fill="white" opacity=".24"/>
    <rect x="52" y="12" width="40" height="10" rx="5" fill="#10263e"/>
    <circle cx="86" cy="17" r="2.3" fill="#43658a"/><circle cx="85" cy="16.6" r=".9" fill="#b2d4ed"/>
    <path d="M44 270H100" stroke="#273e54" strokeWidth="3.8" strokeLinecap="round"/>
    {signals&&<g strokeLinecap="round" strokeLinejoin="round">
      <path d="M105 20V19M108 20V17M111 20V15" stroke="#203f5f" strokeWidth="1.8"/>
      <rect x="115" y="14.8" width="10" height="5.6" rx="1.4" fill="none" stroke="#203f5f"/>
      <rect x="116.5" y="16.3" width="6.5" height="2.6" rx=".5" fill="#203f5f"/>
      <circle cx="24" cy="18" r="6.5" fill="#ffe4d6"/><circle cx="24" cy="18" r="3.2" fill="#d44912"/>
      <path d="M12 76H132M12 141H132M12 206H132" stroke="#a7c7dc"/>
      <g fill="none" strokeWidth="3">
        <path d="M13 76L19 75L22 78L25 76L29 70L32 76L36 74L39 82L43 65L46 73L49 71L53 96L58 47L62 87L66 73L71 79L74 65L78 77L82 75L86 82L91 72L96 76L99 74L104 79L107 73L111 76L115 74L118 76L122 75L126 77L131 76" stroke="#145cda"/>
        <path d="M13 141L18 143L21 140L25 141L30 138L36 140L41 135L45 137L50 132L54 134L58 127L63 124L68 129L72 128L77 139L80 137L86 155L89 152L92 162L97 149L100 151L104 140L110 143L114 137L119 142L123 140L131 141" stroke="#c44d11"/>
        <path d="M13 207L19 205L23 207L28 205L32 208L38 205L42 206L47 202L50 208L54 197L58 205L63 190L67 193L71 182L75 199L79 197L82 213L85 210L89 228L93 212L96 216L100 202L105 208L110 204L116 208L121 205L125 207L131 206" stroke="#087d70"/>
      </g>
    </g>}
  </>
}

// The city is deliberately quieter and less saturated than the moving subject.
function Hillside(){
  return <>
    <path fill="#d4e7f3" d="M0 135Q66 109 152 135T294 148Q392 119 445 141T600 129V265H0Z"/>
    <path fill="#b6d4e6" d="M0 156L87 136L133 152L227 155L327 188Q368 183 396 167T483 163L555 149L600 154V251H0Z"/>
    <g stroke="#82a8bf" strokeWidth="1.3" fill="none">
      <path d="M340 190L600 158M340 193L600 161" strokeWidth="2.2"/>
      <path d="M342 187Q404 178 434 130Q462 170 509 160T600 102"/>
      <path d="M434 124V209M439 124V209" strokeWidth="2.5"/>
      <path d="M361 183V188M373 179V186M385 174V184M397 167V183M409 158V181M421 146V180M451 149V176M463 156V174M475 160V173M487 161V171M499 161V170M511 160V168M523 156V167M535 150V165M547 144V164M559 137V162M571 129V161M583 120V160"/>
    </g>
    <g fill="#f2f4ec" stroke="#a7bdc7" strokeWidth="1.1">
      <path d="M-5 132H37V216H-5M79 149H133V217H79M344 188H386V230H344M386 197H427V231H386M537 175H604V237H537"/>
      <path d="M15 153H65V223H15Z" fill="#f7dfb8"/>
      <path d="M56 168H88V214H56Z" fill="#f4f6f5"/>
      <path d="M-4 119H28L39 132H-4M13 153L24 142H54L67 153ZM54 168L66 158H85L91 168ZM78 149L90 137H127L138 149ZM343 188L351 180H379L387 188ZM385 197L393 189H419L428 197ZM534 175L542 164H591L605 175Z" fill="#e8ab89" stroke="#d0977e"/>
      <path d="M560 197H584V235H560Z" fill="#f6e6c9"/>
      <path d="M549 196L563 185H586L599 196Z" fill="#d9a58a"/>
      <path d="M60 142V95H85V144" fill="#fff7e7"/>
      <path d="M57 97H88L84 92H61ZM58 123H87V127H58Z" fill="#f2e4ce"/>
      <path d="M63 92Q62 83 68 78Q72 74 72 66Q73 74 77 78Q83 83 82 92Z" fill="#89b8bd" stroke="#81a4ae"/>
      <path d="M72 66V59M69 62H75" fill="none" stroke="#7f9aa9"/>
    </g>
    <path fill="#95aeb7" d="M65 117V107A3 3 0 0 1 71 107V117ZM75 117V107A3 3 0 0 1 81 107V117Z"/>
    <g stroke="#90acba" fill="none">
      <circle cx="72.5" cy="135" r="4.5"/><path d="M72.5 132V135L75 136"/>
      <path d="M5 139V151M5 159V171M24 160V171M38 160V171M52 160V171M24 182V193M38 182V193M52 182V193M64 175V185M76 175V185M94 155V165M109 155V165M353 194V201M365 194V201M377 194V201M395 203V212M408 203V212M420 203V212M548 180V189M560 180V189M573 180V184M591 180V189" strokeWidth="5"/>
      <path d="M19 168H57V174H19ZM19 190H57V196H19ZM0 154H15" strokeWidth="1.4"/>
    </g>
    <path fill="#b0d1cb" d="M0 194Q11 181 19 196Q46 184 56 198H97V231H0ZM361 224Q377 201 397 216Q431 194 455 212V245H360ZM548 222Q570 201 600 207V241H548Z"/>
    <g fill="#76aba3">
      <path d="M5 222Q-1 207 6 176Q9 168 12 177Q20 211 12 222ZM33 224Q28 213 32 201Q36 190 40 198Q46 215 39 224ZM568 230Q562 202 572 177Q576 168 579 179Q586 208 578 230ZM589 231Q582 214 589 198Q593 188 596 198Q601 221 596 231Z"/>
    </g>
  </>
}

function Wheel({x,y,r}:{x:number;y:number;r:number}){
  return <g transform={'translate('+x+' '+y+') scale('+r+')'}>
    <circle cx="3" cy="-1" r="45" fill="#101f31"/>
    <circle r="44" fill="#1d334a" stroke="#0e2237" strokeWidth="1.5"/>
    <circle r="39.5" fill="none" stroke="#354c61" strokeWidth="1.4"/>
    <circle r="33" fill="#9aafbf" stroke="#0f263d" strokeWidth="2"/>
    <circle r="29" fill="#2f485f" stroke="#dbedf1" strokeWidth="2"/>
    {Array.from({length:7},(_,i)=><g key={i} transform={'rotate('+i*360/7+')'}>
      <path d="M-6 -28Q-1 -30 4 -28L8 -11L-2 -9Z" fill="#c9dce6"/>
      <path d="M-6 -28L-3 -28L2 -11L-2 -9Z" fill="#92aebb"/>
      <path d="M-11 -25L-6 -11L-10 -7L-17 -20Z" fill="#13293e"/>
    </g>)}
    <circle r="13" fill="#d8e9ee" stroke="#87a7b6" strokeWidth="1.5"/>
    <circle r="9" fill="#29465b"/><circle r="5" fill="#75d7d3"/>
  </g>
}

function CityCar({id}:{id:string}){
  return <>
    <defs>
      <linearGradient id={id+'paint'} x2=".08" y2="1">
        <stop stopColor="#b6f9f0"/><stop offset=".45" stopColor="#83e3db"/>
        <stop offset=".79" stopColor="#57c6bf"/><stop offset="1" stopColor="#32a6aa"/>
      </linearGradient>
      <linearGradient id={id+'window'} x2=".63" y2="1">
        <stop stopColor="#c2edf6"/><stop offset=".5" stopColor="#8dbad0"/><stop offset="1" stopColor="#537b97"/>
      </linearGradient>
      <linearGradient id={id+'roof'} x2="0" y2="1">
        <stop stopColor="#416881"/><stop offset="1" stopColor="#152e4a"/>
      </linearGradient>
    </defs>
    <ellipse cx="223" cy="326" rx="200" ry="24" fill="#87a5bb" opacity=".53"/>
    <path d="M39 323Q194 300 405 300Q440 306 415 315L332 343Q301 349 211 341L62 332Q19 330 39 323" fill="#57768c" opacity=".59"/>
    <path d="M57 251L364 233L394 282L320 319L99 309L57 295Z" fill="#10243b"/>
    {/* Painted frame, sills and two generous openings for the tyres. */}
    <path fill={'url(#'+id+'paint)'} stroke="#1b4c5e" strokeWidth="2.5" d="M42 285L44 216Q44 201 51 184L78 133Q89 110 117 107L230 102Q264 100 309 111Q327 115 339 136L381 197Q406 209 407 231L408 263Q408 284 394 291L361 303Q361 245 313 242Q262 239 257 300L158 298Q154 239 107 238Q61 239 58 292Z"/>
    {/* Roof, pillars and glazing. */}
    <path fill={'url(#'+id+'roof)'} d="M46 204L51 184L79 132Q89 108 119 105L233 100Q265 99 309 109Q326 111 340 135L382 197L321 214Z"/>
    <path fill="#7295ac" d="M87 122Q97 107 120 105L236 100Q276 100 312 111L248 111Q226 106 206 109L117 113Q98 114 87 122"/>
    <path fill="#cde8ef" d="M98 114Q105 107 125 106L229 101Q245 101 263 102L124 109Q108 110 98 114"/>
    <path fill={'url(#'+id+'window)'} d="M60 191L86 142Q96 122 111 122L132 121L126 198L65 196Q59 196 60 191ZM146 121L224 120Q246 120 258 139L299 199Q303 205 295 205L140 198Z"/>
    <path fill={'url(#'+id+'window)'} d="M268 121L303 122Q319 123 329 139L373 198L322 204Z"/>
    <path fill="#e8faff" opacity=".52" d="M105 124L117 122L75 186L66 187ZM157 122H206L156 198L140 197L144 145ZM218 121L229 122L180 198L170 198ZM281 123H299L344 200L329 202Z"/>
    {/* Cabin silhouette behind the glass. */}
    <path fill="#3e617b" d="M65 190L105 179L125 182L124 198L65 196ZM141 181L170 182L169 170Q164 154 176 151L187 151Q195 151 196 158L196 173Q196 179 191 181L204 202L140 198Z"/>
    <path fill="#2b4963" d="M143 190L156 187L154 165Q154 158 161 157L170 157Q178 157 179 164L181 179L191 200L141 198ZM212 201L234 191L251 192L271 181L289 184L301 204Z"/>
    <path fill="none" stroke="#213f59" strokeWidth="4.3" d="M251 193L268 173M263 166Q255 168 270 185Q283 197 283 189Q282 182 263 166Z"/>
    <path stroke="#162e46" strokeWidth="5" d="M53 189L307 199M254 122L317 211"/>
    <path stroke="#e8fafe" strokeWidth="1" opacity=".65" d="M60 186L290 195M268 122L320 202"/>
    <path d="M46 206L320 215L384 200" fill="none" stroke="#c5fff6" strokeWidth="3"/>
    {/* Front mask. */}
    <path fill="#43b3b1" d="M319 213L382 198Q405 209 406 228L408 266L357 286Q351 247 330 240Z"/>
    <path fill="#70d6cb" d="M319 213L382 198Q393 202 400 214L337 230L326 227Z"/>
    <path fill="#d9fff7" d="M324 214L382 199L388 204L329 218Z"/>
    <path fill="#244257" d="M344 232L398 216Q403 215 404 222L405 235L350 252Z"/>
    <path fill="#122a42" d="M357 235L390 225L390 237L360 246Z"/>
    <path fill="#1f3d51" d="M353 278L407 258L408 278Q404 294 394 297L359 310Z"/>
    <path stroke="#7795a6" strokeWidth="2.3" d="M367 282L405 269M366 289L403 276M365 296L400 283"/>
    <path d="M348 222L371 216M388 211L397 209" stroke="#ffe8ac" strokeWidth="4.5" strokeLinecap="round"/>
    <g stroke="#18314c" strokeWidth="3.8" fill="#fcffff">
      <ellipse cx="355" cy="242" rx="10" ry="12" transform="rotate(-11 355 242)"/>
      <ellipse cx="398" cy="229" rx="7.5" ry="10.5"/>
    </g>
    <path stroke="#9ccfdf" strokeWidth="2.2" d="M348 242Q352 253 361 247M394 230Q396 238 402 231" fill="none"/>
    <path fill="#223e54" d="M42 250L63 246L67 260L54 295Q38 296 38 282L38 257Z"/>
    <path fill="#dc643e" stroke="#173e55" strokeWidth="2.5" d="M44 213L58 214V236L43 236Z"/>
    <path d="M46 218H55" stroke="#ffc689" strokeWidth="3"/>
    {/* A door rebate follows the wheel arch. */}
    <path fill="none" stroke="#268589" strokeWidth="1.8" d="M133 207L132 235Q156 250 163 280Q166 290 176 290L237 293Q252 293 254 282Q258 256 280 243L284 214"/>
    <path fill="none" stroke="#a9f2e8" strokeWidth="2" d="M139 213L138 233Q163 251 169 278Q171 284 178 284L235 286"/>
    <path fill="#2b5063" d="M149 219L177 220Q181 220 181 224Q181 230 176 230L149 229Q144 228 144 224Q144 220 149 219"/>
    <path d="M151 222L175 223" stroke="#6894a2" strokeWidth="2.6" strokeLinecap="round"/>
    <path fill="#45b5b2" d="M154 241L268 244L255 257L163 255Z"/>
    <path fill="#75d9d0" d="M154 241L268 244L257 248L161 246Z"/>
    <path fill="#19374c" d="M151 288L267 292L266 309L148 304Z"/>
    <path stroke="#4d6d7d" strokeWidth="3" d="M162 295L254 299"/>
    <path fill="#29475b" d="M53 289Q54 232 106 231Q153 229 163 289L146 291L69 291ZM253 299Q254 235 310 235Q364 237 367 305L350 310L265 309Z"/>
    <path fill="none" stroke="#628893" strokeWidth="2.3" d="M57 273Q69 232 110 234Q148 235 157 272M259 278Q271 235 312 238Q351 239 363 280"/>
    <path fill="#e77f39" d="M267 226H283L282 231H267Z" stroke="#326372" strokeWidth="1.2"/>
    {/* Near mirror and its stem. */}
    <path stroke="#203e55" strokeWidth="6" d="M298 208L290 194"/>
    <path fill="#234258" d="M277 183Q277 178 283 178H295Q304 178 304 185V192Q304 198 298 198H284Q277 198 277 190Z"/>
    <path fill="#71d4ce" d="M278 185Q278 179 285 179L295 180Q302 180 303 186L303 189L278 188Z"/>
    <Wheel x={107} y={286} r={1}/>
    <Wheel x={308} y={294} r={1.08}/>
    <g transform="translate(342 180) rotate(-9)">
      <path d="M0 6V24" stroke="#18364e" strokeWidth="4"/>
      <rect x="-9.5" y="-16" width="19" height="33" rx="3.6" fill="#142f4e"/>
      <rect x="-7.2" y="-13" width="14.4" height="26" rx="1.6" fill="#f4fbff"/>
      <path stroke="#145cda" fill="none" strokeWidth="1.7" d="M-6 1H-4L-2 -3L0 5L2 -5L4 1H6"/>
    </g>
  </>
}

export function CarScene(){
  const id=useId()
  return <svg className="drive-illo drive-illo-city" viewBox="0 0 600 430" role="img" aria-label="Điện thoại gắn trong xe điện nhỏ ghi lại tín hiệu cảm biến. Ba đường trên màn hình chỉ dùng để minh họa.">
    <defs>
      <linearGradient id={id+'sky'} x2="0" y2="1">
        <stop stopColor="#cce9fc"/><stop offset="1" stopColor="#f6fbff"/>
      </linearGradient>
      <linearGradient id={id+'road'} x2=".08" y2="1">
        <stop stopColor="#a9c5d9"/><stop offset="1" stopColor="#dce9f3"/>
      </linearGradient>
    </defs>
    <rect width="600" height="272" fill={'url(#'+id+'sky)'}/>
    <circle cx="396" cy="61" r="36" fill="#fff6ce"/>
    <path fill="#fff" opacity=".88" d="M-3 75Q2 64 21 65Q23 46 39 51Q54 31 75 45Q98 37 106 53Q127 49 133 62H-3ZM217 49Q223 37 243 41Q256 25 272 38Q284 35 292 44Q303 42 312 49ZM510 97Q516 83 535 86Q550 62 572 77Q596 70 605 86V97Z"/>
    <path d="M164 78Q169 72 176 77Q177 69 186 68M192 60Q196 57 201 61Q204 56 209 57" fill="none" stroke="#6796b2" strokeWidth="1.7" strokeLinecap="round"/>
    <Hillside/>
    <path fill="#d9e3de" d="M0 217L600 232V267H0Z"/>
    <path d="M0 231L600 245V253L0 240Z" fill="#8aa5b4"/>
    <path fill={'url(#'+id+'road)'} d="M0 240L600 253V430H0Z"/>
    <path d="M0 251L600 264" stroke="#f9fcfb" strokeWidth="3"/>
    <path d="M-45 356L95 362M171 366L333 373M430 378L627 387" stroke="#fff" strokeWidth="8" opacity=".95"/>
    <g transform="translate(-8 3)"><CityCar id={id}/></g>
    <g transform="translate(-8 3)" fill="none" strokeLinecap="round" strokeLinejoin="round">
      <path d="M359 163L399 123Q402 120 407 120H451" stroke="#fff" strokeWidth="8"/>
      <path d="M359 163L399 123Q402 120 407 120H451" stroke="#145cda" strokeWidth="3.2"/>
      <circle cx="342" cy="180" r="23" stroke="white" strokeWidth="7"/>
      <circle cx="342" cy="180" r="23" stroke="#145cda" strokeWidth="3.3"/>
    </g>
    <ellipse cx="481" cy="382" rx="86" ry="12" fill="#809fbb" opacity=".41"/>
    <g transform="translate(419 93) rotate(8 72 142)">
      <rect x="-4" y="4" width="145" height="284" rx="24" fill="#203c57"/>
      <Phone id={id} signals/>
    </g>
  </svg>
}

// Orthographic projection of a right-handed device frame. The third entry
// is depth towards the viewer, used to distinguish the far side of a turn.
type Vector=[number,number,number]
const phi=35*Math.PI/180, pitch=43*Math.PI/180
const c=Math.cos(phi), s=Math.sin(phi), u=Math.sin(pitch), v=Math.cos(pitch)
const basis:Vector[]=[[c,-s*u,s*v],[-s,-c*u,c*v],[0,v,u]]
const dimensions=[
  {label:'X',color:'#145cda',length:259,ring:184},
  {label:'Y',color:'#c44d11',length:298,ring:228},
  {label:'Z',color:'#087d70',length:235,ring:147},
]
function Turn({axis,front}:{axis:number;front:boolean}){
  const dir=basis[axis],a=basis[(axis+1)%3],b=basis[(axis+2)%3]
  const phase=Math.atan2(b[2],a[2])
  const {ring,color}=dimensions[axis]
  const radius=[48,40,43][axis]
  const start=phase+(front?-.5:-1.13)*Math.PI
  const end=phase+(front ? .30 : -.5)*Math.PI
  const points=Array.from({length:39},(_,i)=>{
    const t=start+(end-start)*i/38
    return [0,1].map(k=>dir[k]*ring+radius*(a[k]*Math.cos(t)+b[k]*Math.sin(t)))
  })
  const [x,y]=points[38],[px,py]=points[37]
  const coords=points.map(p=>p.join(',')).join(' ')
  const angle=Math.atan2(y-py,x-px)*180/Math.PI
  return <g className="drive-illo-turn" fill="none" stroke={color} strokeLinecap="round">
    {front&&<polyline points={coords} stroke="white" strokeWidth="9.5"/>}
    <polyline points={coords} strokeWidth={front?5.5:3.6}
      strokeDasharray={front?undefined:'5 7'} opacity={front?1:.72}/>
    {front&&<path d="M12 0L-8 -10L-6 0L-8 10Z" fill={color} stroke="white" strokeWidth="3.5" paintOrder="stroke" strokeLinejoin="round"
      transform={'translate('+x+' '+y+') rotate('+angle+')'}/>}
  </g>
}

export function PhoneAxes({mode}:{mode:'acc'|'gyro'}){
  const id=useId()
  const gyro=mode==='gyro'
  const [x,y]=basis
  const scale=1.36
  const projection='matrix('+[scale*x[0],scale*x[1],-scale*y[0],-scale*y[1],0,0].join(' ')+') translate(-72 -142)'
  return <svg className="drive-illo drive-illo-axes" viewBox="0 0 600 430" role="img"
    aria-label={(gyro?'Chiều quay dương quanh':'Chiều dương của gia tốc trên')+' ba trục điện thoại. X sang phải, Y lên đầu máy, Z vuông góc với màn hình hướng về người xem.'}>
    <defs>
      <linearGradient id={id+'frame'} x2=".72" y2=".3">
        <stop stopColor="#53768d"/><stop offset=".39" stopColor="#c3d6e5"/><stop offset=".53" stopColor="#42617d"/>
        <stop offset=".61" stopColor="#acc7da"/><stop offset="1" stopColor="#4f738f"/>
      </linearGradient>
    </defs>
    <g transform="translate(300 205)">
      <g transform="translate(1 15)">
        <rect width="144" height="284" rx="24" fill="#c3dcec" opacity=".5" transform={projection}/>
      </g>
      {/* Top and right edges are visible behind the screen, in the negative Z direction. */}
      {[-12,-9,-6,-3].map(offset=><g key={offset} transform={'translate(0 '+offset+')'}>
        <rect width="144" height="284" rx="24" fill={'url(#'+id+'frame)'} stroke={offset===-12?'#2f4966':'none'} transform={projection}/>
      </g>)}
      <g transform={projection}><Phone id={id}/></g>
      <g key={mode}>
        {gyro&&dimensions.map((d,i)=><Turn key={d.label} axis={i} front={false}/>)}
        {dimensions.map(({label,color,length},i)=>{
          const [dx,dy]=basis[i]
          const angle=Math.atan2(dy,dx)*180/Math.PI
          const size=Math.hypot(dx,dy)*length
          return <g key={label}>
            <g transform={'rotate('+angle+')'}>
              <g className={gyro?undefined:'drive-illo-vector'}>
                <path d={'M0 0H'+(size-15)} stroke="white" strokeWidth="10.5" strokeLinecap="round"/>
                <path d={'M0 0H'+(size-15)} stroke={color} strokeWidth="6.2" strokeLinecap="round"/>
                <path d="M0 0L-24 -12L-21 0L-24 12Z" transform={'translate('+size+' 0)'} fill={color}
                  stroke="white" strokeWidth="3.5" strokeLinejoin="round" paintOrder="stroke"/>
              </g>
            </g>
            <text x={dx*length+(i===0?27:i===1?-28:0)} y={dy*length+(i===0?1:i===1?1:36)}
              textAnchor="middle" fill={color} fontWeight="820" fontSize="33">{label}</text>
          </g>
        })}
        {gyro&&dimensions.map((d,i)=><Turn key={d.label} axis={i} front/>)}
      </g>
      <circle r="11" fill="#102e4e" stroke="white" strokeWidth="4"/>
      <circle r="3.5" fill="white"/>
    </g>
  </svg>
}

