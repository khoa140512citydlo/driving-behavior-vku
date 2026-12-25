import {test,expect,type Page} from '@playwright/test'
import {mkdirSync,writeFileSync} from 'node:fs'
import {join,resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

const shots=process.env.V22_EVIDENCE_DIR??'evidence/v24/app'
const file=pathToFileURL(process.env.V24_STANDALONE??resolve('../TRINH_BAY_V24.html')).href
const faults:string[]=[]
const presenterText=/giảng viên|gợi ý nói|lời dẫn|máy chiếu|phản biện/i
const chapters=[0,1,1,2,3,4,4,5,5,6]
const sizes=[[1366,768],[1280,650],[1440,900],[1024,768],[820,1180],[768,1024],[390,844],[320,740]]
mkdirSync(shots,{recursive:true})
const part=(page:Page,name:string)=>page.getByTestId('story-'+name)
async function at(page:Page,n:number){
  await expect(page.getByTestId('story')).toHaveAttribute('data-step',String(n))
  await expect(page.getByTestId('story')).toHaveAttribute('data-chapter',String(chapters[n]))
  await expect(page.locator('h1')).toBeVisible()
}
test.beforeEach(async({page,context,baseURL})=>{
  faults.length=0
  page.on('pageerror',e=>faults.push(e.message))
  page.on('console',msg=>{if(msg.type()==='error')faults.push(msg.text())})
  await context.route('**/*',r=>{
    const url=new URL(r.request().url())
    if(url.protocol==='file:'||url.origin===new URL(baseURL!).origin)return r.continue()
    faults.push(url.href)
    return r.abort()
  })
})
test.afterEach(()=>expect(faults).toEqual([]))

test('V2.4 · Mục lục, toàn màn hình và hai chế độ không kèm lời dẫn',async({page})=>{
  await page.goto('/')
  await at(page,0)
  await part(page,'about').click()
  await expect(page.locator('dialog')).toContainText('Google Pixel 6')
  await page.keyboard.press('Escape')
  if(await page.evaluate(()=>document.fullscreenEnabled)){
    await part(page,'full').click()
    await expect.poll(()=>page.evaluate(()=>!!document.fullscreenElement)).toBe(true)
    await part(page,'full').click()
    await expect.poll(()=>page.evaluate(()=>!!document.fullscreenElement)).toBe(false)
  }
  await page.keyboard.press('ArrowRight')
  await at(page,1)
  await expect(page.locator('.t24-sample')).toContainText('−2,289')
  await page.getByRole('button',{name:'Con quay hồi chuyển',exact:true}).click()
  await at(page,2)
  await expect(page.locator('.t24-sample')).toContainText('0,1841')
  await part(page,'research').click()
  await expect(page).toHaveURL(/#overview$/)
  await page.getByTestId('resume-show').click()
  await at(page,2)
  for(const n of [0,1,3,4,5,7,9]){
    await part(page,'menu').click()
    await part(page,'jump-'+chapters[n]).click()
    await at(page,n)
    await expect(page.getByTestId('story')).not.toContainText(presenterText)
    await expect(part(page,'notes')).toHaveCount(0)
    await expect(part(page,'qa')).toHaveCount(0)
    await expect(part(page,'evidence')).toHaveCount(n===0?0:1)
    for(const control of ['menu','about']){
      await part(page,control).click()
      await expect(page.getByRole('dialog')).toBeVisible()
      await expect(page.getByRole('dialog')).not.toContainText(presenterText)
      await page.keyboard.press('ArrowRight')
      await at(page,n)
      await page.keyboard.press('Escape')
      await expect(page.locator('dialog[open]')).toHaveCount(0)
    }
  }
  await page.reload()
  await at(page,9)
  await part(page,'next').click()
  await at(page,0)
  await part(page,'menu').click()
  await page.getByRole('button',{name:/Bản 3 phút/}).click()
  await expect(page).toHaveURL(/#brief$/)
  await page.getByTestId('brief-close').click()
  await page.getByTestId('start-story').click()
  await at(page,0)
})

test('V2.4 · Từ biểu đồ đến chứng cứ và trở về đúng bước',async({page})=>{
  await page.goto('/#story')
  await at(page,0)
  for(let n=1;n<=9;n++){
    await part(page,'next').click()
    await at(page,n)
    if(n===3)await part(page,'kind-turn').click()
    if(n>=4&&n<=6)continue
    await part(page,'evidence').click()
    if(n<=3){
      await expect(page.getByTestId('session')).toHaveValue('20240730_Aggressive_ami_db_2_46680')
      await expect(page.getByLabel('Kênh cảm biến')).toHaveValue(n===1?'0':'5')
      await expect(page.getByLabel('Từ giây')).toHaveValue(n===3?'603.5':'244.7')
    }else if(n===7)await expect(page.getByTestId('rmse-leader')).toContainText('0,6122')
    else if(n===8)await expect(page.getByTestId('event-scope')).toContainText('119 / 416')
    else await expect(page.getByTestId('coverage-summary')).toContainText('1.627 / 3.454')
    await page.getByTestId('resume-show').click()
    await at(page,n)
    if(n===3)await expect(part(page,'kind-turn')).toHaveAttribute('aria-pressed','true')
  }
})

for(const standalone of [false,true]){
  test('V2.4 · Bảy màn và 8 cỡ hiển thị · '+(standalone?'HTML độc lập':'website'),async({page,context})=>{
    if(standalone)await context.setOffline(true)
    const prefix=standalone?'html':'site'
    await page.goto(standalone?file:'/')
    await at(page,0)
    await page.evaluate(()=>document.fonts.ready)
    await expect(part(page,'research')).toHaveCount(standalone?0:1)
    await expect(page.getByTestId('story')).not.toContainText(presenterText)
    const errors:string[]=[],audit=[]
    for(const [width,height] of sizes){
      await page.setViewportSize({width,height})
      for(const [n] of chapters.entries()){
        await at(page,n)
        await page.mouse.move(0,0)
        await page.evaluate(()=>new Promise<void>(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        const result=await page.evaluate(()=>{
          const rect=(s:string)=>document.querySelector(s)!.getBoundingClientRect()
          const controls=document.querySelectorAll('.t24-bottom button').length
          const boxes=Array.from(document.querySelectorAll<HTMLElement>('.t24-wrap button,.t24-wrap input')).filter(b=>b.offsetWidth)
          const collisions=boxes.filter((b,i)=>{
            const r=b.getBoundingClientRect()
            return boxes.slice(i+1).some(a=>{const q=a.getBoundingClientRect()
              return Math.min(r.right,q.right)>Math.max(r.left,q.left)+1&&Math.min(r.bottom,q.bottom)>Math.max(r.top,q.top)+1})
          }).map(b=>b.textContent)
          const clipped=boxes.filter(b=>b.scrollWidth>b.clientWidth+2||b.scrollHeight>b.clientHeight+2||
            b.getBoundingClientRect().right>innerWidth+1||b.getBoundingClientRect().left<0||b.offsetHeight<43).map(b=>b.textContent)
          const r=rect('.t24-media')
          return {controls,vw:innerWidth,grid:document.documentElement.scrollWidth,ht:document.documentElement.scrollHeight,
            illustration:r.width>200&&r.height>120,logo:!!document.querySelector<HTMLImageElement>('.t24-identity img')?.naturalWidth,
            end:rect('.t24-next').bottom,clipped,collisions}
        })
        audit.push({width,height,n,...result})
        if(result.controls!==(standalone||n===0?2:3)||result.grid>width+1||!result.illustration||!result.logo||result.clipped.length||result.collisions.length||
          (width>=901&&result.ht>height+2))errors.push(width+' step '+n+' '+JSON.stringify(result))
        if(width===1366||width===390||([320,1024,1280,768,1440,820].includes(width)&&[0,3,4].includes(n)))
          await page.screenshot({path:join(shots,prefix+'-'+width+'-'+n+'.png'),fullPage:true})
        await part(page,'next').click()
      }
      await at(page,0)
    }
    writeFileSync(join(shots,prefix+'-layout.json'),JSON.stringify(audit,null,2))
    expect(errors).toEqual([])
  })
}
