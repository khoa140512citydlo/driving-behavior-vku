import {test,expect,type Page} from '@playwright/test'
import {readFileSync,mkdirSync,writeFileSync,existsSync} from 'node:fs'
import type {Index,Detail} from '../src/data'
import {compatible,withExperiment,type Lab} from '../src/experiment'

const read=<T,>(name:string)=>JSON.parse(readFileSync('public/data/'+name+'.json','utf8')) as T
const data=read<Index>('index')
const lab=existsSync('public/data/lab.json')?read<Lab>('lab'):null
const brake=data.examples.find(e=>e.kind==='brake')
const first=data.sessions.find(s=>s.session===brake?.session)??data.sessions[0]
const file=read<Detail>(first.session)
const path=process.env.V22_EVIDENCE_DIR??'evidence/v22/'+(process.env.V22_PACKAGED?'unpacked':'app')
mkdirSync(path,{recursive:true})
const vi=(x:number,places=4)=>x.toLocaleString('vi-VN',{minimumFractionDigits:places,maximumFractionDigits:places})
const errors:string[]=[]
test.beforeEach(async ({page,context})=>{
  errors.length=0
  await context.route('**/*',route=>{
    const url=new URL(route.request().url())
    if(url.origin===(process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'))return route.continue()
    errors.push('Mạng ngoài '+url.origin)
    return route.abort()
  })
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',msg=>{if(msg.type()==='error')errors.push(msg.text())})
  await page.goto('/#overview')
  await expect(page.locator('main canvas').first()).toBeVisible()
})
test.afterEach(()=>expect(errors).toEqual([]))
async function shot(page:Page,name:string){
  await page.evaluate(()=>document.fonts.ready)
  await page.waitForTimeout(270)
  const size=await page.evaluate(()=>[document.documentElement.scrollWidth,window.innerWidth])
  expect(size[0],name+' bị tràn ngang').toBeLessThanOrEqual(size[1])
  await page.screenshot({path:path+'/'+name+'.png'})
}
async function show(page:Page,id:string){
  if(!await page.locator('.sidebar').isVisible())await page.getByRole('button',{name:'Mở điều hướng'}).click()
  await page.getByTestId('nav-'+id).filter({visible:true}).click()
  await expect(page.getByTestId('nav-'+id).first()).toHaveAttribute('aria-current','page')
  await expect(page.locator('h1')).toBeVisible()
  if(id!=='recognition')await expect(page.locator('main canvas').first()).toBeVisible()
}
async function seek(page:Page,n:number){
  await page.getByTestId('seek').evaluate((el,value)=>{
    const set=Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!
    set.call(el,String(value));el.dispatchEvent(new Event('input',{bubbles:true}))
  },n)
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(n))
}

test('7 màn hình dùng đúng kết quả cục bộ, ba độ rộng chính',async({page})=>{
  for(const [w,h] of [[1440,900],[1024,768],[390,844]]){
    await page.setViewportSize({width:w,height:h})
    for(const id of ['overview','explore','analysis','recognition','forecast','compare','replay']){
      await show(page,id)
      await shot(page,id+'-'+w)
    }
  }
  for(const [w,h] of [[1366,768],[820,1180],[768,1024],[320,760]]){
    await page.setViewportSize({width:w,height:h})
    await show(page,'overview');await shot(page,'overview-'+w)
    await show(page,'replay');await shot(page,'replay-'+w)
  }
})
test('Mở phanh, kiểm tra nguồn, tua lùi và che tương lai',async({page})=>{
  await page.getByTestId('open-replay').click()
  const tick=brake?.idx??file.idx[100], i=file.idx.indexOf(tick)
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(tick))
  await expect(page.getByTestId('actual-now')).toHaveText(vi(file.signals[0][i]!))
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await expect(page.getByTestId('err-10')).toHaveText('—')
  if(brake){
    await expect(page.getByTestId('label-now')).toHaveText('Phanh')
    await expect(page.getByTestId('pred-now')).toHaveText(['Nền','Tăng tốc','Phanh','Vào cua'][brake.pred])
  }
  const forecast=file.forecast['LSTM-6:42:10'][i]!
  await expect(page.getByTestId('future-now')).toHaveText(vi(forecast))
  await page.getByRole('button',{name:'Xem sau 2 giây'}).click()
  const target=file.signals[0][file.idx.indexOf(tick+10)]!
  await expect(page.getByTestId('true-10')).toHaveText(vi(target))
  await expect(page.getByTestId('err-10')).toHaveText(vi(Math.abs(target-forecast)))
  await expect(page.getByTestId('worked-error')).toContainText(vi(Math.abs(target-forecast)))
  await page.locator('#content .panel').last().screenshot({path:path+'/doi-chieu-phanh.png'})
  await seek(page,tick)
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await expect(page.getByTestId('worked-error')).toHaveCount(0)
  await page.getByTestId('model').selectOption('AR')
  await expect(page.getByTestId('future-now')).toHaveText(vi(file.forecast['AR:0:10'][i]!))
  await page.getByTestId('model').selectOption('LSTM-6')
  await page.getByRole('button',{name:'2 s',exact:true}).click()
  await expect(page.getByTestId('future-now')).toHaveText(vi(file.forecast['LSTM-6:42:20'][i]!))
  if(!data.smoke){
    await page.getByTestId('seed').selectOption('44')
    await expect(page.getByTestId('future-now')).toHaveText(vi(file.forecast['LSTM-6:44:20'][i]!))
  }
  await page.getByTestId('speed').selectOption('5')
  await page.getByTestId('play').click();await page.waitForTimeout(300)
  await page.getByTestId('play').click()
  expect(Number(await page.getByTestId('clock').getAttribute('data-tick'))).toBeGreaterThan(tick)
  await page.getByRole('button',{name:/toàn chuyến/i}).click()
  await expect(page.getByTestId('play')).toBeDisabled()
  await page.getByRole('button',{name:'Theo thời gian'}).click()
  await seek(page,tick-3)
  for(const name of ['data-last-observed','data-last-issued','data-last-label'])
    expect(Number(await page.getByTestId('replay-chart').getAttribute(name))).toBeLessThanOrEqual(tick-3)
  await page.getByTestId('event').selectOption('0')
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(file.events[0].start))
  await page.getByRole('button',{name:'Về đầu'}).click()
  if(file.idx[0]>0)await expect(page.getByTestId('missing')).toBeVisible()
  const other=data.sessions.find(s=>!s.annotated)!
  await page.getByTestId('session').selectOption(other.session)
  await expect(page.getByTestId('unlabelled')).toBeVisible()
  await shot(page,'thieu-nhan')
  writeFileSync(path+'/doi-chieu.json',JSON.stringify({run_id:data.run_id,session:first.session,idx:tick,model:'LSTM-6',seed:42,h:10,target,forecast,error:Math.abs(target-forecast),labels:brake},null,2))
})
test('Mở ví dụ nhận nhầm và kiểm tra RMSE theo từng mốc',async({page})=>{
  await show(page,'recognition')
  const chosen=data.examples.find(e=>e.model==='RF'&&e.kind==='confusion'&&e.y!==e.pred)!
  const cell=page.locator('table.matrix tbody tr').nth(chosen.y).locator('button').nth(chosen.pred)
  await cell.click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(chosen.idx))
  await expect(page.getByTestId('session')).toHaveValue(chosen.session)
  await show(page,'forecast')
  await page.getByTestId('session').selectOption(first.session)
  await page.getByTestId('model').selectOption('Persistence')
  const m=new Map(file.idx.map((t,i)=>[t,file.signals[0][i]!]))
  const errors=file.forecast['Persistence:0:10'].flatMap((v,i)=>v==null?[]:[(m.get(file.idx[i]+10)!-v)**2])
  const expected=Math.sqrt(errors.reduce((a,b)=>a+b,0)/errors.length)
  await expect(page.getByTestId('session-rmse')).toHaveText(vi(expected))
  await show(page,'compare')
  const avg=data.forecast.filter(r=>r.h===10&&r.label===-2&&r.scenario==='All'&&r.model==='LSTM-6'&&r.driver==='Mean')
  const mean=avg.reduce((a,r)=>a+r.rmse!,0)/avg.length
  await expect(page.getByRole('table',{name:'Chỉ số dự báo'}).getByText(vi(mean),{exact:true}).first()).toBeVisible()
  for(const dimension of ['Tài xế','Seed','Kịch bản','Nhãn tại đích']){
    await page.getByTestId('dimension').selectOption(dimension)
    await expect(page.locator('table tbody tr').first()).toBeVisible()
  }
  await show(page,'explore')
  await page.getByLabel('Kênh cảm biến').selectOption('5')
  await expect(page.getByText('Phút:giây · rad/s',{exact:true})).toBeVisible()
})
test('Dự báo sai lớn, ví dụ bỏ sót và từng tài xế',async({page})=>{
  test.skip(data.smoke||!data.outlier,'Chỉ có trong bản đánh giá đầy đủ')
  const outlier=data.outlier!
  await show(page,'forecast')
  await page.getByRole('button',{name:'Phát lại mốc này'}).click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(outlier.idx))
  if(outlier.session.includes('Pressure'))await expect(page.getByTestId('session').locator('option:checked')).toHaveText(/Thay đổi áp suất lốp/)
  await expect(page.getByTestId('future-now')).toHaveText(vi(outlier.pred))
  await page.getByRole('button',{name:'Xem sau 2 giây'}).click()
  await expect(page.getByTestId('true-'+outlier.h)).toHaveText(vi(outlier.y))
  await page.locator('#content .panel').last().screenshot({path:path+'/du-bao-sai.png'})
  await show(page,'recognition')
  await page.getByRole('button',{name:/Một sự kiện bị bỏ sót/}).click()
  const missed=data.examples.find(e=>e.kind==='error')!
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(missed.idx))
  await expect(page.getByTestId('label-now')).toHaveText('Phanh')
  await expect(page.getByTestId('pred-now')).toHaveText('Nền')
  await show(page,'recognition')
  for(const r of data.recognition){
    await page.getByLabel('Bộ nhận dạng').selectOption(r.model)
    await page.getByRole('combobox',{name:'Tài xế',exact:true}).selectOption(r.driver)
    const buttons=page.locator('table.matrix button:enabled')
    await expect(buttons).toHaveCount(r.cm.flat().filter(x=>x>0).length)
  }
})

test('V2.1 · Chọn tài xế, đối chiếu sự kiện và phát lại từng quyết định ET',async({page})=>{
  test.skip(!lab||data.run_id!=='qmv1'||data.smoke,'Chưa có thí nghiệm tương thích')
  if(!lab)return
  expect(compatible(data,lab)).toBe(true)
  await page.getByTestId('open-lab').click()
  await expect(page).toHaveURL(/#lab$/)
  for(const [w,h] of [[1440,900],[1024,768],[390,844],[320,760]]){
    await page.setViewportSize({width:w,height:h})
    await shot(page,'lab-detection-'+w)
    await page.getByRole('button',{name:'Dải dự báo'}).click()
    await expect(page.getByTestId('band-target')).toBeVisible()
    await shot(page,'lab-bands-'+w)
    await page.getByRole('button',{name:'Nhận dạng',exact:true}).click()
  }
  await page.setViewportSize({width:1440,height:900})
  for(const v of lab.scores){
    await page.getByTestId('lab-model').selectOption(v.model)
    await page.getByTestId('lab-driver').selectOption(v.driver)
    const scores=lab.scores.filter(r=>r.model===v.model&&r.driver!=='All')
    const avg=scores.reduce((a,b)=>a+b.f1,0)/scores.length
    await expect(page.getByTestId('lab-f1')).toHaveText(vi(v.driver==='All'?avg:v.f1))
  }
  await page.getByTestId('lab-driver').selectOption('All')
  await page.getByTestId('lab-model').selectOption('ET-hold')
  await page.getByTestId('lab-baseline').selectOption('ET')
  const held=lab.events.find(e=>e.matches['ET-hold']&&!e.matches.ET)!
  await expect(page.getByTestId('lab-timeline')).toHaveAttribute('data-event-start',String(held.start))
  await page.getByTestId('event-replay').scrollIntoViewIfNeeded()
  await shot(page,'lab-et-vs-hold-1440')
  await page.getByTestId('lab-baseline').selectOption('RF')
  await page.getByLabel('Loại sự kiện').selectOption('2')
  await page.getByLabel('Kết quả ghép').selectOption('Khác đối chứng')
  const event=lab.events.find(e=>e.label===2&&!!e.matches['ET-hold']!==!!e.matches.RF)!
  await expect(page.getByTestId('lab-timeline')).toHaveAttribute('data-event-start',String(event.start))
  await page.getByTestId('event-replay').scrollIntoViewIfNeeded()
  await shot(page,'lab-match-1440')
  await page.getByTestId('event-replay').click()
  await expect(page.getByLabel('Bộ nhận dạng')).toHaveValue('ET-hold')
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(event.start))
  await expect(page.getByTestId('session')).toHaveValue(event.session)
  await seek(page,event.matches['ET-hold']!.start)
  await expect(page.getByTestId('pred-now')).toHaveText('Phanh')
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await page.getByLabel('Bộ nhận dạng').selectOption('ET')
  await expect(page.getByLabel('Bộ nhận dạng')).toHaveValue('ET')
  await show(page,'recognition')
  await expect(page.getByLabel('Bộ nhận dạng')).toHaveValue('ET')
  await expect(page.getByLabel('Bộ nhận dạng').locator('option[value="ET"]')).toHaveCount(1)
})

test('V2.1 · Dải 90% đồng bộ thời điểm đích trên nhiều chuyến và chỉ bật cho seed 42',async({page})=>{
  test.skip(!lab||data.run_id!=='qmv1'||data.smoke,'Chưa có thí nghiệm tương thích')
  if(!lab)return
  await show(page,'lab')
  await page.getByRole('button',{name:'Dải dự báo'}).click()
  const pct=(v:number)=>vi(100*v,1)+'%'
  for(const b of lab.bands){
    const trip=data.sessions.filter(s=>s.driver===b.driver).at(-1)!
    if(await page.getByTestId('band-driver').inputValue()!==b.driver){
      await page.getByTestId('band-driver').selectOption(b.driver)
      await expect(page.getByTestId('band-target')).toBeVisible()
    }
    await page.getByTestId('band-session').selectOption(trip.session)
    const d=read<Detail>(trip.session)
    await page.getByRole('button',{name:b.h===5?'0,5 s':b.h===10?'1 s':'2 s',exact:true}).click()
    await page.getByRole('button',{name:'Mốc sai số lớn nhất'}).click()
    const target=page.getByTestId('band-target')
    const origin=Number(await target.getAttribute('data-origin'))
    const fc=d.forecast['LSTM-6:42:'+b.h],pred=fc[d.idx.indexOf(origin)]!
    await expect(target).toHaveAttribute('data-target',String(origin+b.h))
    for(const value of [pred,pred-b.q,pred+b.q,d.signals[0][d.idx.indexOf(origin+b.h)]!])await expect(target).toContainText(vi(value))
    const y=new Map(d.idx.map((t,i)=>[t,d.signals[0][i]]))
    const errors=fc.flatMap((v,i)=>v===null?[]:[Math.abs(v-y.get(d.idx[i]+b.h)!)])
    await expect(page.getByTestId('trip-coverage')).toHaveText(pct(errors.filter(e=>e<=b.q).length/errors.length))
    for(const l of [0,2]){
      const row=lab.by_label.find(r=>r.h===b.h&&r.driver==='All'&&r.label===l)!
      await expect(page.getByTestId('coverage-'+l)).toContainText(pct(row.coverage!))
    }
  }
  await page.getByTestId('coverage-2').scrollIntoViewIfNeeded()
  await shot(page,'lab-coverage-1440')
  const origin=await page.getByTestId('band-target').getAttribute('data-origin')
  await page.getByRole('button',{name:'Phát lại từ lúc dự báo'}).click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',origin!)
  await expect(page.getByRole('button',{name:'2 s',exact:true})).toHaveAttribute('aria-pressed','true')
  await show(page,'forecast')
  const toggle=page.getByRole('button',{name:'Dải 90%'})
  await expect(toggle).toHaveAttribute('aria-pressed','false')
  await toggle.click()
  await expect(page.getByTestId('forecast-coverage')).toBeVisible()
  await page.getByTestId('seed').selectOption('43')
  await expect(toggle).toHaveCount(0)
  await page.getByTestId('model').selectOption('Persistence')
  await expect(toggle).toHaveCount(0)
})

test('V2.1 · Ẩn thí nghiệm không tương thích, kiểm tra mã từng quyết định ở mọi chuyến',async({page})=>{
  test.skip(!lab||data.run_id!=='qmv1'||data.smoke,'Chưa có thí nghiệm tương thích')
  if(!lab)return
  expect(compatible(data,{...lab,base_run:lab.run_id})).toBe(false)
  expect(compatible(data,{...lab,run_id:lab.base_run})).toBe(false)
  expect(compatible(data,{...lab,bands:lab.bands.slice(1)})).toBe(false)
  for(const s of data.sessions){
    const d=read<Detail>(s.session)
    const {pred}=withExperiment(d,lab)
    for(const model of ['ET','ET-hold'] as const){
      const decisions=new Map<number,number>()
      for(const [a,b,l] of lab.streams[s.session][model])for(let t=a;t<b;t+=2)decisions.set(t,l)
      expect(pred[model].length).toBe(d.idx.length)
      expect(pred[model].every((v,i)=>v===(decisions.get(d.idx[i])??-1))).toBeTruthy()
      expect(pred[model].filter(x=>x>=0).length).toBe(decisions.size)
    }
  }
  await page.route('**/data/lab.json',route=>route.fulfill({json:null}))
  await page.goto('/?base-only#lab')
  await expect(page.getByRole('heading',{name:'Tổng quan',exact:true})).toBeVisible()
  await expect(page.getByTestId('nav-lab')).toHaveCount(0)
  await expect(page.getByTestId('open-lab')).toHaveCount(0)
})
