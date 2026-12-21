/* Run from firmware. Mock the isolated setup AP, never contact a physical device. */
const {chromium}=require(process.env.AURUM_PLAYWRIGHT||'playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch();
 try{
  for(const width of [320,390,430,375,960]){
   const page=await browser.newPage({viewport:{width,height:850},isMobile:width<500,hasTouch:width<500});
   page.setDefaultTimeout(4000);
   const first=width===320,saved=Number(!first),errors=[];
   let phase=0,payload,uploads=0,infoReads=0;
   page.on('pageerror',e=>errors.push(e));
   await page.route('**/*',route=>{
    const req=route.request(),url=new URL(req.url());
    assert.equal(url.origin,'http://192.168.4.1');
    if(url.pathname==='/')return route.fulfill({path:'p7/main/setup.html',contentType:'text/html; charset=utf-8'});
    if(url.pathname==='/scan')return route.fulfill({json:[{name:'Aurum Lab',ok:true,rssi:-47},{name:'<test>',ok:false}]});
    if(url.pathname==='/link'){
     assert.equal(req.method(),'POST');
     assert.equal(req.headers()['x-aurum'],'desk');
     return route.fulfill({json:{id:'001122334455',code:(req.postData()==='!'?'b':'a').repeat(24),ip:'192.168.1.10'}})
    }
    if(url.pathname==='/firmware'){
     if(req.method()==='GET'){
      infoReads++;
      return route.fulfill({json:{version:'P7',slot:'ota_1',build:'1234abcd',limit:1900544,power:infoReads>1?1:0,ready:1}})
     }
     assert.equal(req.headers()['x-aurum'],'desk');
     assert.equal(req.headers()['content-type'],'application/octet-stream');
     assert.equal(req.postDataBuffer().length,8192);
     if(++uploads===1)return route.fulfill({status:400,body:'signature'});
     return route.fulfill({json:{accepted:true}})
    }
    assert.equal(url.pathname,'/api');
    if(req.method()==='POST'){payload=req.postDataJSON();phase=width===430?2:3}
    return route.fulfill({json:{saved,lan:width===430?1:0,bank:0,sell:0,mode:0,poll:5,rotate:0,supply:0,seconds:300,error:phase===2?1:0,phase}})
   });
   await page.goto('http://192.168.4.1/');
   await page.waitForSelector('#fields:enabled');
   const tap=s=>page.locator(s).click(),check=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await check();
   if(first||width===430){
    if(!first){
     await tap('[data-tab=wifi]');await tap('#reveal');
     await page.getByText(/aaaa aaaa/).waitFor();
     page.once('dialog',d=>d.accept());await tap('#renew');
     await page.getByText(/bbbb bbbb/).waitFor();
     await tap('[data-tab=display]');assert.equal(await page.textContent('#key'),'');
     await tap('[data-tab=wifi]');await tap('#change')
    }else assert(await page.isHidden('#lan'))
    await page.waitForFunction(()=>document.querySelector('#near').length===3);
    await page.screenshot({path:'build/p7-wifi.png',fullPage:true});
    await tap('#pick');
    assert(await page.locator('#items button').nth(2).isDisabled());
    await page.locator('#items button').nth(1).click();
    await page.fill('#password','test-only');
    await tap('button[type=submit]');
    await page.waitForSelector(first?'#settings[hidden]':'#issue:not(:empty)',{state:'attached'});
    assert.equal(payload.ssid,'Aurum Lab');
    if(!first)assert.equal(await page.inputValue('#password'),'')
   }else if(width===390){
    await page.screenshot({path:'build/p7-display.png',fullPage:true});
    await tap('.mode:nth-child(4) i');
    for(const [id,index] of [['supply',1],['seconds',2],['poll',0],['bank',2]]){
     await tap('[data-choose='+id+']');
     await page.locator('#items button').nth(index).click()
    }
    await tap('[data-sell="1"]');await check();
    await tap('button[type=submit]');
    await page.waitForSelector('#settings[hidden]',{state:'attached'});
    assert.deepEqual(payload,{mode:3,supply:1,seconds:900,poll:2,bank:2,sell:1,rotate:0})
   }else{
    assert.equal(infoReads,0);
    await tap('[data-tab=upgrade]');
    await page.getByText(/请接入 USB/).waitFor();
    assert(await page.isDisabled('#install'));
    await tap('[data-tab=display]');
    await tap('[data-tab=upgrade]');
    await page.waitForFunction(()=>!document.querySelector('#feedback').textContent);
    assert.equal(infoReads,2);
    await page.waitForSelector('#slot:not(:empty)');
    await check();
    await page.screenshot({path:'build/p7-update-'+width+'.png',fullPage:true});
    const send=n=>page.setInputFiles('#file',{name:'desk.bin',mimeType:'application/octet-stream',buffer:Buffer.alloc(n)});
    await send(8100);await tap('#powered');
    assert(await page.isDisabled('#install'));
    await send(8192);await tap('#install');
    await page.getByText(/签名校验失败/).waitFor();
    await tap('#powered');await tap('#install');
    await page.getByText(/签名通过/).waitFor();
    assert.equal(uploads,2);assert.equal(payload,undefined)
   }
   assert.deepEqual(errors,[]);
   console.log('OK',width);await page.close()
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
