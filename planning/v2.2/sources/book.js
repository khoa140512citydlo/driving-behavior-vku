'use strict';
const $=s=>document.querySelector(s);
const D=JSON.parse($('#dataset').textContent);
const fmt=(v,k=0)=>v.toLocaleString('vi-VN',{minimumFractionDigits:k,maximumFractionDigits:k}).replace('-','−');
const esc=s=>s.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
const absError=Math.abs(D.forecast-D.x[59]);
const subjects=['Một dự báo','So sánh sai số','Ghép đoạn phanh','Nhận dạng','Độ phủ'];
const names=['Sau một giây, gia tốc X sẽ là bao nhiêu?','Mô hình nào dự báo sát hơn?','Vì sao đã báo phanh mà vẫn bị tính là bỏ sót?','Tìm được thêm sự kiện, đổi lại điều gì?','Khi phanh, dải dự báo còn đáng tin đến đâu?'];
const categories=['D1 · Chuyến 46680 · Dự báo sau 1 giây','Dự báo sau 1 giây · 5 tài xế','D1 · Chuyến 46680 · Xem lại một sự kiện khác','Nhận dạng · 12 chuyến có nhãn · Kết quả thăm dò','LSTM 6 kênh · Seed 42 · Dự báo sau 1 giây'];
const links=[
 [['axis','Trục X'],['horizon','Mốc đích'],['lstm','LSTM']],
 [['rmse','RMSE'],['ar','AR'],['pooled','Gộp mốc']],
 [['iou','IoU'],['rf','RF'],['et-hold','ET-hold']],
 [['macro-f1','Macro-F1'],['false-hour','Báo nhầm/giờ'],['et','ET']],
 [['coverage','Độ phủ'],['label','Nhãn'],['seed','Seed']]
];
const plans=[
 ['90 giây',[1,3],'Hai kết quả chính và giới hạn'],
 ['3 phút',[0,1,2,3],'Thêm ví dụ dự báo và cách ghép đoạn'],
 ['5 phút',[0,1,2,3,4],'Đọc cả năm biểu đồ'],
 ['8 phút',[0,1,2,3,4],'Thêm câu phản biện ở cảnh 2, 3 và 5']
];
let scene=0, shown=false, pooled=false, plan=2, query='', trigger;
const modal=$('dialog');
const path=()=>plans[plan][1];
function go(i, focus=true){
  if(!subjects[i]) return;
  if(!path().includes(i)) plan=2;
  scene=i;shown=false;pooled=false;
  render();
  if(focus){$('h1').focus({preventScroll:true});window.scrollTo(0,0)}
}
function step(n){
  const j=path().indexOf(scene)+n;
  if(j>=path().length)end();
  else if(j>=0)go(path()[j]);
}
function terms(){
  return links[scene].map(([id,text])=>`<button data-term="${id}">${text}</button>`).join('');
}
function read(hint,metric,body,action=''){
 return `<aside><h2>Cách đọc</h2><p class="hint">${hint}</p>
 <div class="readout" aria-live="polite"><div class="big">${metric}</div><p>${body}</p></div>
 ${action}<div class="explain">${terms()}</div></aside>`;
}
function chart(main,aside){
 return `<div class="grid"><div class="figure">${main}</div>${aside}</div>`;
}
function lineChart(){
  const svg=$('#plot'); if(!svg)return;
  const w=svg.clientWidth,h=svg.clientHeight, tiny=w<420;
  if(w<100||h<80)return;
  const left=tiny?26:36,right=tiny?29:37,top=32,base=h-32;
  const X=i=>left+(w-right-left)*i/59;
  const Y=v=>top+(base-top)*(2-v)/10;
  const text=(x,y,t,anchor='middle',fill='#455f7d',bold=600)=>`<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${tiny?12:15}" font-weight="${bold}" fill="${fill}">${t}</text>`;
  const path=(x1,y1,x2,y2,stroke,dash='',width=1)=>`<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}" stroke-dasharray="${dash}"/>`;
  let out=`<rect x="${X(49)}" y="${top}" width="${X(59)-X(49)}" height="${base-top}" fill="#fff4e7"/>`;
  for(let v=-8;v<=2;v+=2)out+=path(left,Y(v),X(59),Y(v),v===0?'#9eafc4':'#dde6f1')+text(left-7,Y(v)+5,fmt(v),'end');
  for(const i of tiny?[0,23,49,59]:[0,12,22,32,49,59]){
    const a=i===49?'end':i===0?'start':'middle';
    out+=text(X(i),base+24,'04:0'+fmt((18+i)/10,1),a,i>40?'#12284a':'#455f7d',i>40?800:550);
  }
  out+=path(X(49),top-6,X(49),base,'#102949','5 4',1.6)+text(X(49)-5,17,'Phát dự báo','end','#12284a',800);
  out+=text(X(59),17,'Đích','middle','#a4470c',800);
  const line=D.x.slice(0,shown?60:50).map((v,i)=>X(i)+','+Y(v)).join(' ');
  out+=`<polyline fill="none" points="${line}" stroke="#1057cc" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="${X(49)}" cy="${Y(D.x[49])}" r="5.5" fill="#1057cc" stroke="white" stroke-width="2"/>`;
  const x=X(59),y=Y(D.forecast);
  if(shown)out+=path(x,Y(D.x[59]),x,y,'#b1450b','4 3',2.5)+`<circle cx="${x}" cy="${Y(D.x[59])}" r="5.5" fill="#1057cc" stroke="white" stroke-width="2"/>`;
  out+=`<rect x="${x-6}" y="${y-6}" width="12" height="12" fill="#b1450b" stroke="white" stroke-width="1.5" transform="rotate(45 ${x} ${y})"/>`;
  svg.innerHTML=out;
}
function forecast(){
 const before=`Phát lúc <strong>04:06,7</strong> cho <strong>04:07,7</strong>. Phải chờ đến mốc đích mới tính được sai số.`;
 const after=`Thực tế tại <strong>04:07,7</strong> là ${fmt(D.x[59],4)} m/s². Đây là sai số tuyệt đối của một dự báo, tính trước khi làm tròn.`;
 const hint=shown?'So hai điểm ở cùng mốc đích. Đoạn thẳng đứng nối hình thoi và chấm tròn cho biết mô hình lệch bao xa.':'Trục ngang là thời gian, trục dọc là gia tốc. Đường xanh là số đo. Hình thoi là dự báo cho một giây sau vạch dọc.';
 return chart(`<div class="charthead"><strong>Gia tốc X sau lọc · m/s²</strong><div class="legend"><span><i></i>Đo được</span><span><i class="diamond"></i>Dự báo</span></div></div>
 <svg id="plot" role="img" aria-label="Gia tốc X theo thời gian. Đã quan sát đến ${shown?'04:07,7':'04:06,7'}. Dự báo cho 04:07,7 là ${fmt(D.forecast,4)} mét trên giây bình phương."></svg>
 <div class="scope"><span>LSTM 6 kênh · Seed 42</span><span>${shown?'Đã dự báo':'Đo lúc 04:06,7'} <strong>${fmt(shown?D.forecast:D.x[49],4)} m/s²</strong></span></div>`,
 read(hint,`${shown?'Lệch ':''}${fmt(shown?absError:D.forecast,4)} <small>m/s²</small>`,shown?after:before,
 `<button id="reveal" class="action">${shown?'Quay về lúc dự báo':'Xem thực tế'}<span aria-hidden="true">${shown?'↶':'→'}</span></button>`));
}
function bar(value,cls='',offset=0,threshold=null){
 return `<div class="track" aria-hidden="true"><i class="${cls}" style="left:${offset}%;width:${value}%"></i>${threshold==null?'':`<i class="threshold" style="left:${threshold}%"></i>`}</div>`;
}
function compare(){
 const data=D.rmse[pooled?'pooled':'macro'], best=data.indexOf(Math.min(...data));
 const labels=['LSTM 6 kênh','Tự hồi quy (AR)','Giữ nguyên'];
 const bars=data.map((v,i)=>`<div><div class="line"><span>${labels[i]}</span><strong>${fmt(v,4)}</strong></div>${bar(100*v/.8,i===best?'':'grey')}</div>`).join('');
 return chart(`<div class="charthead"><strong>RMSE · m/s²</strong><div class="seg" role="group" aria-label="Cách tính"><button data-mode="macro" aria-pressed="${!pooled}">Mỗi tài xế</button><button data-mode="pooled" aria-pressed="${pooled}">Gộp mốc</button></div></div>
 <div class="bars">${bars}</div><div class="scope">Thang 0–0,8 m/s² · 469.780 mốc · LSTM lấy trung bình 3 lần chạy</div>`,
 read('Thanh càng ngắn, sai số càng nhỏ. RMSE phạt nặng các lần lệch lớn. Hãy đổi cách tính để xem thứ hạng thay đổi.',
 labels[best],pooled?'Sai số thấp nhất khi mỗi mốc có trọng số bằng nhau. Người có nhiều mốc ảnh hưởng lớn hơn đến kết quả.':'Sai số thấp nhất khi mỗi tài xế có trọng số bằng nhau, dù số mốc của từng người khác nhau.'));
}
function matching(){
 const tracks=D.intervals.map(([a,b,iou],i)=>`<div><div class="line"><span>${['Nhãn phanh','RF','ET-hold'][i]}</span><small>${fmt(a,1)} – ${fmt(b,1)} s</small>
 <strong>${i?'IoU '+fmt(100*iou,1)+'%':fmt(b-a,1)+' s'}</strong></div>${bar((b-a)*25,['','bad','good'][i],(a-150)*25)}</div>`).join('');
 return chart(`<div class="charthead"><strong>Thời gian trong chuyến · giây</strong><span class="legend">Ngưỡng ghép 30%</span></div>
 <div class="tracks" style="--a:${(D.intervals[0][0]-150)*25}%;--b:${(D.intervals[0][1]-150)*25}%">${tracks}<div class="numbers">${[150,151,152,153,154].map(t=>'<span>'+t+' s</span>').join('')}</div></div>
 <div class="scope">Hai vạch đứt đánh dấu lúc bắt đầu và kết thúc phanh theo nhãn.</div>`,
 read('Phần thanh màu nằm giữa hai vạch là phần giao. Chia thời lượng này cho tổng thời gian có ít nhất một trong hai đoạn để tính IoU.',
 '0,4 / 2,8 <small>= 14,3%</small>','RF báo quá ngắn nên hụt ngưỡng. ET-hold trùng 1,9 giây trên tổng 3,5 giây, đạt 54,3% dù bắt đầu trễ 0,9 giây.'));
}
function recognition(){
 const heads=['Macro-F1','Đúng / 226','Báo nhầm','Nhầm/giờ'];
 const row=r=>`<div class="row"><b>${r.model}</b>${[fmt(r.f,4),r.tp,r.fp,fmt(r.rate,2)].map((v,i)=>`<span class="${i===1?'blue':i===3?'warn':''}" data-col="${heads[i]}">${v}</span>`).join('')}</div>`;
 return chart(`<div class="charthead"><strong>Ghép đúng và báo nhầm</strong><span class="legend">IoU từ 30%</span></div>
 <div class="table"><div class="row"><span>Mô hình</span>${heads.map(v=>'<span>'+v+'</span>').join('')}</div>${D.bars.map(row).join('')}</div>
 <div class="scope">Macro-F1 trung bình theo tài xế. Các số đếm gộp trên 133,665 phút đủ điều kiện chấm.</div>`,
 read('Đọc ngang từng hàng. Đếm số sự kiện tìm được, sau đó xem có bao nhiêu lần báo không ghép được với nhãn.',
 '119 / 226','ET-hold tìm được nhiều sự kiện nhất trong ba cách, nhưng báo nhầm 297 lần. So với RF, mô hình tìm thêm 74 sự kiện và báo nhầm thêm 128 lần.'));
}
function coverage(){
 const bars=D.coverage.map(([hits,n],i)=>`<div><div class="line"><span>${i?'Đích có nhãn phanh':'Tất cả các mốc'}</span><strong>${fmt(hits/n*100,2)}%</strong></div>${bar(100*hits/n,i?'bad':'',0,90)}<div class="numbers"><span>${fmt(hits)} / ${fmt(n)} mốc nằm trong dải</span></div></div>`).join('');
 return chart(`<div class="charthead"><strong>Độ phủ thực đo</strong><div class="legend"><span><i class="target"></i>Mục tiêu 90%</span></div></div>
 <div class="bars">${bars}</div><div class="scope">Thang 0–100% · Mẫu số là số mốc thời gian. Mỗi lần phanh có thể chứa nhiều mốc.</div>`,
 read('Thanh cho biết tỷ lệ giá trị thật nằm giữa hai biên dự báo. Vạch đứt là mục tiêu khi hiệu chỉnh trên dữ liệu xác thực.',
 '47,10%','Hơn một nửa số đo khi phanh nằm ngoài dải. Độ phủ chung 89,10% che khuất điểm yếu này. Cần thử thêm trên người và xe mới.'));
}
function render(){
 $('#steps').innerHTML=subjects.map((v,i)=>`<button data-jump="${i}" aria-label="Cảnh ${i+1}. ${v}" ${scene===i?'aria-current="step"':''}><b>${i+1}</b><span>${v}</span></button>`).join('');
 $('#scene').innerHTML=`<div class="topic">${categories[scene]}</div><h1 tabindex="-1">${names[scene]}</h1>`+[forecast,compare,matching,recognition,coverage][scene]();
 $('#prev').disabled=scene===path()[0];
 $('#next').innerHTML=(scene===path().at(-1)?'Kết luận':'Tiếp theo')+' <span aria-hidden="true">→</span>';
 $('#route').lastChild.nodeValue=plan===2?'Lộ trình':plans[plan][0];
 $('#route').setAttribute('aria-label','Chọn lộ trình. Đang dùng '+plans[plan][0]);
 lineChart();
}
function openPanel(title,html){
 if(!modal.open)trigger=document.activeElement;
 $('#heading').textContent=title;$('#content').innerHTML=html;
 if(!modal.open)modal.showModal();
 modal.scrollTop=0;$('#close').focus();
}
function routes(){
 openPanel('Bạn có bao lâu?',`<p>Chọn thời lượng để đổi thứ tự khi bấm Tiếp theo. Bạn tự chuyển cảnh. Chọn trực tiếp một cảnh ngoài lộ trình sẽ mở lại đủ năm cảnh.</p>
 ${plans.map(([name,list,note],i)=>`<button class="choice" data-plan="${i}">${name} · Cảnh ${list.map(j=>j+1).join(' → ')}<span>${note}</span></button>`).join('')}
 <p class="hint">Dùng phím ← hoặc → để chuyển cảnh. Nhấn Esc để đóng hộp thoại. Chọn Gợi ý nói để xem lời dẫn và câu hỏi phản biện.</p>`);
}
function end(){
 openPanel('Kết luận trong 15 giây',`<p class="quote">Sau một giây, cả AR và LSTM đều dự báo sát hơn cách giữ nguyên giá trị cuối. ET-hold tìm được 119 trong 226 sự kiện nhưng báo nhầm 297 lần. Em cần kiểm chứng trên người và xe mới trước khi đề xuất ứng dụng cảnh báo.</p>
 <p class="hint">Cả 12 chuyến có nhãn đều thuộc kịch bản lái gấp. Các thử nghiệm V2.1 mang tính thăm dò.</p><button class="back" data-plan="${plan}">Quay về đầu lộ trình</button>`);
}
function notes(){
 const scripts=[
  shown?'Giá trị đo sau một giây là −0,0951 m/s². Em lấy độ lớn của hiệu trước khi làm tròn, được 1,7758 m/s². Đây là sai số của một lần dự báo.':'Từ 50 mẫu gần nhất trên sáu kênh, LSTM dự báo gia tốc X sau một giây. Hình thoi là giá trị dự báo. Em sẽ mở số đo ở đúng mốc đích để đối chiếu.',
  'Nếu mỗi tài xế có một phiếu, LSTM có RMSE thấp nhất. Khi gộp mọi mốc thời gian, AR đứng đầu. Cả hai đều giảm sai số so với giữ nguyên giá trị cuối.',
  'RF có báo phanh nhưng chỉ kéo dài 0,4 giây. Nhãn kéo dài 2,8 giây. Tỷ lệ trùng 14,3% chưa đủ để ghép. ET-hold đạt 54,3%, vượt ngưỡng 30%.',
  'So với ET, ET-hold phát hiện thêm 16 sự kiện và giảm 159 báo nhầm. So với RF, ET-hold vẫn báo nhầm nhiều hơn 128 lần.',
  'Khoảng 89 trong 100 số đo nằm trong dải khi xét toàn bộ dữ liệu. Nếu chỉ xét các mốc phanh, con số giảm còn khoảng 47. Mục tiêu 90% chưa bảo đảm cho từng tình huống.'
 ];
 const qa=[
 ['Vì sao dùng gia tốc X?','Đây là tín hiệu chuyển động đo trực tiếp trên điện thoại. Hướng trục phụ thuộc cách đặt máy và tín hiệu còn ảnh hưởng của trọng lực. Không thể đọc trực tiếp thành tốc độ xe.'],
 ['Vì sao ưu tiên trung bình theo người?','Mục tiêu là so sánh trên tài xế chưa tham gia huấn luyện trong từng lượt. D2 chiếm 193.519 trong 469.780 mốc ở đích một giây. Gộp mốc sẽ cho người này trọng số lớn hơn.'],
 ['Báo đúng loại mà vẫn bị phạt hai lần?','Một đoạn thật không được ghép tạo một bỏ sót. Một đoạn dự đoán không được ghép tạo một báo nhầm. Đó là hai phía của cùng phép đối chiếu.'],
 ['Có thể nói mô hình đúng 42,7% không?','Macro-F1 là điểm cân bằng giữa tỷ lệ báo đúng và tỷ lệ tìm được tính theo từng lớp rồi lấy trung bình. Ở đây còn lấy trung bình theo người. ET-hold ghép đúng 119 trong 416 lần báo, tìm được 119 trong 226 sự kiện thật.'],
 ['Tại sao độ phủ chung gần 90%?','Có 390.016 mốc chưa biết nhãn trong tổng số 469.780 mốc. Mốc phanh chỉ là một nhóm nhỏ. Tỷ lệ chung không phản ánh riêng nhóm này.']
 ];
 const extra={
  1:'Trong mỗi lượt, người kiểm thử không góp dữ liệu để huấn luyện hay chọn cấu hình. Ở năm mốc đã kiểm tra trên chuyến này, thay mẫu tương lai không làm thay đổi các dự báo đã phát. Phép thử này chỉ bao quát một chuyến.',
  2:'Không thể quy toàn bộ cải thiện cho việc giữ trạng thái. ET và ET-hold còn dùng ngưỡng khác nhau ở 4 trong 5 lượt. Khi so cùng ngưỡng trên tập xác thực, điểm trung bình tăng nhưng lượt 3 giảm.',
  4:'Một mốc phanh được tính theo nhãn ở đích. Ví dụ ở cảnh đầu, lúc phát dự báo đang phanh nhưng một giây sau nhãn đã về nền. Cặp này thuộc nhóm nền khi chấm độ phủ.'
 };
 const follow=plan===3&&extra[scene]?'<h3>Phản biện thêm · 1 phút</h3><p>'+extra[scene]+'</p>':'';
 openPanel('Gợi ý nói · Cảnh '+(scene+1),`<p class="quote">${scripts[scene]}</p><h3>${qa[scene][0]}</h3><p>${qa[scene][1]}</p>${follow}${scene===0&&!shown?'<p class="hint">Đóng hộp thoại và bấm Xem thực tế để chuyển đến mốc đích.</p>':''}`);
}
function data(){
 openPanel('Nguồn và giới hạn',`<p><strong>Phân tích chuỗi thời gian cảm biến điện thoại để nhận dạng sự kiện lái xe và dự báo ngắn hạn tín hiệu chuyển động</strong></p>
 <h3>Phạm vi dữ liệu</h3><p>Q-Motion V1 có 81 phiên nguồn, 80 phiên đủ cặp cảm biến điện thoại, 5 tài xế và một xe. Sau xử lý còn 474.500 mốc ở 10 Hz, tương ứng 13,18 giờ. Tác giả công bố 12,9 giờ theo mô tả nguồn.</p>
 <p>Đánh giá nhận dạng trên 133,665 phút đủ điều kiện trong 12 chuyến lái gấp có nhãn. Có 63 lần tăng tốc, 136 lần phanh và 27 lần vào cua. Chuyến thiếu nhãn vẫn dùng được cho dự báo.</p>
 <h3>Đánh giá theo người</h3><p>Mỗi lượt có 3 người cho huấn luyện, 1 người cho xác thực, 1 người cho kiểm thử. Mỗi người làm kiểm thử một lần. Nhóm đã xem kết quả gốc trước khi làm V2.1. Cần dữ liệu độc lập để xác nhận.</p>
 <p class="hint">Bản mẫu V2.2 dùng lại kết quả qmv1 và qm21. Cảnh 1 và 3 cùng chuyến D1 nhưng khác thời điểm. Các cảnh còn lại tổng hợp nhiều chuyến.</p>
 <p class="hint">Nguồn dữ liệu trích và xử lý từ Fernandes và cộng sự, Q-Motion V1, Mendeley Data, DOI 10.17632/p5376m6xfc.1, CC BY-NC 4.0. Phông chữ Manrope, SIL OFL 1.1.</p>`);
}
const fold=v=>v.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replaceAll('đ','d').replace(/[^a-z0-9]/g,'');
function filterTerms(){
 query=$('#search').value;
 const matches=D.terms.filter(t=>fold([t.id,t.group,t.name,t.meaning].join(' ')).includes(fold(query)));
 $('#list').innerHTML=matches.map(t=>`<button class="term" data-term="${t.id}">${esc(t.name)}<small>${esc(t.group)}</small></button>`).join('')||'<p>Không có kết quả. Thử “sai số”, “độ phủ” hoặc “F1”.</p>';
}
function glossary(){
 openPanel(D.terms.length+' thuật ngữ',`<label for="search">Tìm theo tên, viết tắt hoặc ý nghĩa</label><input type="search" id="search" placeholder="Ví dụ RMSE, bao nham, ACF"><div id="list"></div>`);
 $('#search').value=query;filterTerms();$('#search').addEventListener('input',filterTerms);$('#search').focus();
}
function term(id){
 const t=D.terms.find(o=>o.id===id);
 const example=scene===0&&!shown&&id==='horizon'?'Tại 04:06,7, mô hình dự báo cho 04:07,7. Sau khi đến mốc đích mới có thể đối chiếu với số đo.':t.example;
 openPanel(t.name,`<p class="quote">${esc(t.meaning)}</p><h3>Cách đọc</h3><p>${esc(t.how)}</p><h3>Ví dụ trong dự án</h3><p>${esc(example)}</p><h3 class="warn">Điểm dễ nhầm</h3><p>${esc(t.caution)}</p><button class="back" data-list="yes">← Tra thuật ngữ khác</button>`);
}
$('#route').onclick=routes;
$('#terms').onclick=()=>{query='';glossary()};
$('#data').onclick=data;
$('#notes').onclick=notes;
$('#next').onclick=()=>step(1);
$('#prev').onclick=()=>step(-1);
$('#close').onclick=()=>modal.close();
modal.addEventListener('close',()=>{if(trigger?.isConnected)trigger.focus({preventScroll:true})});
document.addEventListener('click',e=>{
 const b=e.target.closest('button');if(!b)return;
 const d=b.dataset;
 if(d.jump)go(+d.jump);
 if(d.plan){modal.close();plan=+d.plan;trigger=null;go(path()[0])}
 if(d.mode){pooled=d.mode==='pooled';render();$('button[data-mode="'+d.mode+'"]').focus({preventScroll:true})}
 if(b.id==='reveal'){shown=!shown;render();$('#reveal').focus({preventScroll:true})}
 if(d.term){if(!modal.open)query='';term(d.term)}
 if(d.list)glossary();
});
document.addEventListener('keydown',e=>{
 if(modal.open&&e.key==='Escape'){e.preventDefault();modal.close();return}
 if(modal.open||e.altKey||e.metaKey||e.ctrlKey||e.shiftKey||e.repeat)return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();step(e.key==='ArrowRight'?1:-1)}
});
render();
new ResizeObserver(lineChart).observe($('#scene'));
document.fonts.ready.then(lineChart);
