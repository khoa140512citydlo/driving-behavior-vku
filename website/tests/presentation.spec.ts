import {test,expect,type Page} from '@playwright/test'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {join} from 'node:path'
import type {Index} from '../src/data'
const dir=process.env.V22_EVIDENCE_DIR??'evidence/v22/app'
mkdirSync(dir,{recursive:true})
const base=process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'
const index:Index=JSON.parse(readFileSync('public/data/index.json','utf8'))
const session=index.examples.find(r=>r.kind==='brake')!.session
const faults:string[]=[]
test.beforeEach(async({page,context})=>{
  faults.length=0
  page.setDefaultTimeout(6000)
  page.on('pageerror',e=>faults.push(e.message))
  page.on('console',m=>{if(m.type()==='error')faults.push(m.text())})
  await context.route('**/*',route=>{
    if(new URL(route.request().url()).origin===base)return route.continue()
    faults.push(route.request().url());return route.abort()
  })
})
test.afterEach(()=>expect(faults).toEqual([]))
async function start(page:Page){
  await page.goto('/#overview')
  await page.getByTestId('present').click()
  await expect(page.locator('main')).toHaveAttribute('data-scene','0')
}
async function choose(page:Page,i:number){
  await page.getByTestId('duration').click()
  await page.getByTestId('plan-'+i).click()
}
async function shot(page:Page,name:string){
  await page.mouse.move(0,0)
  await page.evaluate(()=>document.fonts.ready)
  await page.waitForTimeout(120)
  await page.screenshot({path:join(dir,name+'.png'),fullPage:true})
}
test('Bốn lộ trình, phím tắt, rút ngắn giữa chừng và bỏ qua',async({page})=>{
  await start(page)
  const section=page.locator('main')
  for(const [i,path] of [[2,4,6],[1,2,3,4,6],[1,2,3,4,5,6],[1,2,3,4,5,6]].entries()){
    await choose(page,i)
    for(const n of path){
      await page.keyboard.press('ArrowRight')
      await expect(section).toHaveAttribute('data-scene',String(n))
      if(i===3&&[2,3,5].includes(n)){
        await expect(page.locator('.guide')).not.toContainText(/giảng viên|gợi ý nói|lời dẫn|máy chiếu|phản biện/i)
        await page.getByRole('button',{name:'Giải thích',exact:true}).click()
        await expect(page.getByRole('dialog')).toContainText('Phương pháp')
        await page.keyboard.press('ArrowLeft')
        await page.keyboard.press('Escape')
        await expect(section).toHaveAttribute('data-scene',String(n))
      }
    }
    await page.getByTestId('next').click()
    await page.getByTestId('present').click()
  }
  await page.getByTestId('scene-3').click()
  await choose(page,0)
  await expect(section).toHaveAttribute('data-scene','4')
  await page.getByRole('button',{name:'Đến kết luận'}).click()
  await expect(section).toHaveAttribute('data-scene','6')
  await page.keyboard.press('ArrowLeft')
  await expect(section).toHaveAttribute('data-scene','4')
})
test('Tra 40 thuật ngữ, giữ tiêu điểm, chỉ mở số đo đúng lúc, quay lại bằng chứng',async({page})=>{
  await start(page)
  await page.getByTestId('scene-1').click()
  await expect(page.locator('.g-read')).toContainText('-1,8710')
  await expect(page.locator('.guide')).not.toContainText('1,7758')
  const trigger=page.getByRole('button',{name:'Thuật ngữ'})
  await trigger.focus()
  await page.keyboard.press('Enter')
  const search=page.getByRole('searchbox')
  await expect(search).toBeFocused()
  await expect(page.locator('.lex-item:visible')).toHaveCount(40)
  await search.fill('bao nham')
  await page.keyboard.press('ArrowLeft')
  await page.locator('.lex-item:visible').filter({hasText:'Số lần báo nhầm'}).click()
  await expect(page.getByRole('dialog')).toContainText('Điểm dễ nhầm')
  await page.keyboard.press('Escape')
  await expect(trigger).toBeFocused()
  const term=page.getByRole('button',{name:'Mốc đích',exact:true})
  await term.click()
  await expect(page.getByRole('dialog')).not.toContainText('0,0951')
  await page.keyboard.press('Escape')
  await expect(term).toBeFocused()
  await page.getByTestId('reveal').click()
  await expect(page.getByTestId('show-clock')).toHaveText('04:07,7')
  await expect(page.locator('.g-read')).toContainText('1,7758')
  await page.reload()
  await expect(page.locator('.g-read')).toContainText('1,7758')
  await shot(page,'present-target')
  await page.getByTestId('evidence').click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick','2477')
  await expect(page.getByTestId('err-10')).toHaveText('1,7758')
  await page.getByRole('button',{name:'Về bài trình bày'}).click()
  await page.getByTestId('reveal').click()
  await expect(page.getByTestId('show-clock')).toHaveText('04:06,7')
  await expect(page.locator('body')).not.toContainText('1,7758')
})
test('Cảnh 2–5 · số liệu và điều hướng bằng chứng đúng mô hình, bộ lọc và mốc',async({page})=>{
  await start(page)
  const back=page.getByRole('button',{name:'Về bài trình bày'})
  const evidence=page.getByTestId('evidence')
  await page.getByTestId('scene-2').click()
  await expect(page.locator('.g-figure')).toContainText('0,6186')
  await page.getByRole('group',{name:'Cách tính RMSE'}).getByRole('button',{name:'Gộp mốc'}).click()
  await expect(page.locator('.g-figure')).toContainText('0,6841')
  await expect(page.locator('.g-read')).toContainText('AR')
  await evidence.click()
  await expect(page.getByTestId('rmse-leader')).toContainText('0,6841')
  await back.click()
  await expect(page.locator('.g-read')).toContainText('AR')
  await page.getByTestId('scene-3').click()
  for(const s of ['14,3%','54,3%'])await expect(page.locator('.g-figure')).toContainText(s)
  await page.getByRole('button',{name:'Phần giao'}).click()
  await expect(page.locator('.g-overlay')).toHaveText(['0,4 s','1,9 s'])
  await page.getByRole('button',{name:'Phần hợp'}).click()
  await expect(page.locator('.g-overlay')).toHaveText(['2,8 s','3,5 s'])
  await evidence.click()
  await expect(page.getByTestId('lab-timeline')).toHaveAttribute('data-event-start','1504')
  await back.click()
  await page.getByTestId('scene-4').click()
  for(const s of ['0,4270','0,3847','119 / 226','416','133,32'])await expect(page.locator('.g-body')).toContainText(s)
  await evidence.click()
  await expect(page.getByTestId('event-scope')).toContainText('119 / 416')
  await back.click()
  await page.getByTestId('scene-5').click()
  for(const s of ['89,10%','47,10%','1.627 / 3.454'])await expect(page.locator('.g-body')).toContainText(s)
  await evidence.click()
  await expect(page.getByTestId('coverage-2')).toContainText('47,1%')
  await back.click()
  await expect(page.locator('main')).toHaveAttribute('data-scene','5')
})
test('ET-hold không đổi ngầm qua chuyển trang và tải lại. Không hiện đáp án sớm khi thiếu đích',async({page})=>{
  await page.route('**/data/'+session+'.json',async route=>{
    const resp=await route.fetch()
    const d=await resp.json()
    d.signals[0][d.idx.indexOf(2477)]=null
    await route.fulfill({response:resp,json:d})
  })
  await start(page)
  await page.getByTestId('scene-1').click()
  await expect(page.locator('.g-read')).toContainText('-1,8710')
  await expect(page.locator('.g-read')).not.toContainText('Thiếu số đo')
  await page.getByTestId('reveal').click()
  await expect(page.locator('.g-read')).toContainText('Thiếu số đo')
  await page.getByTestId('reveal').click()
  await page.getByTestId('evidence').click()
  const clf=page.getByLabel('Bộ nhận dạng',{exact:true})
  await clf.selectOption('ET-hold')
  await page.getByTestId('nav-recognition').click()
  await expect(clf).toHaveValue('ET-hold')
  await page.reload()
  await expect(clf).toHaveValue('ET-hold')
  await page.getByTestId('nav-replay').click()
  await expect(clf).toHaveValue('ET-hold')
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick','2467')
})
test('Thiếu ví dụ ma trận hoặc bộ lọc không có sự kiện thì không mở nhầm bằng chứng',async({page})=>{
  // Drop only one link in the browser fixture. Leave the source and counts unchanged.
  await page.route('**/data/index.json',async route=>{
    const resp=await route.fetch()
    const d:Index=await resp.json()
    d.examples=d.examples.filter(e=>!(e.model==='RF'&&e.kind==='confusion'&&e.y===2&&e.pred===0))
    await route.fulfill({response:resp,json:d})
  })
  await page.goto('/#recognition')
  await page.getByLabel('Bộ nhận dạng',{exact:true}).selectOption('RF')
  const cell=page.locator('table.matrix tbody tr').nth(2).locator('button').nth(0)
  await expect(cell).toHaveText('1.383')
  await expect(cell).toBeDisabled()
  await expect(cell).toHaveAttribute('title','Chưa có ví dụ')
  await page.getByTestId('nav-lab').click()
  await page.getByTestId('lab-driver').selectOption('D3')
  await page.getByTestId('lab-model').selectOption('ET-hold')
  await page.getByLabel('Loại sự kiện',{exact:true}).selectOption('2')
  await page.getByLabel('Kết quả ghép',{exact:true}).selectOption('Bỏ sót')
  await expect(page.getByText('Không có sự kiện khớp bộ lọc này.')).toBeVisible()
  await expect(page.getByTestId('event-replay')).toHaveCount(0)
  await page.getByLabel('Kết quả ghép',{exact:true}).selectOption('Đã ghép')
  await expect(page.getByTestId('lab-event').locator('option')).toHaveCount(13)
  await expect(page.getByTestId('event-replay')).toBeEnabled()
})

test('Giữ đúng chuyến khi trả lời chậm, liên kết lỗi và tệp bổ sung sai',async({page})=>{
  const slow=index.sessions[1],fast=index.sessions[2]
  await page.route('**/data/'+slow.session+'.json',async route=>{
    await new Promise(r=>setTimeout(r,400));await route.continue()
  })
  await page.goto('/#explore')
  const select=page.getByTestId('session')
  await select.selectOption(slow.session)
  await select.selectOption(fast.session)
  await page.waitForTimeout(610)
  await expect(select).toHaveValue(fast.session)
  await expect(page.locator('main canvas').first()).toBeVisible()
  await page.reload()
  await expect(select).toHaveValue(fast.session)
  await page.goto('/#overview')
  const detail=page.locator('.screen-overview details').filter({hasText:'phiên bị loại'})
  await detail.locator('summary').click()
  await expect(detail).toContainText('68 phiên')
  await page.goto('/#missing')
  await expect(page.locator('.dev-note[role=status]')).toContainText('Không mở được')
  await page.route('**/data/v22.json',r=>r.fulfill({json:{version:'2.2',base_run:'unknown'}}))
  await page.goto('/?invalid#lab')
  await expect(page.getByTestId('open-lab')).toHaveCount(0)
  await expect(page.getByTestId('open-replay')).toBeVisible()
  await expect(page.getByRole('status').first()).toContainText('Bảy trang')
})

test('Trình chiếu bảy kích thước · chữ, tiêu điểm, nút, tương phản và bố cục',async({page})=>{
 await start(page)
 await choose(page,2)
 const audit:any[]=[]
 for(const [w,h] of [[1366,768],[1024,768],[1440,900],[820,1180],[768,1024],[390,844],[320,740]]){
  await page.setViewportSize({width:w,height:h})
  for(let j=1;j<=5;j++){
    await page.getByTestId('scene-'+j).click()
    if(j===1)await expect(page.getByTestId('reveal')).toBeVisible()
    if(j===3)await page.getByRole('button',{name:'Phần giao'}).click()
    await page.evaluate(()=>document.fonts.ready)
    const auditRow=await page.evaluate(()=>{
     const box=document.documentElement
     const visible=Array.from(document.querySelectorAll<HTMLElement>('button')).filter(b=>b.offsetHeight>0)
     const ratio=(a:string,b:string)=>{
       const bright=(v:string)=>(v.match(/\d+/g)??[]).slice(0,3).reduce((n,c,i)=>{
         const f=Number(c)/255
         return n+[.2126,.7152,.0722][i]*(f<=.04045?f/12.92:((f+.055)/1.055)**2.4)
       },.05)
       return Math.max(bright(a),bright(b))/Math.min(bright(a),bright(b))
     }
     const colors=Array.from(document.querySelectorAll<HTMLElement>('.g-read strong,.g-read p,.g-body aside>p,.g-figure p,.g-topic,h1,.primary,.g-terms button,.g-steps button,.g-source,.g-line b,.g-opening b'))
     const contrast=colors.map(el=>{
       let parent:HTMLElement|null=el
       while(parent&&getComputedStyle(parent).backgroundColor==='rgba(0, 0, 0, 0)')parent=parent.parentElement
       return ratio(getComputedStyle(el).color,parent?getComputedStyle(parent).backgroundColor:'rgb(255,255,255)')
     })
     return {w:innerWidth,width:box.scrollWidth,h:box.scrollHeight,controls:document.querySelector('.g-control')!.getBoundingClientRect().bottom,
       small:visible.filter(b=>b.offsetHeight<44||b.offsetWidth<44).map(b=>b.textContent),ratio:Math.min(...contrast),motion:matchMedia('(prefers-reduced-motion:reduce)').matches}
    })
    audit.push({scene:j,...auditRow})
    expect.soft(auditRow.width).toBeLessThanOrEqual(w+1)
    expect.soft(auditRow.ratio).toBeGreaterThanOrEqual(4.5)
    expect.soft(auditRow.small).toEqual([])
    expect.soft(auditRow.motion).toBe(true)
    if(w>=1024)expect.soft(auditRow.controls,w+' scene '+j).toBeLessThanOrEqual(h)
    if(w===1366||w===1024||w===390||w===320||j===1)await shot(page,'scene-'+j+'-'+w)
  }
 }
 writeFileSync(join(dir,'layout.json'),JSON.stringify(audit,null,2))
 // CSS zoom exercises enlarged controls in addition to the 320px reflow test.
 await page.setViewportSize({width:1440,height:900})
 await page.evaluate(()=>{document.documentElement.style.zoom='200%'})
 for(const j of [1,3,4]){
   await page.getByTestId('scene-'+j).click()
   await expect(page.getByTestId('next')).toBeVisible()
   await expect(page.getByTestId('evidence')).toBeEnabled()
 }
 await shot(page,'zoom-200')
})
