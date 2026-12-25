import {test,expect,type Page} from '@playwright/test'
import {readFileSync} from 'node:fs'
import type {Detail,Index} from '../src/data'

// Numeric anchors come from the frozen CSV exports, independent of UI formatters.
const index = JSON.parse(readFileSync('public/data/index.json','utf8')) as Index
const vi=(x:number,n=4)=>x.toLocaleString('vi-VN',{minimumFractionDigits:n,maximumFractionDigits:n})
const faults:string[]=[]
test.beforeEach(async({page,context})=>{
  faults.length=0
  await context.route('**/*',route=>{
    const origin=new URL(route.request().url()).origin
    if(origin===(process.env.DRIVING_TEST_URL??'http://127.0.0.1:8772'))return route.continue()
    faults.push('Truy cập ngoài '+origin)
    return route.abort()
  })
  page.on('pageerror',error=>faults.push(error.message))
  page.on('console',msg=>{if(msg.type()==='error')faults.push(msg.text())})
})
test.afterEach(()=>expect(faults).toEqual([]))
async function open(page:Page,name:string) {
  await page.goto('/#'+name)
  await expect(page.locator('main.screen-'+name)).toBeVisible()
}

test('V2.2 · Phân biệt cửa sổ và sự kiện, giữ đúng mô hình tại ô ma trận D3',async({page})=>{
  await open(page,'recognition')
  const model=page.getByLabel('Bộ nhận dạng',{exact:true})
  const driver=page.getByRole('combobox',{name:'Tài xế',exact:true})
  await model.selectOption('RF')
  const scope=page.getByTestId('window-scope')
  await expect(scope).toContainText('35.142')
  await expect(scope).toContainText('40.130')
  await model.selectOption('ET-hold')
  await page.getByRole('button',{name:'Sự kiện',exact:true}).click()
  const event=page.getByTestId('event-scope')
  for(const value of ['119 / 226','119 / 416','133,665','133,32','0,3847','0,4270'])await expect(event).toContainText(value)
  await driver.selectOption('D3')
  for(const value of ['18 / 20','18 / 56','133,97','0,4282'])await expect(event).toContainText(value)
  await expect(event).not.toContainText('119 / 226')
  const brake=page.getByRole('table',{name:'Sự kiện theo lớp'}).getByRole('row').filter({hasText:'Phanh'})
  await expect(brake).toContainText('0,8125')
  await page.getByRole('button',{name:'Cửa sổ',exact:true}).click()
  const cell=page.locator('table.matrix tbody tr').nth(2).locator('button').nth(2)
  await expect(cell).toHaveText('161')
  await cell.click()
  await expect(page.getByTestId('pred-now')).toHaveText('Phanh')
  await expect(page.getByTestId('label-now')).toHaveText('Phanh')
  await expect(model).toHaveValue('ET-hold')
  const chosen=await page.getByTestId('session').inputValue()
  expect(index.sessions.find(s=>s.session===chosen)?.driver).toBe('D3')
})

test('V2.2 · Đổi cách gộp, khoảng dự báo và kịch bản, kể cả sau tải lại',async({page})=>{
  await open(page,'compare')
  const lead=page.getByTestId('rmse-leader')
  await expect(lead).toContainText('LSTM 6 kênh')
  await expect(lead).toContainText('0,6186')
  await page.getByRole('button',{name:'Gộp mốc',exact:true}).click()
  await expect(lead).toContainText('AR')
  await expect(lead).toContainText('0,6841')
  await expect(lead).toContainText('469.780')
  await page.reload()
  await expect(lead).toContainText('0,6841')
  await page.getByRole('button',{name:'2 s',exact:true}).click()
  await expect(lead).toContainText('0,8131')
  await expect(lead).toContainText('468.980')
  await page.getByRole('button',{name:'Mỗi tài xế',exact:true}).click()
  await page.getByTestId('dimension').selectOption('Kịch bản')
  const pressure=page.getByRole('table',{name:'Chỉ số dự báo'}).getByRole('row').filter({hasText:'áp suất lốp'})
  await expect(pressure.getByRole('cell',{name:'3',exact:true})).toBeVisible()
  await expect(pressure).toContainText('139.990')
  await expect(pressure).toContainText('0,8436')
})

test('V2.2 · Tính sai số độc lập rồi mở đúng lần phát, seed và đích',async({page})=>{
  await open(page,'forecast')
  const session=index.sessions.find(s=>s.driver==='D3'&&s.annotated)!
  const d=JSON.parse(readFileSync('public/data/'+session.session+'.json','utf8')) as Detail
  await page.getByTestId('session').selectOption(session.session)
  await page.getByTestId('model').selectOption('LSTM-6')
  await page.getByTestId('seed').selectOption('44')
  await page.getByRole('button',{name:'0,5 s',exact:true}).click()
  const pairs=d.forecast['LSTM-6:44:5'].flatMap((pred,i)=>{
    if(pred===null)return []
    const target=d.idx.indexOf(d.idx[i]+5)
    return [{idx:d.idx[i],err:Math.abs(pred-d.signals[0][target]!)}]
  })
  const mae=pairs.reduce((sum,p)=>sum+p.err,0)/pairs.length
  await expect(page.getByTestId('session-mae')).toHaveText(vi(mae))
  const worst=pairs.reduce((a,b)=>b.err>a.err?b:a)
  const row=page.getByRole('table',{name:'Kiểm tra sai số'}).getByRole('row').filter({hasText:vi(worst.err)})
  await row.getByRole('button',{name:'Xem mốc'}).click()
  await expect(page.getByTestId('clock')).toHaveAttribute('data-tick',String(worst.idx))
  await expect(page.getByTestId('seed')).toHaveValue('44')
  await expect(page.getByRole('button',{name:'0,5 s',exact:true})).toHaveAttribute('aria-pressed','true')
})

test('V2.2 · Cùng ngưỡng trên xác thực và độ phủ theo đúng nhãn đích',async({page})=>{
  await open(page,'lab')
  const shared=page.getByTestId('shared-validation')
  await expect(shared).toContainText('0,3828')
  await expect(shared).toContainText('0,4300')
  await page.getByRole('button',{name:'Dải dự báo',exact:true}).click()
  const summary=page.getByTestId('coverage-summary')
  for(const value of ['418.594 / 469.780','1.627 / 3.454','89,10%','47,10%'])await expect(summary).toContainText(value)
  await page.getByTestId('band-driver').selectOption('D3')
  await page.getByRole('button',{name:'2 s',exact:true}).click()
  await expect(summary).toContainText('1.586 / 3.454')
  await expect(page.getByTestId('coverage-2')).toContainText('87 / 424')
})
