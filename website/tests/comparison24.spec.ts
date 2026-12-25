import {expect, test, type Locator} from '@playwright/test'
import {readFileSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import type {Index} from '../src/data'
import type {Lab, Score} from '../src/experiment'

const read = <T,>(name:string):T => JSON.parse(readFileSync('public/data/'+name+'.json','utf8'))
const file = pathToFileURL(process.env.V24_STANDALONE ?? resolve('../TRINH_BAY_V24.html')).href
const mean = (values:number[]) => values.reduce((a,b)=>a+b,0)/values.length
const vi = (n:number,digits=4) => n.toLocaleString('vi-VN',{minimumFractionDigits:digits,maximumFractionDigits:digits})

// Số lần lấy từ hàng gộp, Macro-F1 của bốn mô hình gốc phải tính riêng từng người.
type Events = Pick<Score,'detected'|'missed'|'false_alarms'> & {macro_f1:number}
type Study = {rows:{driver:string; tuned:Events; xgb:Events}[]}
const scores = read<Lab>('lab').scores
const study = read<Study>('v23/study').rows.find(r=>r.driver==='All')!
const events:Record<string,Events> = {tuned:study.tuned, 'XGB-hold':study.xgb}
for(const row of scores.filter(s=>s.driver==='All')){
  const drivers = scores.filter(s=>s.model===row.model && s.driver!=='All')
  events[row.model] = {...row, macro_f1:mean(drivers.map(s=>s.f1))}
}

// Đối chiếu trực tiếp từ D1–D5, không dùng hàng Mean hoặc dữ liệu đã nhúng vào trang.
const source = ['index','v23/gru/index'].flatMap(name=>read<Index>(name).forecast)
  .filter(r=>r.scenario==='All' && r.label===-2 && /^D[1-5]$/.test(r.driver))
const models = [...new Set(source.map(r=>r.model))]
function rmse(model:string,seconds:number){
  const rows = source.filter(r=>r.model===model && r.h===10*seconds)
  return mean([1,2,3,4,5].map(d=>mean(rows.filter(r=>r.driver==='D'+d).map(r=>r.rmse!))))
}

async function ranking(root:Locator,rows:{model:string; value:number}[],direction:1|-1){
  const bars = root.getByTestId(new RegExp('^rank-('+rows.map(r=>r.model).join('|')+')$'))
  await expect(bars).toHaveCount(6)
  for(const [i,row] of rows.sort((a,b)=>direction*(a.value-b.value)).entries()){
    await expect(bars.nth(i)).toHaveAttribute('data-testid','rank-'+row.model)
    await expect(bars.nth(i)).toContainText(vi(row.value))
  }
}

for(const offline of [false,true]){
  test('V2.4 · Trang so sánh và đường về đúng bước · '+(offline?'HTML ngoại tuyến':'website'), async({page,context})=>{
    if(offline) await context.setOffline(true)
    await page.goto(offline?file:'/#story')
    const byId=(name:string)=>page.getByTestId(name)
    const errors:string[]=[]
    page.on('pageerror',err=>errors.push(err.message))
    await byId('story-menu').click()
    await byId('story-jump-5').click()
    await byId('story-models').click()
    await expect(byId('model-comparison')).toBeVisible()
    await page.keyboard.press('ArrowRight')
    await expect(byId('horizon-2')).toHaveAttribute('aria-pressed','true')
    await page.keyboard.press('ArrowLeft')
    await expect(byId('horizon-1')).toHaveAttribute('aria-pressed','true')
    await page.evaluate(()=>document.fonts.ready)
    const output=process.env.V22_EVIDENCE_DIR
    for(const [width,height] of [[1366,768],[1280,650],[1440,900],[1024,768],[820,1180],[768,1024],[390,844],[320,740]]){
      await page.setViewportSize({width,height})
      for(const view of ['chart','table','guide']){
        await byId('view-'+view).click()
        await page.mouse.move(0,0)
        await expect(byId('model-comparison')).toHaveAttribute('data-mode',view)
        const problems=await page.evaluate(()=>{
          const root=document.documentElement
          const clipped=Array.from(document.querySelectorAll<HTMLElement>('.mc button,.mc th,.mc td,.mc li,.mc h2')).filter(
            node=>node.scrollWidth>node.clientWidth+1||node.getBoundingClientRect().right>innerWidth+1||
              (node.tagName==='BUTTON'&&node.offsetHeight<44))
          const overflow=innerWidth>=1024&&root.scrollHeight>innerHeight+2
          return {clipped:clipped.map(x=>x.textContent),x:root.scrollWidth-innerWidth,y:overflow?root.scrollHeight-innerHeight:0}
        })
        if(problems.clipped.length||problems.x>1||problems.y)errors.push(width+' '+view+' '+JSON.stringify(problems))
        if(output)await page.screenshot({path:join(output,(offline?'html':'site')+'-models-'+width+'-'+view+'.png'),fullPage:true})
      }
    }
    await page.keyboard.press('Escape')
    await expect(byId('story')).toHaveAttribute('data-step','7')
    await byId('story-models').click()
    await byId('models-back').click()
    await expect(byId('story')).toHaveAttribute('data-step','7')
    if(!offline){
      await byId('story-research').click()
      await page.getByRole('button',{name:'Mở điều hướng'}).click()
      await byId('nav-models').filter({visible:true}).click()
      await byId('models-back').click()
      await expect(page).toHaveURL(/#overview$/)
      await page.setViewportSize({width:1366,height:768})
      await byId('resume-show').click()
      await expect(byId('story')).toHaveAttribute('data-step','7')
    }
    expect(errors).toEqual([])
  })

  test('V2.4 · Xếp hạng và bảng số liệu 12 cấu hình · '+(offline?'HTML ngoại tuyến':'website'), async({page,context})=>{
    if(offline) await context.setOffline(true)
    await page.goto((offline?file:'/')+'#models')
    const root = page.getByTestId('model-comparison')
    await expect(root).toBeVisible()
    await ranking(root,Object.entries(events).map(([model,r])=>({model,value:r.macro_f1})),-1)
    const forecast = (h:number)=>ranking(root,models.map(model=>({model,value:rmse(model,h)})),1)
    await forecast(1)
    for(const h of [0.5,2,1]){
      await root.getByTestId('horizon-'+h).click()
      await forecast(h)
    }

    await root.getByTestId('view-table').click()
    const numbers = (model:string)=>root.getByTestId('row-'+model).locator(':scope > :is(th,td):not(:first-child)')
    for(const [model,r] of Object.entries(events)){
      await expect(numbers(model)).toHaveText([vi(r.detected,0),vi(r.missed,0),vi(r.false_alarms,0),vi(r.macro_f1)])
    }
    for(const model of models){
      await expect(numbers(model)).toHaveText([0.5,1,2].map(h=>vi(rmse(model,h))))
    }
  })
}
