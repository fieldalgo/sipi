import {timedWait} from './waits.mjs';
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir,rm} from 'node:fs/promises';
import {join,resolve} from 'node:path';
import {tmpdir} from 'node:os';
import assert from 'node:assert/strict';
import {chromiumEnv} from './chromium-env.mjs';
import {connect, workerEvents} from './cdp.mjs';
import {staticServer} from './static-server.mjs';
const output=resolve(process.argv[2]); await mkdir(output,{recursive:true});
const webRoot=process.argv[3] ? resolve(process.argv[3]) : null;
const profile=await mkdtemp(join(tmpdir(),'sipi-controls-'));
const errors=[],remoteRequests=[],apiRequests=[],workerTargets=[],owned=[];
const pause=ms=>new Promise(r=>setTimeout(r,ms));
// Each wait's start and duration go to the drivers runner's record (waits.mjs); the wait itself is unchanged.
async function until(fn, label, timeout = 120000) { return timedWait(label, timeout, () => untilInner(fn, label, timeout)); }
async function untilInner(fn,label,timeout=120000){const end=Date.now()+timeout;while(Date.now()<end){const v=await fn();if(v)return v;await pause(120);}throw Error('Timed out: '+label);}
let cdp,serverLog='';const checks=[];
try {
  const args=webRoot?['-u',staticServer,'0','--bind','127.0.0.1','--directory',webRoot]:['-u','workbench/desktop/main.py','--no-browser'];
  const server=spawn(process.env.SIPI_PYTHON,args,{env:{...process.env,OPENBLAS_NUM_THREADS:'1'},stdio:['ignore','pipe','pipe']});owned.push(server);
  server.stdout.on('data',d=>serverLog+=d);server.stderr.on('data',d=>serverLog+=d);
  const url=await until(()=>{if(server.exitCode!==null)throw Error('Server exited before binding');return serverLog.match(webRoot?/http:\/\/127\.0\.0\.1:\d+\//:/http:\/\/127\.0\.0\.1:\d+\/#token=[\w-]+/)?.[0]},'server');
  const chrome=spawn(process.env.CHROME||'/usr/bin/chromium',['--headless=new','--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--disable-background-networking','--no-first-run','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{stdio:'ignore', env: chromiumEnv()});owned.push(chrome);
  const port=await until(async()=>{try{return (await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]}catch{return null}},'browser');
  const targets=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();cdp=await connect(targets.find(t=>t.type==='page').webSocketDebuggerUrl, {timeout: 30000, onEvent: workerEvents({errors, workerTargets, remoteRequests, apiRequests})});
  await cdp.call('Runtime.enable');await cdp.call('Network.enable');await cdp.call('Page.enable');
  await cdp.call('Page.navigate',{url});
  await until(()=>cdp.evaluate('document.readyState==="complete" && !!document.querySelector("#network-input-save")'),'page');
  await cdp.evaluate(`window.downloads=[];const previous=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(text=>window.downloads.push(text));return previous(b)};`);
  const cases=JSON.parse(await readFile(process.env.SIPI_CONTROL_CASES,'utf8'));
  async function load(path){
    const node=await cdp.call('Runtime.evaluate',{expression:'document.querySelector("#file")'});
    await cdp.call('DOM.setFileInputFiles',{objectId:node.result.objectId,files:[path]});
    await until(()=>cdp.evaluate('!document.querySelector("#save-editable").disabled'),'open finished');
    const status=await cdp.evaluate('document.querySelector("#status").textContent');assert.ok(status.includes('restored without calculating'),status);
  }
  async function download(id,raw=false){
    const before=await cdp.evaluate('window.downloads.length');await cdp.callFunction(function (id) { return document.getElementById(id).click(); }, id);
    await until(()=>cdp.callFunction(function (before) { return window.downloads.length>before; }, before),'download '+id);
    await until(()=>cdp.evaluate('!document.querySelector("#save-editable").disabled'),'save finished');
    const text=await cdp.callFunction(function (before) { return window.downloads[before]; }, before);return raw ? text : JSON.parse(text);
  }
  for(const item of cases){
    await load(item.path);
    for(const unit of ['µm','mil','mm']) await cdp.callFunction(function (unit) { document.querySelector('#unit').value=unit; return document.querySelector('#unit').dispatchEvent(new Event('change',{bubbles:true})); }, unit);
    assert.deepEqual(await download(item.kind+'-input-save'),item.input);
    const button=item.kind==='design'?'design':item.kind+'-calculate';
    await cdp.callFunction(function (button) { return document.getElementById(button).click(); }, button);
    await until(()=>cdp.evaluate('!document.querySelector("#save-editable").disabled'),'calculation '+item.kind);
    const status=await cdp.evaluate('document.querySelector("#status").textContent');assert.ok(status.startsWith('Calculation complete'),status);
    if(item.kind==='study'){
      const result=await download('study-save');
      // Preserve exact inputs and both results before numerical parity assertions.
      await writeFile(join(output,`study-${checks.length}.json`),JSON.stringify({input:item.input,actual:result,expected:item.direct},null,2));
      assert.deepEqual(result.rows.map(r=>r.parameters),item.direct.rows.map(r=>r.parameters));
      for(let i=0;i<result.rows.length;i++){assert.equal(result.rows[i].status,'complete');assert.ok(Math.abs(result.rows[i].impedance/item.direct.rows[i].impedance-1)<1e-9);}
    }
    if(item.kind==='network') {
      const text=await download('touchstone-save',true);
      const numbers=t=>t.split('[Network Data]')[1].split('[End]')[0].trim().split(/\s+/).map(Number);
      const actual=numbers(text), expected=numbers(item.direct.touchstone);assert.equal(actual.length,expected.length);assert.ok(actual.every(Number.isFinite)&&expected.every(Number.isFinite));
      actual.forEach((v,i)=>assert.ok(Math.abs(v-expected[i])<=1e-10*Math.max(1,Math.abs(expected[i]))));
    }
    // A successful width target changes the geometry deliberately. Reopen the
    // original request before checking the saved inputs a second time.
    if(item.kind==='design') await load(item.path);
    assert.deepEqual(await download(item.kind+'-input-save'),item.input);
    checks.push({kind:item.kind,inputSchema:item.input.schema,status:'passed'});
  }
  await cdp.call('Emulation.setDeviceMetricsOverride',{width:390,height:900,deviceScaleFactor:1,mobile:true});
  const layout=await cdp.evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,buttons:['design','study','network'].map(k=>{const r=document.getElementById(k+'-input-save').getBoundingClientRect();return {kind:k,height:r.height,left:r.left,right:r.right}})})`);
  assert.ok(layout.scroll<=390,JSON.stringify(layout));for(const r of layout.buttons){assert.ok(r.height>=44&&r.left>=0&&r.right<=390,JSON.stringify(r));}
  await writeFile(join(output,'controls-mobile.png'),Buffer.from((await cdp.call('Page.captureScreenshot',{format:'png',captureBeyondViewport:true})).data,'base64'));
  await cdp.evaluate('document.querySelector("#exit").click()');await until(()=>cdp.evaluate('document.querySelector("#status").textContent.includes("Application closed")'),'close');
  if(!webRoot) await until(()=>server.exitCode===0,'host exit');
  assert.deepEqual(errors,[]);assert.deepEqual(remoteRequests,[]);if(webRoot)assert.deepEqual(apiRequests,[]);
  await writeFile(join(output,'report.json'),JSON.stringify({status:'passed',runtime:webRoot?'worker':'native',checks,layout,errors,remoteRequests,workerTargets},null,2));
} catch(error){
  let state=null;try{state=await cdp?.evaluate('({status:document.querySelector("#status")?.textContent})')}catch{}
  await writeFile(join(output,'failure.json'),JSON.stringify({error:error.message,state,checks,errors,serverLog:serverLog.replace(/#token=[\w-]+/g,'#token=[redacted]')},null,2));throw error;
} finally {cdp?.ws.close();for(const p of owned.reverse())if(p.exitCode===null)p.kill();await pause(400);await rm(profile,{recursive:true,force:true,maxRetries:5});}
