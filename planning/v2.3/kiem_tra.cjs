// Kiểm thử luồng nói độc lập bằng Playwright có sẵn trong dự án.
const {chromium}=require('../../website/node_modules/playwright')
const assert=require('node:assert/strict')
const fs=require('node:fs')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
async function run(){
 const dest=path.join(__dirname,'shots','demo')
 fs.mkdirSync(dest,{recursive:true})
 const browser=await chromium.launch({channel:fs.existsSync('C:/Program Files/Google/Chrome/Application/chrome.exe')?'chrome':'msedge',headless:true})
 try{
  const page=await browser.newPage({offline:true,reducedMotion:'reduce'})
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())})
  const file=pathToFileURL(path.join(__dirname,'TRINH_BAY_THU.html')).href
  const keys=key=>page.keyboard.press(key)
  const l=s=>page.locator(s)
  const click=s=>l(s).click({timeout:3000})
  const has=async (s,expected)=>assert.ok((await l(s).innerText()).includes(expected),s+' '+expected)
  const sizes=[[1366,768],[1024,768],[1440,900],[1280,650],[820,1180],[768,1024],[390,844],[320,700]]
  let scenes=0
  for(const [width,height] of sizes){
   await page.setViewportSize({width,height})
   await page.goto(file)
   await page.evaluate(()=>document.fonts.ready)
   for(const [j,s] of ['80 chuyến','−1,871','1,776','0,6186','0,6841','119 / 416','47,1%'].entries()){
    await has('#screen',s)
    if(j===1||j===2){
     assert.equal((await l('#graph').getAttribute('aria-label')).includes('−0,095'),j===2)
     assert.equal((await l('#graph polyline').getAttribute('points')).split(' ').length,j===1?50:60)
    }
    if(j===3||j===4)await has('#answer',j===3?'LSTM':'AR')
    const bounds=await page.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight])
    assert.ok(bounds[0]<=width && (width<900 || bounds[1]<=height+1),JSON.stringify({width,height,j,bounds}))
    if([1024,390].includes(width))await page.screenshot({path:path.join(dest,width+'-'+j+'.png'),fullPage:true})
    await click('#explain')
    if(j===1)assert.doesNotMatch(await l('#inside').innerText(),/−0,095|1,7758/)
    await keys('Escape')
    assert.equal(await page.evaluate(()=>document.activeElement.id),'explain')
    await click('#speak')
    await has('#inside','Thời lượng')
    await click('#close')
    if(j===2){
     await keys('ArrowLeft')
     assert.doesNotMatch(await l('#screen').innerText(),/−0,095|1,776/)
     await keys('ArrowRight')
    }
    if(width<900)await click('#next')
    else await keys('ArrowRight')
    scenes++
   }
   await has('#answer','80 chuyến')
   await click('#next')
   await has('#action','Xem số đo')
   await click('#agenda')
   await click('[data-fast="1"]')
   await keys('Escape')
   await has('#screen','0,6186')
   await click('#next')
   await has('#screen','0,6841')
   await click('#agenda')
   await click('[data-fast="0"]')
   await keys('Escape')
   await has('#screen','0,6841')
   await click('#agenda')
   await click('[data-fast="1"]')
   await click('[data-jump="0"]')
   for(const s of ['0,6186','0,6841','119 / 416','47,1%','80 chuyến']){
    await click('#next')
    await has('#screen',s)
   }
   console.log(width+'x'+height,'passed')
  }
  await page.setViewportSize({width:1366,height:768})
  await page.goto(file)
  await page.evaluate(()=>document.fonts.ready)
  await page.screenshot({path:path.join(dest,'1366-mo-dau.png')})
  if(await page.evaluate(()=>document.fullscreenEnabled)){
   await click('#full')
   await page.waitForFunction(()=>!!document.fullscreenElement,null,{timeout:4000})
   await click('#full')
   await page.waitForFunction(()=>!document.fullscreenElement,null,{timeout:4000})
   console.log('Fullscreen passed')
  }
  assert.deepEqual(errors,[])
  console.log('Offline states',scenes,'plus short route. No network requests or page errors.')
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})
