import {test,expect,type Page} from '@playwright/test'
import {existsSync,readFileSync} from 'node:fs'
import type {Detail,Index} from '../src/data'
import {line} from '../src/chart'

const read=<T,>(id:string)=>JSON.parse(readFileSync('public/data/'+id+'.json','utf8')) as T
const index=read<Index>('index')
const brake=index.examples.find(s=>s.kind==='brake')
const origin=brake?.idx??100
const session=brake?.session??index.sessions[0].session
const d=read<Detail>(session)
const key=(h:number)=>'LSTM-6:42:'+h
const fmt=(v:number)=>v.toLocaleString('vi-VN',{minimumFractionDigits:4,maximumFractionDigits:4})
const value=(t:number)=>d.signals[0][d.idx.indexOf(t)]!
const pred=(t:number,h:number)=>d.forecast[key(h)][d.idx.indexOf(t)]!
const errors:string[]=[]

test.beforeEach(async({page,context})=>{
  test.skip(!brake||index.smoke||index.run_id!=='qmv1','Cần bản đầy đủ qmv1')
  errors.length=0
  const base=process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'
  await context.route('**/*',r=>{
    if(new URL(r.request().url()).origin===base)return r.continue()
    errors.push(r.request().url())
    return r.abort()
  })
  page.on('pageerror',e=>errors.push(e.message))
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
})
test.afterEach(()=>expect(errors).toEqual([]))

async function openReplay(page:Page){
  await page.goto('/#overview')
  await page.getByTestId('open-replay').click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin))
}
async function seek(page:Page,t:number){
  await page.getByTestId('seek').evaluate((el,v)=>{
    const input=el as HTMLInputElement
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,String(v))
    input.dispatchEvent(new Event('input',{bubbles:true}))
  },t)
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(t))
}

test('Phát lại V2.2 · mỗi hàng giữ một cặp phát và đích, xem rồi tua ngược cả ba khoảng',async({page})=>{
  await openReplay(page)
  for(const h of [10,5,20]){
    const y=value(origin+h),f=pred(origin,h),row=page.getByTestId('pair-'+h)
    await page.getByRole('button',{name:h===10?'1 s':h===5?'0,5 s':'2 s',exact:true}).click()
    await expect(row).toHaveAttribute('data-origin',String(origin))
    await expect(row).toHaveAttribute('data-target',String(origin+h))
    await expect(row).toContainText(fmt(f))
    await expect(row.getByTestId('true-'+h)).toHaveText('Đang chờ')
    await expect(row.getByTestId('err-'+h)).toHaveText('—')
    await page.getByRole('button',{name:'Xem thực tế',exact:true}).click()
    await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin+h))
    await expect(row).toHaveAttribute('data-origin',String(origin))
    await expect(row.getByTestId('true-'+h)).toHaveText(fmt(y))
    await expect(row.getByTestId('err-'+h)).toHaveText(fmt(Math.abs(f-y)))
    await expect(page.getByTestId('worked-error')).toContainText(fmt(Math.abs(f-y)))
    await expect(page.getByTestId('label-now')).toHaveText(['Nền','Tăng tốc','Phanh','Vào cua'][d.label[d.idx.indexOf(origin+h)]])
    await seek(page,origin)
    await expect(page.getByTestId('true-'+h)).toHaveText('Đang chờ')
    await expect(page.getByTestId('worked-error')).toHaveCount(0)
    await expect(page.getByTestId('replay-chart')).toHaveAttribute('data-last-observed',String(origin))
  }
})

test('Phát lại V2.2 · thay tương lai trong bộ nhớ vẫn giữ bảng, miền trục, chú giải, tooltip và hình',async({page})=>{
  await openReplay(page)
  const chart=page.getByTestId('replay-chart')
  const take=async()=>{
    await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin))
    await page.evaluate(()=>document.fonts.ready)
    const canvas=chart.locator('canvas').first()
    await expect(canvas).toBeVisible()
    const box=(await canvas.boundingBox())!
    await page.mouse.move(box.x+box.width*.92,box.y+box.height*.43)
    await page.waitForTimeout(250)
    const pixels=await chart.screenshot()
    const accessible=await page.locator('main').ariaSnapshot()
    const text=await page.locator('main').textContent()
    return {pixels,accessible,text}
  }
  const before=await take()
  await page.route('**/data/'+session+'.json',async route=>{
    const response=await route.fetch()
    const copy=await response.json() as Detail
    copy.idx.forEach((t,i)=>{
      if(t<=origin)return
      for(const arr of [...copy.signals,...copy.raw,...Object.values(copy.forecast)])arr[i]=876543.21
      for(const arr of Object.values(copy.pred))arr[i]=3
      copy.label[i]=3
    })
    copy.events=copy.events.filter(e=>e.start<=origin).map(e=>({...e,end:Math.min(e.end,origin)}))
    await route.fulfill({response,json:copy})
  })
  await page.reload()
  const after=await take()
  expect(after.text).toEqual(before.text)
  expect(after.accessible).toEqual(before.accessible)
  expect(after.pixels.equals(before.pixels)).toBe(true)
  await seek(page,origin+10)
  await expect(page.getByTestId('actual-now')).toHaveText(fmt(876543.21))
  await seek(page,origin)
  await expect(page.locator('main')).not.toContainText(fmt(876543.21))
  const back=await take()
  expect(back.pixels.equals(before.pixels)).toBe(true)
})

test('Phát lại V2.2 · ghim mốc, tạm dừng, lưu phiên và lịch sử tại biên',async({page})=>{
  await openReplay(page)
  await seek(page,d.idx[0]+48)
  await expect(page.getByTestId('pair-10')).toContainText('Thiếu lịch sử')
  await seek(page,d.idx[0]+49)
  await expect(page.getByTestId('pair-10')).toContainText(fmt(pred(d.idx[0]+49,10)))
  await seek(page,origin)
  await page.getByRole('button',{name:'Ghim mốc hiện tại'}).click()
  await seek(page,origin+6)
  await page.reload()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin+6))
  await expect(page.getByTestId('pair-10')).toHaveAttribute('data-origin',String(origin))
  await page.getByTestId('play').click()
  await expect(page.getByTestId('play')).toHaveAttribute('aria-label','Tạm dừng')
  await page.evaluate(()=>document.dispatchEvent(new Event('v22:pause')))
  await expect(page.getByTestId('play')).toHaveAttribute('aria-label','Phát')
  const now=await page.getByTestId('clock').getAttribute('data-tick')
  await page.waitForTimeout(220)
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',now!)
  await seek(page,origin-1)
  await expect(page.getByTestId('pair-10')).toHaveAttribute('data-origin',String(origin-1))
  await seek(page,d.idx.at(-1)!)
  await expect(page.getByTestId('pair-10')).toContainText('Cuối chuyến')
  await expect(page.getByTestId('worked-error')).toHaveCount(0)
  await page.getByRole('button',{name:'Xem lại toàn chuyến'}).click()
  await page.reload()
  await expect(page.getByRole('button',{name:'Xem lại toàn chuyến'})).toHaveAttribute('aria-pressed','true')
  await expect(page.getByTestId('play')).toBeDisabled()
})

test('Phát lại V2.2 · ngắt đoạn khi mất mốc hoặc đổi mã đoạn, chỉ hiện mất số đo khi đến đích',async({page})=>{
  const x=[10,11,12,14,15,16,17]
  const y=[1,1,1,1,1,1,1]
  const seg=[1,1,1,2,2,3,3]
  expect(line(x,y,12,17,2,seg).filter(p=>p[1]!=null)).toEqual([[12,1]])
  expect(line(x,y,16,16,2,seg,15)).toEqual([[16,1]])
  expect(line(x,y,16,16,2,seg,16)).toEqual([[16,null]])
  test.skip(!existsSync('public/data/v22.json'),'Chưa có dữ liệu về mã đoạn')
  await page.route('**/data/v22.json',async route=>{
    const response=await route.fetch()
    const extra=await response.json()
    extra.segments[session]=[[d.idx[0],origin+6,1],[origin+6,d.idx.at(-1)!+1,2]]
    await route.fulfill({response,json:extra})
  })
  await openReplay(page)
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await page.getByRole('button',{name:'Xem thực tế',exact:true}).click()
  await expect(page.getByTestId('true-10')).toHaveText('Khác đoạn')
  await expect(page.getByTestId('err-10')).toHaveText('—')
  await expect(page.getByTestId('worked-error')).toHaveCount(0)
  await seek(page,origin-1)
  await seek(page,origin+6)
  await expect(page.getByTestId('pair-10')).toContainText('Thiếu lịch sử')
  await page.unroute('**/data/v22.json')
  await page.route('**/data/'+session+'.json',async route=>{
    const response=await route.fetch()
    const copy=await response.json() as Detail
    copy.signals[0][copy.idx.indexOf(origin+10)]=null
    await route.fulfill({response,json:copy})
  })
  await page.reload()
  await seek(page,origin)
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await page.getByRole('button',{name:'Xem thực tế',exact:true}).click()
  await expect(page.getByTestId('true-10')).toHaveText('Thiếu số đo')
  await expect(page.getByTestId('err-10')).toHaveText('—')
})
