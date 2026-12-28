// Local staged files and real clicks. Choose the fixture from the staged project.
import { templateGroups } from "./templates.mjs";
import { createRequire } from 'node:module';
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import { once } from 'node:events';

const require = createRequire(import.meta.url);
const puppeteer = require(require.resolve('puppeteer-core', {
  paths: [path.resolve(process.env.HOUSEKIT_MODULES || 'node_modules','..')]
}));
const [directory,out,...only] = process.argv.slice(2);
const base = fs.realpathSync(directory);
const types = {html:'text/html', css:'text/css', js:'text/javascript', json:'application/json', webp:'image/webp'};
const asked=[], errors=[];
const srv = http.createServer((q,s)=>{
  const u = new URL(q.url,'http://localhost').pathname.slice(1)||'index.html';
  asked.push(u);
  const file=path.resolve(base,u);
  if (!file.startsWith(base+path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    s.writeHead(404); return s.end();
  }
  s.writeHead(200,{'Content-Type':types[path.extname(file).slice(1)]||'application/octet-stream'});
  fs.createReadStream(file).pipe(s);
});
const manifest = JSON.parse(fs.readFileSync(path.join(base,'data/manifest.json'),'utf8'));
const read = key => JSON.parse(fs.readFileSync(path.join(base,'data',key+'.json'),'utf8'))[0];
const groups = templateGroups(manifest, {out,asked,read});
const selected = only.length ? only : Object.keys(groups).filter(k=>k!=='sale');
assert(selected.length);
for (const name of selected) assert(Object.hasOwn(groups,name),'Unknown test '+name);
fs.mkdirSync(out,{recursive:true});
srv.listen(0,'127.0.0.1');
await once(srv,'listening');
const origin='http://127.0.0.1:'+srv.address().port;
let browser;
try {
  browser=await puppeteer.launch({executablePath:process.env.CHROME,headless:true,
    args:['--disable-background-networking','--disable-component-update','--no-first-run']});
  const p=await browser.newPage();
  await p.setRequestInterception(true);
  p.on('request',r=>{
    if (r.url().startsWith(origin+'/') || r.url().startsWith('data:')) return r.continue();
    errors.push('External request '+r.url()); return r.abort();
  });
  p.on('pageerror',e=>{errors.push(e.message); console.error(e);});
  p.on('console',m=>{if(m.type()==='error'){errors.push(m.text()); console.error(m.text());}});
  p.on('response',r=>{if(r.status()>=400) errors.push(r.status()+' '+r.url());});
  p.on('requestfailed',r=>errors.push('Failed '+r.url()));
  const start = manifest.floors[0].states[0].key;
  p.setDefaultTimeout(Number(process.env.TEST_TIMEOUT)||15000);   // CI's software WebGL is much slower
  for (const name of selected) {
    console.log('checking',name); asked.length=0;
    const phone = name === 'phone';
    await p.setViewport(phone ? {width:390,height:844,isMobile:true,hasTouch:true,deviceScaleFactor:1}
                              : {width:1280,height:850,deviceScaleFactor:1});
    await p.emulateMediaFeatures([
      {name:'prefers-color-scheme',value:name==='dark'?'dark':'light'},
      {name:'prefers-reduced-motion',value:name==='access'?'reduce':'no-preference'}
    ]);
    await p.goto(origin+'/?group='+name+'#test');
    await p.waitForFunction(k=>window.READY && TEST.cur?.key===k,{timeout:60000},start);
    await groups[name](p);
    assert.deepEqual(errors,[]);
    console.log('pass',name);
  }
  console.log(selected.length,'groups passed');
} finally {
  await browser?.close();
  srv.close();
}
