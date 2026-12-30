import { createRequire } from 'module'
const require = createRequire('E:/chandan/.tools/shots/x.js')
const puppeteer = require('puppeteer-core')
import fs from 'fs'
const OUT='E:/chandan/.cache/pager-refs/out', W=1440,H=900
fs.mkdirSync(OUT,{recursive:true})
// node film.mjs a resolve=https://resolve.ai linear=https://linear.app   (a = browser profile name)
const [,, prof, ...sites]=process.argv
const b=await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true,userDataDir:`E:/chandan/.cache/pager-refs/prof-${prof}`,args:['--mute-audio','--no-first-run']})
const wait=ms=>new Promise(r=>setTimeout(r,ms))
for(const s of sites){
  const [name,url]=s.split('='); const p=await b.newPage(); await p.setViewport({width:W,height:H})
  const fr=[]; const snap=async l=>{try{fr.push([l,(await p.screenshot({type:'jpeg',quality:60,encoding:'base64'}))])}catch{}}
  try{
    await p.goto(url,{waitUntil:'domcontentloaded',timeout:30000}); await wait(1200); await snap('1.2 s')
    await wait(3000); await snap('4 s')
    const h=await p.evaluate(()=>document.documentElement.scrollHeight)
    for(const k of [1,2,4,6]){ for(let i=0;i<8;i++){await p.mouse.wheel({deltaY:H*(k>2?2:1)/8}); await wait(60)} await wait(900); await snap(`scroll ${k}`)}
    const t=await b.newPage(); await t.setViewport({width:1500,height:680})
    await t.setContent(`<body style="margin:0;background:#888;font:14px sans-serif"><b>${name} · ${h}px tall</b><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px">${fr.map(f=>`<div><img style="width:100%" src="data:image/jpeg;base64,${f[1]}"></div>`).join('')}</div>`)
    await t.screenshot({path:`${OUT}/${name}.jpg`,type:'jpeg',quality:70}); await t.close(); console.log(name,'ok',h)
  }catch(e){console.log(name,'ERR',e.message.slice(0,90))}
  await p.close()
}
await b.close()
