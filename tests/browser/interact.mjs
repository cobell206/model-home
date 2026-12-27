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
const wait = ms=>new Promise(r=>setTimeout(r,ms));
const click = (p, sel) => p.click(sel);
const at = (p, x, y, z) => p.evaluate((x, y, z) => {
  const v = TEST.W(x,y,z+TEST.cur.elevation).project(TEST.cam);
  return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight];
},x,y,z);
const shot = async (p,name)=>{
  await wait(180);
  await p.screenshot({path:path.join(out,name+'.png')});
};
const ready = (p, key) => p.waitForFunction(k=>window.READY && TEST.cur.key===k,{timeout:15000},key);
const choose = (p,group,id) => click(p,'#'+group+' [data-v="'+id+'"]');
const floor = async(p,id,key)=>{
  await choose(p,'floor',id);
  await ready(p,key);
};
const visible = (p,opt)=>p.evaluate(tag=>TEST.cur.meshes.some(m=>m.userData.opt===tag&&m.visible),opt);
const hidden = (p,sel)=>p.$eval(sel,e=>e.hidden);
const demo = {
  async floors(p) {
    assert.equal(await p.title(),'The little loft');
    await shot(p,'home');
    await choose(p,'state','remodel');
    await ready(p,'lower-remodel');
    assert.equal(await p.evaluate(()=>Object.keys(TEST.cur.doors).length),1);
    await shot(p,'proposal');
    await floor(p,'upper','upper-current');
    assert.equal(await hidden(p,'#state'),true);
    assert.equal(await p.evaluate(()=>TEST.cur.g.position.y),2.88);
    await shot(p,'upper');
    await floor(p,'lower','lower-current');
    assert.equal(await hidden(p,'#state'),false);
    assert(asked.includes('data/lower-current.pack.json'));
    assert(!asked.includes('data/lower-current.json'));
    assert(!asked.some(u=>/scan|people|dog|yard/.test(u)));
  },
  async options(p) {
    const free=()=>p.evaluate(()=>TEST.walkable(TEST.cur.meta,5.92,2.55));
    assert.equal(await free(),false);
    await choose(p,'choices','clear');
    assert.equal(await visible(p,'preparation:island'),false);
    assert.equal(await free(),true);
    await p.reload();
    await ready(p,'lower-current');
    assert.equal(await free(),true);
    await choose(p,'choices','island');
    assert(await visible(p,'preparation:island'));
  },
  async finishes(p) {
    await floor(p,'upper','upper-current');
    assert(await visible(p,'splash:ocean'));
    const start=asked.length;
    await choose(p,'choices','earth');
    assert(await visible(p,'splash:earth'));
    assert(!await visible(p,'splash:ocean'));
    await shot(p,'clay');
    assert(!asked.slice(start).some(u=>/light|pack/.test(u)));
    await choose(p,'choices','ocean');
    await floor(p,'lower','lower-current');
  },
  async measure(p) {
    await choose(p,'mode','plan');
    await click(p,'#measure');
    await wait(150);
    for (const x of [4.45,6.45]) await p.mouse.click(...await at(p,x,1,0));
    const distance=await p.evaluate(()=>TEST.tape[0].distanceTo(TEST.tape[1]));
    assert(Math.abs(distance-2)<.025,'Two metre segment measured '+distance);
    await shot(p,'measure');
    await p.keyboard.press('Escape');
    assert.equal(await p.evaluate(()=>TEST.tape.length),0);
  },
  async hover(p) {
    await choose(p,'mode','plan');
    await wait(150);
    await p.mouse.move(...await at(p,5.92,2.55,.92));
    await p.waitForSelector('#hover:not([hidden])',{timeout:3000});
    assert.equal(await p.$eval('#hover',e=>e.textContent),'Kitchen island');
    await p.mouse.move(6,6);
    assert(await hidden(p,'#hover'));
  },
  async doors(p) {
    await choose(p,'mode','plan');
    await wait(150);
    const blocked=()=>p.evaluate(()=>!TEST.walkable(TEST.cur.meta,3.92,1.82));
    assert(await blocked());
    await p.mouse.click(...await at(p,3.97,1.82,1.9));
    await p.waitForFunction(()=>TEST.doorF(TEST.cur.meta,'y132_392')===1,{timeout:4000});
    assert(!await blocked());
    await shot(p,'door');
  },
  async walk(p) {
    await choose(p,'mode','walk');
    await wait(100);
    const y=await p.evaluate(()=>TEST.eye.y);
    await p.keyboard.down('w'); await wait(450); await p.keyboard.up('w');
    assert(await p.evaluate(()=>TEST.eye.y)>y);
    await choose(p,'eyes','1.38');
    await wait(120);
    assert.equal(await p.evaluate(()=>TEST.cam.position.y),1.38);
    await shot(p,'walk');
    await choose(p,'mode','3d');
  },
  async access(p) {
    assert(await p.evaluate(()=>[...document.querySelectorAll('button')].every(b=>b.textContent.trim() || b.ariaLabel)));
    await p.focus('#measure');
    await p.keyboard.press('Enter');
    assert(await p.evaluate(()=>TEST.S.measuring));
    await p.keyboard.press('Escape');
    await p.keyboard.press('Tab');
    assert.equal(await p.evaluate(()=>document.activeElement.id),'people');
    await p.keyboard.press('Space');
    assert(await p.evaluate(()=>TEST.S.people));
    await shot(p,'scale');
    await click(p,'#people');
  },
  async phone(p) {
    await p.setViewport({width:390,height:844,hasTouch:true,isMobile:true,deviceScaleFactor:1});
    await p.reload(); await ready(p,'lower-current');
    await shot(p,'phone');
    assert(await p.evaluate(()=>[...document.querySelectorAll('button')].every(b=>{
      const r=b.getBoundingClientRect();
      return !r.width || (r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight);
    })));
    await p.tap('#floor [data-v="upper"]');
    await ready(p,'upper-current');
    await p.tap('#choices [data-v="earth"]');
    assert(await visible(p,'splash:earth'));
    await shot(p,'phone-upper');
  }
};

// An optional second fixture uses the one-room sale example in the documentation.
const manifest = JSON.parse(fs.readFileSync(path.join(base,'data/manifest.json'),'utf8'));
const groups = templateGroups(manifest,{choose,click,ready,floor,visible,hidden,shot,at,asked}) ?? demo;
const selected=only.length?only:Object.keys(groups);
demo.sale = async p => {
  assert.equal(await p.title(),'Studio');
  for (const id of ['state','floor','people','eyes','scan']) assert(await hidden(p,'#'+id));
  assert.equal(await p.evaluate(()=>TEST.S.mode),'walk');
  assert.equal(await p.evaluate(()=>TEST.cam.position.y),1.55);
  await shot(p,'studio');
  await choose(p,'mode','plan');
  assert.equal(await p.$$eval('#choices button',buttons=>buttons.length),0);
  await shot(p,'studio-plan');
  await p.evaluateOnNewDocument(()=>{ window.DecompressionStream=undefined; });
  await p.reload();
  await ready(p,'main-current');
  assert(asked.includes('data/main-current.json'));
};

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
  await p.setViewport({width:1200,height:820,deviceScaleFactor:1});
  await p.goto(origin+'/#test');
  await ready(p,manifest.floors[0].states[0].key);
  await wait(100);
  for (const name of selected) {
    await groups[name](p);
    assert.deepEqual(errors,[]);
    console.log('pass',name);
  }
  console.log(selected.length,'groups passed');
} finally {
  await browser?.close();
  srv.close();
}
