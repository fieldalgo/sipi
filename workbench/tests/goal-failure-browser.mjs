import {timedWait} from './waits.mjs';
// Real browser acceptance; no browser automation package is required.
import {spawn, spawnSync} from 'node:child_process';
import {mkdtemp, readFile, writeFile, mkdir, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import assert from 'node:assert/strict';

import {chromiumEnv} from './chromium-env.mjs';
import {connect, workerEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const output = resolve(process.argv[2] || '.validation/sipi-project-history-browser');
const webRoot = process.argv[3] ? resolve(process.argv[3]) : null;
await mkdir(output, {recursive: true});
const profile = await mkdtemp(join(tmpdir(), 'sipi-browser-'));
const owned = [], errors = [], remoteRequests = [], apiRequests = [], workerTargets = [];
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 90000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn, label, timeout = 90000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) { const value = await fn(); if (value) return value; await pause(150); }
  throw new Error('Timed out: ' + label);
}
let cdp, serverLog = '';
try {
  const serverArgs = webRoot ? ['-u',staticServer,'0','--bind','127.0.0.1','--directory',webRoot] : ['-m','sipi','gui','--no-browser'];
  const server = spawn(process.env.SIPI_PYTHON || 'python', serverArgs, {cwd:profile,env:{...process.env,OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});
  owned.push(server);server.stdout.on('data',data=>serverLog+=data);server.stderr.on('data',data=>serverLog+=data);
  const url=await until(()=>serverLog.match(webRoot ? /http:\/\/127\.0\.0\.1:\d+\// : /http:\/\/127\.0\.0\.1:\d+\/#token=[\w-]+/)?.[0],'server launch');
  const found=spawnSync('which',['chromium','google-chrome','chromium-browser'],{encoding:'utf8'});
  const chrome=process.env.CHROME || found.stdout?.trim().split('\n')[0];
  assert.ok(chrome,'Chrome/Chromium is required');
  const browser=spawn(chrome,['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore', env: chromiumEnv()});owned.push(browser);
  const port=await until(async()=>{try{return (await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];}catch{return null;}},'browser launch');
  const targets=await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  cdp=await connect(targets.find(target=>target.type==='page').webSocketDebuggerUrl, {timeout: method => method === 'Runtime.evaluate' ? 310000 : 30000, onEvent: workerEvents({errors, workerTargets, remoteRequests, apiRequests})});
  await cdp.call('Runtime.enable');await cdp.call('Network.enable');await cdp.call('Page.enable');
  await cdp.call('Target.setAutoAttach',{autoAttach:true,waitForDebuggerOnStart:true,flatten:true});
  const downloads=join(profile,'downloads');await mkdir(downloads);
  await cdp.call('Browser.setDownloadBehavior',{behavior:'allow',downloadPath:downloads});
  const target=new URL(url);target.pathname='/saved.html';
  await cdp.call('Page.navigate',{url:target.href});
  await until(()=>cdp.evaluate('document.readyState==="complete" && !!document.querySelector("#project-start")'),'project page');

  const fixture=spawnSync(process.env.SIPI_PYTHON||'python',['workbench/tests/failed_goal_cases.py'],{encoding:'utf8',env:{...process.env,OPENBLAS_NUM_THREADS:'1'}});
  assert.equal(fixture.status,0,fixture.stderr);const cases=JSON.parse(fixture.stdout),checks=[],records=[];
  const text=()=>cdp.evaluate('document.querySelector("#input-text").value');
  const status=()=>cdp.evaluate('document.querySelector("#status").textContent');
  const input=async value=>cdp.callFunction(function (value) { document.querySelector("#input-text").value=value; return document.querySelector("#input-text").dispatchEvent(new Event("input")); }, value);
  const click=async id=>cdp.callFunction(function (id) { return document.getElementById(id).click(); }, id);
  const idle=()=>until(()=>cdp.evaluate('!document.querySelector("#record").disabled'),'failure view operation',180000);
  async function download(id,name){await rm(join(downloads,name),{force:true});await click(id);return until(async()=>{try{return await readFile(join(downloads,name),'utf8');}catch{}},name);}
  function compare(a,b,path='execution'){
    if(typeof b==='number'){assert.equal(typeof a,'number',path);assert.ok(Number.isFinite(a)&&Math.abs(a-b)<=1e-10*Math.max(Math.abs(b),1e-30),path);}
    else if(b!==null&&typeof b==='object'){assert.deepEqual(Object.keys(a).sort(),Object.keys(b).sort(),path);for(const k of Object.keys(b))compare(a[k],b[k],path+'.'+k);}
    else assert.equal(a,b,path);
  }
  async function checkView(execution){
    const got=await cdp.evaluate('(()=>{const c=document.querySelector("#material-results");return {hidden:c.hidden,title:c.querySelector("h3")?.textContent,text:c.textContent,tables:Array.from(c.querySelectorAll("table"),t=>Array.from(t.querySelectorAll("tbody tr"),r=>Array.from(r.cells,c=>({text:c.textContent,value:c.dataset.value??null}))))}})()');
    assert.equal(got.hidden,false);assert.match(got.title,/target not accepted/);assert.ok(got.text.includes(execution.error.message));
    const expected=[[["Single-ended",execution.input.target_ohm,execution.input.tolerance_ohm]],[[execution.input.variable,...execution.input.bounds]],execution.error.history.map((r,i)=>[i,r.stage,r.parameter,r.value])];
    assert.deepEqual(got.tables,expected.map(rows=>rows.map(row=>row.map(value=>({text:typeof value==='number'?String(Number(value.toPrecision(7))):value,value:typeof value==='number'?String(value):null})))));
    assert.match(got.text,/does not select a solution/);
  }
  for(const [index,item] of cases.entries()){
    await input(JSON.stringify(item.input));
    if(index===0){await click('project-start');await idle();}
    await click('record');await idle();
    const execution=await cdp.evaluate('JSON.parse(document.querySelector("#output").textContent)');
    assert.equal(execution.status,'failed');assert.equal(execution.result,null);compare(execution,item.execution);await checkView(execution);
    const raw=await download('save-record','sipi-execution-record.json');records.push({raw,value:JSON.parse(raw)});
    await writeFile(join(output,item.name+'-execution.json'),JSON.stringify(execution,null,2));await writeFile(join(output,item.name+'-record.json'),raw);
    for(const width of [1400,390]){
      await cdp.call('Emulation.setDeviceMetricsOverride',{width,height:900,deviceScaleFactor:1,mobile:width<600});
      assert.equal(await cdp.evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
      const clip=await cdp.evaluate('(()=>{const r=document.querySelector("#material-results").getBoundingClientRect();return{x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height,scale:1}})()');
      await writeFile(join(output,item.name+'-'+width+'.png'),Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip})).data,'base64'));
    }
    const project=JSON.parse(await download('project-save','sipi-analysis-project.json'));assert.equal(project.designs[0].records.length,index+1);
    for(let j=0;j<=index;j++)assert.deepEqual(project.designs[0].records[j],records[j].value);
    checks.push(item.name+': every completed history row and phase match failed execution; record/export preserved');
  }
  const current=await text();
  await cdp.callFunction(function (value) { document.querySelector("#project-record").value=value; return document.querySelector("#project-record").dispatchEvent(new Event("change")); }, records[0].value.run_id);
  await click('project-view');await idle();assert.equal(await text(),current);await checkView(records[0].value.receipt.execution);
  assert.match(await cdp.evaluate('document.querySelector("#material-results h3").textContent'),/^Saved run/);
  assert.equal(await download('save-record','sipi-execution-record.json'),records[0].raw);
  const before=await cdp.evaluate('document.querySelector("#output").textContent');
  const inert=await cdp.callFunction(function (value) { return (async()=>{const {renderMaterialResults}=await import('./material-results.js');const c=document.querySelector('#material-results');const original=value,hostile=structuredClone(original);hostile.error.message='<img src=x onerror="window.failureInjected=true">';renderMaterialResults(c,hostile);const safe=c.textContent.includes(hostile.error.message)&&!c.querySelector('img')&&window.failureInjected===undefined;hostile.error.history[0].value=NaN;renderMaterialResults(c,hostile);const hidden=c.hidden&&c.children.length===0;renderMaterialResults(c,original,{historical:true});return safe&&hidden;})(); }, records[0].value.receipt.execution);
  assert.equal(inert,true);assert.equal(await cdp.evaluate('document.querySelector("#output").textContent'),before);
  checks.push('historical failure retains current input/raw bytes; hostile errors inert and malformed history falls back');
  await cdp.evaluate('document.querySelector("#example-choice").value="constant-target";document.querySelector("#example").click()');
  assert.equal(await cdp.evaluate('document.querySelector("#material-results").hidden'),true);
  await click('record');await idle();
  const success=await cdp.evaluate('JSON.parse(document.querySelector("#output").textContent)');assert.equal(success.status,'complete');
  assert.ok(Math.abs(success.result.residual)<=1&&Math.abs(success.result.refined_residual)<=1);
  assert.equal(await cdp.evaluate('document.querySelector("#material-results h3").classList.contains("error")'),false);
  const finalProject=JSON.parse(await download('project-save','sipi-analysis-project.json'));assert.equal(finalProject.designs[0].records.length,4);
  for(let i=0;i<3;i++)assert.deepEqual(finalProject.designs[0].records[i],records[i].value);
  checks.push('editing clears failed view; successful recovery keeps failed records and removes failure presentation');
  await click('exit');await until(async()=>/closed|stopped/.test(await status()),'shutdown');if(!webRoot)await until(()=>server.exitCode===0,'installed host exit');
  assert.deepEqual(errors,[]);assert.deepEqual(remoteRequests,[]);if(webRoot)assert.deepEqual(apiRequests,[]);
  await writeFile(join(output,'report.json'),JSON.stringify({status:'passed',mode:webRoot?'browser-worker':'installed-native',checks,errors,externalRequests:remoteRequests,workerTargets},null,2));
} catch(error) {
  let application=null;try{application=await cdp?.evaluate('({status:document.querySelector("#status")?.textContent,outputHidden:document.querySelector("#output")?.hidden})');}catch{}
  await writeFile(join(output,'failure.json'),JSON.stringify({status:'failed',failure:error.message,application,errors,remoteRequests,
    serverLog:serverLog.replace(/#token=[\w-]+/g,'#token=[redacted]')},null,2));throw error;
} finally {
  cdp?.ws.close();for(const process of owned.reverse())if(process.exitCode===null)process.kill();
  await pause(400);await rm(profile,{recursive:true,force:true,maxRetries:5});
}
