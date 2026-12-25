// Run with node from a checkout that already has the V2 website dependencies.
const { chromium }=require('../../../website/node_modules/@playwright/test');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const out=path.resolve(__dirname,'../evidence');
const file=pathToFileURL(path.resolve(__dirname,'../LUYEN_TRINH_BAY.html')).href;
const errors=[];
(async()=>{
  fs.mkdirSync(out,{recursive:true});
  const channel=fs.existsSync('C:/Program Files/Google/Chrome/Application/chrome.exe')?'chrome':
    fs.existsSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')?'msedge':undefined;
  const browser=await chromium.launch({channel,headless:true});
  try{
    const page=await browser.newPage({offline:true,viewport:{width:1366,height:768},reducedMotion:'reduce'});
    page.setDefaultTimeout(4500);
    page.on('pageerror',e=>errors.push(e.message));
    page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
    page.on('request',r=>{if(!r.url().startsWith('file:')&&!r.url().startsWith('data:'))errors.push(r.url())});
    await page.goto(file);
    await page.evaluate(()=>document.fonts.ready);
    const snap=async name=>page.screenshot({path:path.join(out,name+'.png'),fullPage:true});
    const click=s=>page.locator(s).first().click();
    const has=async(s,value)=>assert.ok((await page.locator(s).innerText()).includes(value),value);
    const checkHidden=async()=>{
      const t=await page.locator('body').innerText();
      assert(!/−0,0951|1,7758/.test(t));
      assert.equal(await page.locator('#plot polyline').evaluate(el=>el.points.length),50);
    };
    await has('main','−1,8710');
    await checkHidden();
    await click('[data-term=horizon]');
    await checkHidden();
    await page.keyboard.press('Escape');
    assert.equal(await page.evaluate(()=>document.activeElement.dataset.term),'horizon');
    await click('#notes');await checkHidden();await click('#close');
    await click('#reveal');
    await has('main','−0,0951');await has('main','1,7758');
    assert.equal(await page.locator('#plot polyline').evaluate(el=>el.points.length),60);
    await snap('01-dich');
    await click('#reveal');await checkHidden();
    await page.keyboard.press('ArrowRight');
    await has('main','0,6186');await has('.big','LSTM');
    await click('[data-mode=pooled]');await has('main','0,6841');await has('.big','AR');
    await snap('02-gop');
    await click('#next');
    await has('main','14,3%');await has('main','54,3%');
    await click('#next');
    await has('main','0,4270');await has('main','133,32');await has('main','119 / 226');
    await click('#next');await has('main','89,10%');await has('main','47,10%');
    await click('#next');await has('dialog','Kết luận');
    await click('#close');
    await click('#terms');await page.fill('#search','bao nham');await click('[data-term=false-hour]');
    await has('dialog','75,86');await click('[data-list]');assert.equal(await page.inputValue('#search'),'bao nham');
    await page.fill('#search','');assert.equal(await page.locator('.term').count(),40);
    const glossary=await page.locator('.term').evaluateAll(nodes=>nodes.map(n=>n.dataset.term));
    for(const id of glossary){
      await click('.term[data-term="'+id+'"]');await has('dialog','Ví dụ trong dự án');
      await click('[data-list]');
    }
    await page.fill('#search','dgdffjjjjd');await has('dialog','Không có kết quả');
    await page.keyboard.press('Escape');await page.locator('dialog').waitFor({state:'hidden'});
    for(const [i,route] of [[0,[1,3]],[1,[0,1,2,3]],[2,[0,1,2,3,4]],[3,[0,1,2,3,4]]]){
      await click('#route');await click(`[data-plan="${i}"]`);
      for(const j of route){
        assert.equal(await page.locator('nav button[aria-current]').getAttribute('data-jump'),String(j));
        if(i===3&&[1,2,4].includes(j)){
          await click('#notes');await has('dialog','Phản biện thêm');await click('#close');
        }
        await click('#next');
      }
      await has('dialog','Kết luận');await click('#close');
    }
    console.log('OK | time, hidden values, rewind, RMSE switch, IoU, detection, coverage, search, 4 routes');
    await click('#route');await click('[data-plan="2"]');
    for(const [width,height] of [[1366,768],[1440,900],[1024,768],[820,1024],[768,1024],[390,844],[320,700]]){
      await page.setViewportSize({width,height});
      const heights=[];
      for(let j=0;j<5;j++){
        await click(`[data-jump="${j}"]`);
        await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
        const bounds=await page.evaluate(()=>({
          width:document.documentElement.scrollWidth,foot:document.querySelector('footer').getBoundingClientRect().bottom,
          h:document.documentElement.scrollHeight,
          short:[...document.querySelectorAll('button')].filter(b=>b.offsetHeight&&b.offsetHeight<44).map(b=>b.textContent)
        }));
        if(j===0){
          await checkHidden();
          assert.ok(await page.locator('#plot rect').first().evaluate(el=>el.width.baseVal.value>20));
          await click('#reveal');await has('main','1,7758');
          assert.ok(await page.locator('#reveal').evaluate(el=>getComputedStyle(el).color==='rgb(255, 255, 255)'));
          await click('#reveal');await checkHidden();
        }
        heights.push(bounds.h);
        await page.mouse.move(0,0);
        if(bounds.width>width+1||width>=1024&&bounds.foot>height||bounds.short.length)errors.push([width,j,bounds]);
        if(width===1366||width===390&&[0,3].includes(j)||width===1024&&j===2||width===320&&j===0)await snap(`0${j+1}-${width}`);
        if(width===1366){
          const ids=await page.locator('aside [data-term]').evaluateAll(els=>els.map(e=>e.dataset.term));
          for(const id of ids){await click('[data-term="'+id+'"]');await has('dialog','Điểm dễ nhầm');await click('#close')}
        }
      }
      console.log(width+'px | 5 scenes | document heights '+heights.join(', '));
    }
    assert.deepEqual(errors,[]);
    console.log('OK | file opened offline, no remote requests or browser errors, 40 entries, 15 term links, 35 layouts');
  } finally {await browser.close()}
})().catch(e=>{console.error(e,errors);process.exitCode=1});
