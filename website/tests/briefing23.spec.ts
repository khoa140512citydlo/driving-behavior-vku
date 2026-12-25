import {test, expect, type Page} from '@playwright/test'
import {mkdirSync, writeFileSync} from 'node:fs'
import {join} from 'node:path'

const dir=process.env.V22_EVIDENCE_DIR??'evidence/v23/app'
const base=new URL(process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772').origin
const d1='20240730_Aggressive_ami_db_2_46680'
const d3='20240730_Aggressive_ami_db_6_46687'
const faults:string[]=[]
mkdirSync(dir,{recursive:true})
test.beforeEach(async({page,context})=>{
  faults.length=0
  page.on('pageerror',e=>faults.push(e.message))
  page.on('console',e=>{if(e.type()==='error')faults.push(e.text())})
  await context.route('**/*',route=>{
    const url=route.request().url()
    if(new URL(url).origin===base)return route.continue()
    faults.push('Truy cập ngoài '+url)
    return route.abort()
  })
})
test.afterEach(()=>expect(faults).toEqual([]))

const brief=(page:Page)=>page.getByTestId('brief')
async function step(page:Page,pos:number,scene:number){
  await expect(brief(page)).toHaveAttribute('data-step',String(pos))
  await expect(brief(page)).toHaveAttribute('data-scene',String(scene))
}
async function start(page:Page){
  await page.goto('/#overview')
  await page.getByTestId('start-brief').click()
  await expect(page).toHaveURL(/#brief$/)
  await step(page,0,0)
  await expect(brief(page)).toHaveAttribute('data-short','false')
  await expect(page.getByTestId('brief-trace')).toHaveCount(1)
}
async function shot(page:Page,name:string){
  await page.mouse.move(0,0)
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:join(dir,'v23-'+name+'.png'),animations:'disabled',fullPage:true})
}
async function pointCount(page:Page,n:number){
  await expect.poll(()=>page.getByTestId('brief-trace').evaluate(p=>(p as SVGPolylineElement).points.length)).toBe(n)
}
async function hiddenTarget(page:Page){
  const forbidden=/0,095|1,7758|1,776|0\.0951|1\.7758/
  await pointCount(page,50)
  await expect(page.getByTestId('brief-answer')).toContainText('−1,871')
  await expect(brief(page)).not.toContainText(forbidden)
  await expect(brief(page).getByRole('img')).not.toHaveAttribute('aria-label',forbidden)
  await expect(brief(page)).not.toContainText(/giảng viên|gợi ý nói|lời dẫn|máy chiếu|phản biện/i)
  await expect(page.getByTestId('brief-notes')).toHaveCount(0)
  for(const id of ['brief-agenda','brief-details']){
    await page.getByTestId(id).click()
    const modal=page.getByRole('dialog')
    await expect(modal).toBeVisible()
    await expect(modal).not.toContainText(forbidden)
    await page.keyboard.press('ArrowRight')
    await step(page,1,1)
    await page.keyboard.press('Escape')
    await expect(modal).not.toBeVisible()
    await expect(page.getByTestId(id)).toBeFocused()
  }
}

test('V2.3 · Ẩn số đo tương lai cả trong phần giải thích, hiện đúng lúc và che lại khi lùi',async({page})=>{
  await start(page)
  await expect(brief(page)).toContainText('80 chuyến')
  await expect(brief(page)).toContainText('12 chuyến có nhãn')
  await page.keyboard.press('ArrowRight')
  await hiddenTarget(page)
  await page.getByTestId('brief-next').click()
  await step(page,2,1)
  await pointCount(page,60)
  await expect(brief(page)).toContainText('−0,095')
  await expect(page.getByTestId('brief-answer')).toContainText('1,776')
  await page.getByTestId('brief-details').click()
  await expect(page.getByRole('dialog')).toContainText('1,7758')
  await page.getByTestId('brief-dismiss').click()
  await page.reload()
  await step(page,2,1)
  await pointCount(page,60)
  await page.keyboard.press('ArrowLeft')
  await hiddenTarget(page)
})

test('V2.3 · Đổi lộ trình khi đang nói và giữ cách tính, mở màn chi tiết',async({page})=>{
  await start(page)
  if(await page.evaluate(()=>document.fullscreenEnabled)){
    const full=page.getByTestId('brief-full')
    await full.click()
    await expect(full).toHaveAttribute('aria-label','Thoát toàn màn hình')
    await full.click()
    await expect(full).toHaveAttribute('aria-label','Toàn màn hình')
    await step(page,0,0)
  }
  const choice=async (seconds:90|180)=>{
    await page.getByTestId('brief-agenda').click()
    await page.getByTestId('brief-'+seconds).click()
    await expect(brief(page)).toHaveAttribute('data-short',String(seconds===90))
  }
  const dismiss=()=>page.getByTestId('brief-dismiss').click()
  await page.getByTestId('brief-next').click()
  await choice(90)
  await expect(page.getByTestId('brief-jump-1')).toHaveCount(0)
  await dismiss()
  await step(page,1,2)
  await expect(brief(page)).toContainText('0,6186')
  await page.getByTestId('brief-next').click()
  await step(page,2,2)
  await expect(brief(page)).toContainText('0,6841')
  await choice(180)
  await dismiss()
  await step(page,4,2)
  await expect(page.getByTestId('brief-answer')).toContainText('AR')
  await choice(90)
  await page.getByTestId('brief-jump-0').click()
  for(const [pos,chapter] of [0,2,2,3,4].entries()){
    await step(page,pos,chapter)
    await page.getByTestId('brief-next').click()
  }
  await step(page,0,0)
  await choice(180)
  await page.getByTestId('brief-jump-4').click()
  await step(page,6,4)
  await page.getByTestId('brief-back').click()
  await step(page,5,3)
  await page.getByTestId('brief-close').click()
  await expect(page.getByTestId('start-brief')).toBeVisible()
  await page.getByTestId('start-brief').click()
  await step(page,0,0)
  await page.getByTestId('brief-agenda').click()
  await page.getByTestId('brief-advanced').click()
  await expect(page).toHaveURL(/#present$/)
  await expect(page.getByTestId('duration')).toBeVisible()
})

test('V2.3 · Bảy lần đối chiếu độc lập rồi về đúng trạng thái trong bài nói',async({page})=>{
  await start(page)
  const targets=['replay','replay','replay','compare','compare','recognition','lab']
  for(const [pos,chapter] of [0,1,1,2,2,3,4].entries()){
    if(pos)await page.getByTestId('brief-next').click()
    await step(page,pos,chapter)
    await page.getByTestId('brief-evidence').click()
    await expect(page).toHaveURL(new RegExp('#'+targets[pos]+'$'))
    if(chapter<=1){
      await expect(page.getByTestId('session')).toHaveValue(d1)
      await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',pos===2?'2477':'2467')
      await expect(page.getByLabel('Bộ nhận dạng',{exact:true})).toHaveValue('RF')
      await expect(page.getByTestId('model')).toHaveValue('LSTM-6')
      await expect(page.getByTestId('seed')).toHaveValue('42')
      await expect(page.getByTestId('pair-10')).toHaveAttribute('data-origin','2467')
      await expect(page.getByTestId('true-10')).toHaveText(pos===2?'-0,0951':'Đang chờ')
      await expect(page.getByTestId('err-10')).toHaveText(pos===2?'1,7758':'—')
    }else if(chapter===2){
      await expect(page.getByTestId('rmse-leader')).toContainText(pos===3?'0,6186':'0,6841')
    }else if(chapter===3){
      await expect(page.getByLabel('Bộ nhận dạng',{exact:true})).toHaveValue('ET-hold')
      await expect(page.getByTestId('event-scope')).toContainText('119 / 416')
    }else{
      await expect(page.getByTestId('coverage-summary')).toContainText('1.627 / 3.454')
    }
    await page.getByTestId('resume-show').click()
    await expect(page).toHaveURL(/#brief$/)
    await step(page,pos,chapter)
  }
})

test('V2.3 · Năm màn trình chiếu ở máy chiếu, laptop và màn hẹp',async({page})=>{
  await start(page)
  const audit=[]
  const anchors=['80 chuyến','−1,871','1,776','0,6186','0,6841','119 / 416','47,1%']
  for(const [width,height] of [[1366,768],[1024,768],[1440,900],[1280,650],[820,1180],[768,1024],[390,844],[320,740]]){
    await page.setViewportSize({width,height})
    for(const [pos,chapter] of [0,1,1,2,2,3,4].entries()){
      await step(page,pos,chapter)
      await expect(brief(page)).toContainText(anchors[pos])
      if(chapter<=1)await pointCount(page,pos===2?60:50)
      if(chapter===3){
        for(const value of ['119 / 226','107','297','52,7%','28,6%'])await expect(brief(page)).toContainText(value)
      }
      if(chapter===4)await expect(brief(page)).toContainText('418.594 / 469.780')
      await page.evaluate(()=>document.fonts.ready)
      const stats=await brief(page).evaluate(async el=>{
        await new Promise<void>(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))
        const visible=[...el.querySelectorAll('button')].filter(b=>b.offsetHeight>0)
        return {w:document.documentElement.scrollWidth,h:document.documentElement.scrollHeight,
          small:visible.filter(b=>b.offsetHeight<44||b.offsetWidth<44).map(b=>b.dataset.testid),
          clipped:visible.filter(b=>b.scrollWidth>b.clientWidth+1).map(b=>b.dataset.testid)}
      })
      audit.push({width,height,pos,chapter,...stats})
      const name=width+'-m'+chapter+'-b'+pos
      expect.soft(stats.w,name).toBeLessThanOrEqual(width+1)
      if(width>=1024)expect.soft(stats.h,name).toBeLessThanOrEqual(height+1)
      expect.soft(stats.clipped,name).toEqual([])
      expect.soft(stats.small,name).toEqual([])
      if([1366,1024,390,320].includes(width))await shot(page,'brief-'+name)
      await page.keyboard.press('ArrowRight')
    }
  }
  writeFileSync(join(dir,'v23-layout.json'),JSON.stringify(audit,null,2))
})

async function errors(page:Page){
  await page.goto('/#recognition')
  await page.getByLabel('Bộ nhận dạng',{exact:true}).selectOption('ET-hold')
  await page.getByRole('button',{name:'Sự kiện',exact:true}).click()
  const toggle=page.getByTestId('error-cases-toggle')
  await expect(toggle).toHaveAttribute('aria-expanded','false')
  await toggle.click()
}
test('V2.3 · Đối chiếu 158 đoạn báo tăng tốc, đổi người và mở đúng quyết định ET-hold',async({page})=>{
  await errors(page)
  const choose=page.getByTestId('error-example')
  const replay=page.getByTestId('error-replay')
  await expect(page.getByTestId('error-cases-toggle')).toContainText('158')
  for(const [kind,n,tick] of [['none',115,1961],['other',31,1207],['same',12,2223]] as const){
    await page.getByTestId('error-type-'+kind).click()
    await expect(choose.locator('option')).toHaveCount(n)
    await expect(replay).toHaveAttribute('data-tick',String(tick))
    await expect(replay).toHaveAttribute('data-session',d1)
  }
  // [2223, 2261) and [2252, 2312) intersect for 9 ticks. Their union spans 89 ticks.
  const iou=((2261-2252)/(2312-2223)).toLocaleString('vi-VN',{style:'percent',maximumFractionDigits:1})
  await expect(page.getByTestId('error-detail')).toContainText(iou)
  await shot(page,'errors-example')
  await choose.selectOption({index:11})
  await expect(replay).toHaveAttribute('data-session',d3)
  await expect(replay).toHaveAttribute('data-tick','937')
  await replay.click()
  await expect(page.getByTestId('session')).toHaveValue(d3)
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick','937')
  await expect(page.getByLabel('Bộ nhận dạng',{exact:true})).toHaveValue('ET-hold')
  await expect(page.getByTestId('pred-now')).toHaveText('Tăng tốc')
  await page.getByTestId('nav-recognition').click()
  await expect(choose).toHaveValue('11')
  const driver=page.getByRole('combobox',{name:'Tài xế',exact:true})
  await driver.selectOption('D4')
  await expect(page.getByText(/D4 không có lần báo tăng tốc nào/)).toBeVisible()
  await expect(replay).toHaveCount(0)
  await driver.selectOption('D2')
  await expect(page.getByTestId('error-cases-toggle')).toContainText('104')
  await expect(choose.locator('option')).toHaveCount(76)
  await page.getByTestId('nav-lab').click()
  await page.getByTestId('lab-model').selectOption('ET-hold')
  await page.getByTestId('lab-driver').selectOption('D5')
  await expect(page.getByTestId('error-type-other')).toBeDisabled()
  await expect(choose.locator('option')).toHaveCount(8)
  await page.setViewportSize({width:320,height:740})
  await expect.poll(()=>page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(321)
  await page.getByTestId('error-cases-toggle').click()
  await expect(choose).toBeHidden()
})

test('V2.3 · Không trộn dữ liệu lỗi từ lần chạy khác hoặc dữ liệu thiếu',async({page})=>{
  const path='**/data/v23/error_cases23.json'
  await page.route(path,async route=>{
    const response=await route.fetch()
    await route.fulfill({response,json:{...await response.json(),run_id:'incompatible'}})
  })
  await errors(page)
  const message=page.getByText(/Thiếu dữ liệu phân tích lỗi/)
  await expect(message).toBeVisible()
  await expect(page.getByTestId('error-replay')).toHaveCount(0)
  await page.getByTestId('error-cases-toggle').click()
  await page.route(path,r=>r.fulfill({contentType:'application/json',body:'null'}))
  await page.getByTestId('error-cases-toggle').click()
  await expect(message).toBeVisible()
  await expect(page.getByTestId('event-scope')).toContainText('119 / 226')
})
