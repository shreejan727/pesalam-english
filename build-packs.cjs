const {chromium}=require('playwright');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM || '/usr/bin/chromium',args:['--no-sandbox']});
 try{
 const page=await browser.newPage({viewport:{width:390,height:844}});
 await page.goto('http://127.0.0.1:8765/');
 if(!await page.evaluate(()=>document.body.scrollWidth<=innerWidth))throw Error('mobile overflow');
 const data=await page.evaluate(()=>packs);
 for(const [i,p] of data.entries()){
 await page.evaluate(i=>show(i,0), i);
 for(const row of p.lessons){
 await page.click('#card summary');
 if(!await page.locator('#card details').isVisible()||!(await page.innerText('#card details')).includes(row[5]))throw Error('missing answer');
 await page.click('#card button');
 }
 await page.keyboard.press('Escape');
 const pdf=await browser.newPage();
 await pdf.goto('http://127.0.0.1:8765/');
 await pdf.evaluate(({p,i})=>{
 document.body.innerHTML='<style>@page{size:A5;margin:0}body{padding:0;font-size:16px;print-color-adjust:exact}main{padding:36px;break-after:page;height:209mm;border-top:18px solid '+(i?'#ffda70':'#69d6b4')+'}aside{padding:19px;background:#fff;border-radius:16px;margin:22px 0}h2{margin:35px 0 10px}footer{margin-top:20px}</style>'+p.lessons.map(([title,q,a,ta,task,answer],j)=>`<main><small>PESALAM ENGLISH　 /　 DAY 0${j+1} OF 07</small><h2>${title}</h2>${p.title} · Read both parts aloud. <aside>${q}<blockquote>${a}</blockquote><span lang="ta">${ta}</span></aside><small>YOUR TURN</small><p>${task}</p><br><hr><br><hr><footer><small>SAMPLE REPLY</small><p>${answer}</p>□ I tried it without looking.<br><a href="https://www.instagram.com/pesalam.english/">@pesalam.english</a></footer></main>`).join('');
 },{p,i});
 await pdf.evaluate(()=>document.fonts.ready);
 await pdf.pdf({path:'docs/'+p.slug+'.pdf',preferCSSPageSize:true,printBackground:true});
 }
 } finally {await browser.close()}
})();
