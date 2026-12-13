import {createRequire} from 'node:module';import fs from 'node:fs';import path from 'node:path';import {pathToFileURL} from 'node:url';
const {chromium}=createRequire(path.join(process.env.RUNTIME_NODE_MODULES,'playwright/package.json'))('./index.js');
const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',args:['--disable-background-networking','--disable-component-update']});
try{
const page=await browser.newPage({viewport:{width:1440,height:810}}),errors=[];
page.on('pageerror',e=>{errors.push(e.message);console.log(e.message)});
const go=file=>page.goto(pathToFileURL(path.resolve('outputs/'+file)).href);
await go('T01_坐姿复核与模拟提醒.html');await page.waitForFunction(()=>document.getElementById('stream-counts').textContent.includes('564'),null,{timeout:5000});
await page.selectOption('#source','demo');await page.click('#jump');console.log(await page.locator('#message').innerText(),await page.locator('#clock').innerText());
await go('T01_Demo自动彩排.html');await page.waitForFunction(()=>window.ready,null,{timeout:5000});
const full=process.argv.includes('--full'),dir='work/demo1213/'+(full?'frames':'test');
fs.mkdirSync(dir,{recursive:true});
const ts=full?Array.from({length:400},(_,i)=>i/5):[1,7,11,16,25,28,33,40,45,48,52,59,62,72,78];let states=[];
for(const [i,t] of ts.entries()){
 const state=await page.evaluate(t=>window.draw(t),t);states.push([t,...state]);
 if(!full||i%50===0)console.log(t,state.join(' '));
 if(t<50&&state[2]!=='实测数据'||t>=61&&state[1]!=='模拟数据 · 提醒演示'||(t>=71&&t<74&&state[2]!=='请调整坐姿')||(t>=74&&state[2]!=='坐正'))throw Error('source/state mismatch '+state);
 await page.screenshot({path:dir+'/'+String(full?i:t).padStart(3,'0')+'.png',timeout:12000});
}
fs.writeFileSync(dir+'/states.json',JSON.stringify(states)); if(errors.length)throw Error(errors);
}finally{await browser.close()}
