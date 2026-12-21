/* Run from firmware with Playwright and Chromium available. Only mocked requests. */
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch();
 try {
  for(const width of [320,390,430]){
   const page=await browser.newPage({viewport:{width,height:820},isMobile:true,hasTouch:true});
   page.setDefaultTimeout(4000);
   const first=width===320, saved=Number(!first);
   let payload,phase=0,scans=0;
   const errors=[];
   page.on('pageerror',e=>errors.push(e));
   await page.route('**/*',async route=>{
    const req=route.request();
    const url=new URL(req.url());
    assert.equal(url.origin,'http://192.168.4.1');
    if(url.pathname==='/')return route.fulfill({path:'p6/main/setup.html',contentType:'text/html; charset=utf-8'});
    if(url.pathname==='/scan'){
     if(req.method()==='POST'){scans++;return route.fulfill({json:{}})}
     return route.fulfill({json:[{name:'Aurum lab',rssi:-48,ok:true},{name:'<test>',ok:false}]})
    }
    assert.equal(url.pathname,'/api');
    if(req.method()==='POST'){payload=req.postDataJSON();phase=width===430?2:3}
    return route.fulfill({json:{saved,bank:0,sell:0,mode:0,poll:5,rotate:0,supply:0,seconds:300,error:phase===2?1:0,phase}})
   });
   await page.goto('http://192.168.4.1/');
   await page.locator('fieldset:enabled').waitFor();
   if(width!==390){
    if(!first)await page.check('#change');
    await page.waitForSelector('#near option:nth-child(3)',{state:'attached'});
    assert(await page.locator('#near option').last().isDisabled());
    await page.click('#scan');
    await page.waitForSelector('#scan:enabled');
    assert.equal(scans,1);
    await page.selectOption('#near','Aurum lab');
    assert.equal(await page.inputValue('#ssid'),'Aurum lab');
    await page.fill('#password','abcdefgh');
    await page.selectOption('#supply','1');
    await page.selectOption('#seconds','60');
   }
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.screenshot({path:'build/p6-page-'+width+'.png',fullPage:true});
   await page.click('[type=submit]');
   if(width===430){
    await page.waitForSelector('#issue:not(:empty)');
    assert.equal(await page.inputValue('#password'),'');
    assert(await page.locator('#ssid').isEnabled());
   }else await page.waitForSelector('form',{state:'hidden'});
   assert.equal(!!payload.password,width!==390);
   assert.equal(payload.supply,+(width!==390));
   assert.equal(payload.seconds,width===390?300:60);
   assert.deepEqual(errors,[]);
   console.log('PASS mobile width',width);
   await page.close();
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
