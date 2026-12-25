import {test,expect} from '@playwright/test'
import {readFileSync,mkdirSync} from 'node:fs'
import {join} from 'node:path'

const evidence=process.env.V22_EVIDENCE_DIR??'evidence/v23/app'
mkdirSync(evidence,{recursive:true})
const origin=process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'
const read=(name:string)=>JSON.parse(readFileSync('public/data/v23/'+name+'.json','utf8'))
const {rows}=read('study')
const faults:string[]=[]
test.beforeEach(async({page,context})=>{
  faults.length=0
  page.on('pageerror',error=>faults.push(error.message))
  page.on('console',msg=>{if(msg.type()==='error')faults.push(msg.text())})
  await context.route('**/*',r=>{
    if(new URL(r.request().url()).origin===origin)return r.continue()
    faults.push(r.request().url())
    return r.abort()
  })
})
test.afterEach(()=>expect(faults).toEqual([]))
test('V2.3 · đổi cách tính, chọn tài xế và đi đến báo nhầm',async({page})=>{
  await page.setViewportSize({width:1366,height:768})
  await page.goto('/#overview')
  await expect(page.locator('main canvas').first()).toBeVisible()
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:join(evidence,'home23.png')})
  await page.getByTestId('open-study23').click()
  const table=page.getByRole('table',{name:'Nhận dạng V2.3'})
  await expect(table).toBeVisible()
  await expect(page.getByTestId('gru-delta')).toContainText('1,03%')
  await expect(page.getByTestId('score-GRU-6')).toContainText('0,6122')
  await expect(page.getByTestId('study-delta')).toContainText('264')
  await page.screenshot({path:join(evidence,'study23.png'),fullPage:true})
  await page.getByRole('button',{name:'Gộp mốc',exact:true}).click()
  await page.getByRole('button',{name:'0,5 s',exact:true}).click()
  await expect(page.locator('.study-best')).toContainText('0,5215')
  await expect(page.getByTestId('score-GRU-6')).toContainText('0,5429')
  for(const row of rows){
    await page.getByTestId('study-driver').selectOption(row.driver)
    for(const [i,key] of ['baseline','tuned','xgb'].entries()){
      const cells=table.getByRole('row').nth(i+1).getByRole('cell')
      const score=row[key]
      await expect(cells.nth(1)).toHaveText(String(score.detected))
      await expect(cells.nth(2)).toHaveText(String(score.missed))
      await expect(cells.nth(3)).toHaveText(String(score.false_alarms))
      await expect(cells.nth(4)).toHaveText(score.macro_f1.toFixed(4).replace('.',','))
    }
  }
  await page.reload()
  await expect(page.getByTestId('study-driver')).toHaveValue('D5')
  await expect(page.getByTestId('score-GRU-6')).toContainText('0,5429')
  for(const width of [1024,390,320]){
    await page.setViewportSize({width,height:768})
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
    if(width===390)await page.screenshot({path:join(evidence,'study23-mobile.png'),fullPage:true})
  }
  await page.getByRole('button',{name:'Phân tích lỗi của ET-hold'}).click()
  await expect(page.getByTestId('lab-driver')).toHaveValue('D5')
  await expect(page.getByTestId('error-cases-toggle')).toHaveAttribute('aria-expanded','true')
  await expect(page.getByTestId('error-example').locator('option')).toHaveCount(8)
})
test('V2.3 · mở kết quả từ bài nói rồi về đúng cảnh',async({page})=>{
  await page.goto('/#brief')
  await page.getByTestId('brief-next').click()
  await page.getByTestId('brief-agenda').click()
  await page.getByTestId('brief-study').click()
  await expect(page.getByTestId('study-driver')).toBeVisible()
  await page.getByRole('button',{name:'2 s',exact:true}).click()
  await page.getByRole('button',{name:'Xem GRU trên chuyến đi'}).click()
  await expect(page.getByTestId('model')).toHaveValue('GRU-6')
  await expect(page.getByTestId('seed')).toHaveValue('42')
  await expect(page.getByRole('button',{name:'2 s',exact:true})).toHaveAttribute('aria-pressed','true')
  await page.getByTestId('resume-show').click()
  await expect(page.getByTestId('brief')).toHaveAttribute('data-step','1')
})
test('V2.3 · liên kết trực tiếp và từ chối tệp sai số liệu',async({page})=>{
  await page.route('**/data/v23/study.json',r=>{
    const study=read('study')
    study.rows[0].tuned.false_alarms++
    return r.fulfill({json:study})
  })
  await page.goto('/#study')
  await expect(page.getByTestId('study23')).toBeVisible()
  await expect(page.getByText(/Thiếu dữ liệu nhận dạng tương thích/)).toBeVisible()
  await expect(page.getByTestId('study-driver')).toHaveCount(0)
  await expect(page.getByTestId('score-LSTM-6')).toContainText('0,6186')
  await expect(page.getByText(/Không mở được liên kết/)).toHaveCount(0)
})
