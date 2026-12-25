import {expect, test, type Page} from '@playwright/test'
import {readFileSync} from 'node:fs'
import type {Detail, Index} from '../src/data'
import type {Lab} from '../src/experiment'

// Tính giá trị đối chiếu từ các bảng xuất đầy đủ, độc lập với story24.json.
const fromData=<T,>(name:string)=>JSON.parse(readFileSync('public/data/'+name+'.json','utf8')) as T
const trip=fromData<Detail>('20240730_Aggressive_ami_db_2_46680')
const index=fromData<Index>('index')
const gru=fromData<Pick<Index,'forecast'>>('v23/gru/index')
const lab=fromData<Lab>('lab')
const origin=2467, target=origin+10
const predicted=trip.forecast['LSTM-6:42:10'][trip.idx.indexOf(origin)]!
const observed=trip.signals[0][trip.idx.indexOf(target)]!
const error=Math.abs(observed-predicted)
const vi=(v:number,digits=3)=>v.toLocaleString('vi-VN',{minimumFractionDigits:digits,maximumFractionDigits:digits})
const display=(v:number,digits=3)=>vi(v,digits).replace('-','−')
const labels=['Nền','Tăng tốc','Phanh','Vào cua']
const pad=(n:number)=>String(n).padStart(2,'0')
const time=(t:number)=>pad(Math.floor(t/600))+':'+pad(Math.floor(t/10)%60)+','+t%10
const next=(page:Page)=>page.getByTestId('story-next').click()

async function openAt(page:Page,step:number){
  await page.goto('/#story')
  for(let i=0;i<step;i++)await next(page)
}

// Chuẩn hoá trục tung để kiểm tra từng điểm, độc lập với kích thước màn hình.
async function checkTrace(page:Page,first:number,last:number,axis=0){
  const graph=page.getByTestId('story-graph')
  await expect(graph).toHaveAttribute('data-start',String(first))
  await expect(graph).toHaveAttribute('data-last',String(last))
  const y=await page.getByTestId('story-trace').evaluate(el=>
    Array.from((el as SVGPolylineElement).points,p=>-p.y))
  const values=Array.from({length:last-first+1},(_,i)=>trip.signals[axis][trip.idx.indexOf(first+i)]!)
  expect(y).toHaveLength(values.length)
  const normalize=(a:number[])=>{
    const low=Math.min(...a),range=Math.max(...a)-low
    return a.map(v=>(v-low)/range)
  }
  const expected=normalize(values)
  const maxError=Math.max(...normalize(y).map((v,i)=>Math.abs(v-expected[i])))
  expect(maxError).toBeLessThan(0.0001)
}

async function checkDecision(page:Page,t:number,axis=0){
  const i=trip.idx.indexOf(t)
  expect(trip.pred.RF[i]).toBeGreaterThanOrEqual(0)
  await expect(page.getByTestId('story-clock')).toContainText(time(t))
  await expect(page.getByTestId('story-truth')).toContainText(labels[trip.label[i]])
  await expect(page.getByTestId('story-rf')).toContainText(labels[trip.pred.RF[i]])
  await checkTrace(page,t-19,t,axis)
}

async function verifyReplay(page:Page,t:number){
  await page.getByTestId('story-evidence').click()
  await expect(page).toHaveURL(/#replay$/)
  await expect(page.getByTestId('session')).toHaveValue(trip.session)
  await expect(page.getByLabel('Bộ nhận dạng',{exact:true})).toHaveValue('RF')
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(t))
  const i=trip.idx.indexOf(t)
  await expect(page.getByTestId('actual-now')).toHaveText(vi(trip.signals[0][i]!,4))
  await expect(page.getByTestId('label-now')).toHaveText(labels[trip.label[i]])
  await expect(page.getByTestId('pred-now')).toHaveText(labels[trip.pred.RF[i]])
  if(t===origin||t===target){
    const pair=page.getByTestId('pair-10')
    await expect(pair).toHaveAttribute('data-origin',String(origin))
    await expect(pair).toHaveAttribute('data-target',String(target))
    await expect(pair.getByTestId('future-now')).toHaveText(vi(predicted,4))
    await expect(pair.getByTestId('true-10')).toHaveText(t===origin?'Đang chờ':vi(observed,4))
    await expect(pair.getByTestId('err-10')).toHaveText(t===origin?'—':vi(error,4))
  }
  await page.getByTestId('resume-show').click()
  await expect(page).toHaveURL(/#story$/)
}

test('V2.4 · Đối chiếu bốn ví dụ, tua từng quyết định RF và phát lại từ đầu',async({page})=>{
  await openAt(page,4)
  await checkDecision(page,origin)
  const seek=page.getByTestId('story-seek')
  await expect(seek).toHaveAttribute('step','2')
  await expect(seek).toHaveAttribute('max',String(origin))
  await seek.press('ArrowLeft')
  await checkDecision(page,origin-2)
  await seek.press('End')
  await checkDecision(page,origin)
  await page.getByTestId('story-play').click()
  await expect(seek).not.toHaveValue(String(origin))
  await expect(seek).toHaveValue(String(origin),{timeout:20000})
  await checkDecision(page,origin)
  for(const [kind,tick] of [['accel',9391],['turn',6081],['miss',4473]] as const){
    await page.getByTestId('story-kind-'+kind).click()
    await checkDecision(page,tick,kind==='turn'?5:0)
  }
  await verifyReplay(page,4473)
  await checkDecision(page,4473)
})

test('V2.4 · Dự báo tại 2467, giấu 10 mẫu cuối và đối chiếu số đo tại 2477',async({page})=>{
  await openAt(page,5)
  for(const tick of [origin,target]){
    if(tick===target)await next(page)
    for(const replay of [false,true]){
      if(replay)await verifyReplay(page,tick)
      await expect(page.getByTestId('story-pred')).toContainText(display(predicted))
      await checkTrace(page,origin-49,tick)
      if(tick===origin){
        await expect(page.getByTestId('story-observed')).toHaveCount(0)
        await expect(page.getByTestId('story-error')).toHaveCount(0)
        await expect(page.locator('body')).not.toContainText(display(Math.abs(observed)))
        await expect(page.locator('body')).not.toContainText(display(error))
      }else{
        await expect(page.getByTestId('story-observed')).toContainText(display(observed))
        await expect(page.getByTestId('story-error')).toContainText(display(error))
      }
    }
  }
})

test('V2.4 · Tính lại RMSE 1 giây của sáu mô hình và hai mẫu số ET-hold',async({page})=>{
  await openAt(page,7)
  const rows=[...index.forecast,...gru.forecast].filter(r=>
    r.driver==='Mean'&&r.h===10&&r.scenario==='All'&&r.label===-2)
  const models=[...new Set(rows.map(r=>r.model))]
  const ranking=models.map(model=>{
    const group=rows.filter(r=>r.model===model)
    expect(group.map(r=>r.seed).sort((a,b)=>a-b)).toEqual(/^(GRU|LSTM)/.test(model)?[42,43,44]:[0])
    const score=group.reduce((sum,r)=>sum+r.rmse!,0)/group.length
    return {model,score}
  }).sort((a,b)=>a.score-b.score)
  expect(ranking).toHaveLength(6)
  expect([...new Set(rows.map(r=>r.n))]).toEqual([469780])
  const bars=page.locator('[data-testid^="story-rank-"]')
  await expect(bars).toHaveCount(ranking.length)
  for(const [i,row] of ranking.entries()){
    await expect(bars.nth(i)).toHaveAttribute('data-testid','story-rank-'+row.model)
    await expect(bars.nth(i)).toContainText(display(row.score,4))
  }
  await next(page)
  const matched=lab.events.filter(e=>e.matches['ET-hold']!==null).length
  const falseAlarms=lab.scores.filter(r=>r.model==='ET-hold'&&r.driver!=='All')
    .reduce((sum,r)=>sum+r.false_alarms,0)
  const totals=page.getByTestId('story-totals')
  expect([matched,lab.events.length,matched+falseAlarms]).toEqual([119,226,416])
  for(const denominator of [lab.events.length,matched+falseAlarms]){
    await expect(totals).toContainText(matched+' / '+denominator)
    await expect(totals).toContainText(vi(matched*100/denominator,1)+'%')
  }
})
