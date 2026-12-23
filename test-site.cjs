const {chromium}=require('playwright'),assert=require('node:assert/strict');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROMIUM||'/usr/bin/chromium',args:['--no-sandbox','--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']});
 try{
 const p=await b.newPage();p.setDefaultTimeout(3000);
 const issues=[];p.on('pageerror',e=>issues.push(e.message));
 for(const name of ['index','messages','practice','spoken','interview']){
 await p.goto('http://127.0.0.1:8765/'+name+'.html');
 console.log(name,await p.locator('h1').count(),issues);
 for(const width of [320,390,768,1280]){
 await p.setViewportSize({width,height:850});
 assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),name+width);
 if(width===390)await p.screenshot({path:'/tmp/'+name+'.png',fullPage:true});
 }
 if(name==='index'){
 await p.click('[onclick="quiz()"]');await p.click('#answers button');await p.click('dialog form button');
 await p.click('[onclick="intro()"]');await p.click('#example');assert.match(await p.innerText('#result'),/Meena/);await p.click('dialog form button');
 assert.equal(await p.locator('.product').count(),2);
 }else if(name==='messages'){
 for(let i=0;i<12;i++){
 await p.selectOption('#scenario',{index:i});
 await p.fill('#recipient','Test');
 for(let j=0;j<2;j++){
 await p.selectOption('#tone',{index:j});
 const draft=await p.inputValue('#draft');assert(!draft.includes('@'));assert(draft.includes('Test'));
 }}
 }else if(name==='practice'){
 for(let i=0;i<14;i++){await p.click('#next');assert(await p.innerText('#challenge'))}
 for(let i=0;i<2;i++){await p.click('#record');await p.waitForTimeout(400);await p.click('#record');await p.waitForSelector('audio:nth-of-type('+(i+1)+')')}
 await p.click('#next');assert.equal(await p.locator('audio').count(),0);
 }else{
 await p.click('button.light');await p.frameLocator('iframe').locator('#time').click();
 await p.click('dialog form button');
 const url='https://topmate.io/thewealthaura/'+(name==='spoken'?'2477009':'2477082');
 assert.equal(await p.locator('.checkout a').getAttribute('href'),url);
 assert.equal(await p.locator('.detail a[href^="https"]').getAttribute('href'),url);
 await p.click('.guide summary');
 assert.match(await p.innerText('.guide'),/Export notes/);
 assert.equal(await p.locator('.reviews').count(),1);
 assert(await p.evaluate(name=>{checkout[name]='https://topmate.io/example/123';return product(+(name==='interview')).includes('Continue to Topmate')},name));
 }}
 assert.deepEqual(issues,[]);
 }finally{await b.close()}
})();
