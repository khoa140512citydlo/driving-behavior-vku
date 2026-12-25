import {test,expect} from '@playwright/test'
import {readFileSync} from 'node:fs'
import type {Index,Detail,ForecastRow} from '../src/data'

const read=<T,>(path:string)=>JSON.parse(readFileSync('public/data/'+path+'.json','utf8')) as T
const index=read<Index>('index')
const brake=index.examples.find(e=>e.kind==='brake')
const session=brake?.session??index.sessions[0].session
const origin=brake?.idx??100
const vi=(x:number,n=4)=>x.toLocaleString('vi-VN',{minimumFractionDigits:n,maximumFractionDigits:n})
const faults:string[]=[]

test('GRU · thay các dự báo tương lai không làm đổi số liệu tại mốc đang phát',async({page})=>{
  await page.goto('/#replay')
  await page.getByTestId('model').selectOption('GRU-6')
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  const before=await page.locator('main').textContent()
  await page.route('**/data/v23/gru/'+session+'.json',async route=>{
    const copy=await (await route.fetch()).json() as Pick<Detail,'idx'|'forecast'>
    for(const arr of Object.values(copy.forecast)){
      copy.idx.forEach((t,i)=>{if(t>origin&&arr[i]!==null)arr[i]=654321.12})
    }
    await route.fulfill({json:copy})
  })
  await page.reload()
  await expect(page.getByTestId('model')).toHaveValue('GRU-6')
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  expect(await page.locator('main').textContent()).toEqual(before)
  await page.getByTestId('seek').evaluate((input,t)=>{
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value')!.set!.call(input,String(t))
    input.dispatchEvent(new Event('input',{bubbles:true}))
  },origin+1)
  await expect(page.getByTestId('future-now')).toHaveText(vi(654321.12))
})

test.beforeEach(async({page,context,baseURL})=>{
  faults.length=0
  test.skip(!brake||index.smoke||index.run_id!=='qmv1','Cần bản đầy đủ qmv1')
  await context.route('**/*',route=>{
    const origin=new URL(route.request().url()).origin
    if(origin===new URL(baseURL!).origin)return route.continue()
    faults.push('Truy cập ngoài '+origin)
    return route.abort()
  })
  page.on('pageerror',error=>faults.push(error.message))
  page.on('console',msg=>{if(msg.type()==='error')faults.push(msg.text())})
})
test.afterEach(()=>expect(faults).toEqual([]))

test('GRU · đối chiếu sai số cả chuyến và theo dõi đúng lần phát khi chuyển sang phát lại',async({page})=>{
  const d=read<Detail>(session)
  const trip=read<Pick<Detail,'idx'|'forecast'>>('v23/gru/'+session)
  const forecasts=trip.forecast['GRU-6:44:10']
  const measured=new Map(d.idx.map((t,i)=>[t,d.signals[0][i]]))
  const errors=forecasts.flatMap((p,i)=>p===null?[]:[p-measured.get(trip.idx[i]+10)!])
  const rmse=Math.sqrt(errors.reduce((s,e)=>s+e*e,0)/errors.length)
  const mae=errors.reduce((s,e)=>s+Math.abs(e),0)/errors.length
  const pred=forecasts[trip.idx.indexOf(origin)]!
  const actual=measured.get(origin+10)!
  await page.goto('/#forecast')
  await expect(page.getByTestId('session')).toHaveValue(session)
  await page.getByTestId('model').selectOption('GRU-6')
  await page.getByTestId('seed').selectOption('44')
  await expect(page.getByTestId('session-rmse')).toHaveText(vi(rmse))
  await expect(page.getByTestId('session-mae')).toHaveText(vi(mae))
  await expect(page.getByRole('button',{name:'Dải 90%'})).toHaveCount(0)
  const row=page.getByRole('table',{name:'Kiểm tra sai số'}).getByRole('row').filter({hasText:vi(pred)})
  await expect(row).toContainText(vi(actual))
  await row.getByRole('button',{name:'Xem mốc'}).click()

  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin))
  await expect(page.getByTestId('model')).toHaveValue('GRU-6')
  await expect(page.getByTestId('seed')).toHaveValue('44')
  await expect(page.getByTestId('future-now')).toHaveText(vi(pred))
  await expect(page.getByTestId('true-10')).toHaveText('Đang chờ')
  await expect(page.getByTestId('err-10')).toHaveText('—')
  await page.getByRole('button',{name:'Xem thực tế',exact:true}).click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(origin+10))
  await expect(page.getByTestId('true-10')).toHaveText(vi(actual))
  await expect(page.getByTestId('err-10')).toHaveText(vi(Math.abs(pred-actual)))
})

test('GRU · mở rộng bảng, so sánh trung bình theo người và gộp mốc trên ba seed',async({page})=>{
  const scores=read<{forecast:ForecastRow[]}>('v23/gru/index').forecast
  await page.goto('/#compare')
  const row=page.getByRole('table',{name:'Chỉ số dự báo'}).getByRole('row').filter({hasText:'GRU'})
  const leader=page.getByTestId('rmse-leader')
  await expect(leader).toContainText('LSTM 6 kênh')
  await expect(row).toHaveCount(0)
  await page.getByRole('button',{name:'Thêm ARIMA, LSTM 1 kênh và GRU'}).click()
  for(const driver of ['Mean','All']){
    if(driver==='All')await page.getByRole('button',{name:'Gộp mốc',exact:true}).click()
    const rows=scores.filter(r=>r.driver===driver&&r.h===10&&r.scenario==='All'&&r.label===-2)
    expect(rows).toHaveLength(3)
    const rmse=vi(rows.reduce((s,r)=>s+r.rmse!,0)/rows.length)
    await expect(row).toContainText(rmse)
    await expect(row).toContainText(vi(rows[0].n,0))
    await expect(row).toContainText('42, 43, 44')
    await expect(leader).toContainText('GRU 6 kênh')
    await expect(leader).toContainText(rmse)
  }
  await page.getByRole('button',{name:'Ẩn ARIMA, LSTM 1 kênh và GRU'}).click()
  await expect(row).toHaveCount(0)
  await expect(leader).toContainText('AR')
})

test('GRU · bỏ qua chuyến lệch mốc và vẫn sử dụng được LSTM khi thiếu bảng điểm',async({page})=>{
  const path='**/data/v23/gru/'+session+'.json'
  const trip=read<{idx:number[]}>('v23/gru/'+session)
  trip.idx[trip.idx.indexOf(origin)]++
  await page.route(path,route=>route.fulfill({json:trip}))
  await page.goto('/#forecast')
  const model=page.getByTestId('model')
  await expect(model).toHaveValue('LSTM-6')
  await expect(model.locator('option[value="GRU-6"]')).toHaveCount(0)
  const rmse=await page.getByTestId('session-rmse').innerText()
  await page.unroute(path)
  await page.route('**/data/v23/gru/index.json',route=>route.fulfill({status:204}))
  await page.reload()
  await expect(model).toHaveValue('LSTM-6')
  await expect(model.locator('option[value="GRU-6"]')).toHaveCount(0)
  await expect(page.getByTestId('session-rmse')).toHaveText(rmse)
})
