
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
const runtimePackages=process.argv[2];
const req=createRequire(path.join(runtimePackages,"playwright/package.json"));
const {chromium}=req("./index.js");
const browser=await chromium.launch({
  headless:true, executablePath:"C:/Program Files/Google/Chrome/Application/chrome.exe",
  args:["--disable-background-networking","--disable-component-update"]
});
try {
  const page=await browser.newPage({viewport:{width:1440,height:1080},deviceScaleFactor:2});
  const localPage=path.resolve("outputs/T01_无雷达彩排/index.html");
  await page.goto(pathToFileURL(localPage).href);
  const clickExact=(name)=>page.getByRole("button",{name,exact:true}).click();
  const jumpRow=async(time,qualifier)=>{
    await page.getByRole("row").filter({has:page.getByText(time,{exact:true})}).filter({hasText:qualifier}).click();
  };
  await clickExact("实测 1 · 离座释放");
  await jumpRow("168.0","离座等待 → 已释放");
  await page.locator("#seatState").getByText("已释放",{exact:true}).waitFor();
  await page.locator("#seatTile").screenshot({path:"work/t01_final_ppt/release.png"});
  await clickExact("实测 2 · 真人回座");
  await jumpRow("162.3","离座等待 → 使用中");
  await page.locator("#seatState").getByText("使用中",{exact:true}).waitFor();
  await page.locator("#seatTile").screenshot({path:"work/t01_final_ppt/return.png"});
  await clickExact("载入模拟演示");
  await jumpRow("33.0","姿态提醒");
  if ((await page.locator("#source").innerText())!=="模拟数据" ||
      (await page.locator("#reminder").innerText())!=="已提醒") throw Error("Unexpected simulated data or reminder");
  await page.locator(".cards").screenshot({path:"work/t01_final_ppt/posture_demo.png"});
  console.log("Photographed three verified browser states.");
} finally {
  await browser.close();
}

