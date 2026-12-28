// Record a packed home at fixed camera positions. See docs/tour-video.md.
import {createRequire} from 'node:module';
import {parseArgs} from 'node:util';
import {execFileSync} from 'node:child_process';
import {once} from 'node:events';
import fs from 'node:fs';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';

const {values, positionals} = parseArgs({allowPositionals:true, options:{
  preview:{type:'boolean'}, fps:{type:'string',default:'30'}, crf:{type:'string',default:'25'}
}});
const [site, script, out] = positionals;
const fps = Number(values.fps), crf = Number(values.crf);
if (positionals.length !== 3 || ![24,30].includes(fps) || !Number.isInteger(crf) || crf<0 || crf>51)
  throw Error('Usage: node tools/record_tour.mjs SITE SHOTS.json OUTPUT_STEM [--preview] [--fps 24|30] [--crf 25]');
const base = fs.realpathSync(site);
const shots = JSON.parse(fs.readFileSync(script,'utf8'));
if (!Array.isArray(shots) || !shots.length) throw Error('Expected a nonempty array of shots');
const require = createRequire(import.meta.url);
const puppeteer = require(require.resolve('puppeteer-core', {
  paths:[path.resolve(process.env.HOUSEKIT_MODULES || 'node_modules','..')]
}));

const types = {html:'text/html',css:'text/css',js:'text/javascript',json:'application/json',webp:'image/webp'};
const server = http.createServer((req,res)=>{
  try {
    const name = decodeURIComponent(new URL(req.url,'http://localhost').pathname.slice(1));
    const file = fs.realpathSync(path.resolve(base,name || 'index.html'));
    if (!file.startsWith(base+path.sep) || !fs.statSync(file).isFile()) throw Error();
    res.setHeader('Content-Type',types[path.extname(file).slice(1)] || 'application/octet-stream');
    fs.createReadStream(file).on('error',()=>res.destroy()).pipe(res);
  } catch {
    res.writeHead(404).end();
  }
});

async function openSite(browser) {
  const origin = 'http://127.0.0.1:'+server.address().port;
  const page = await browser.newPage();
  await page.setViewport({width:1600,height:1000,deviceScaleFactor:1});
  await page.setRequestInterception(true);
  page.on('request',r=>r.url().startsWith(origin+'/') || r.url().startsWith('data:') ? r.continue() : r.abort());
  page.on('pageerror',e=>console.error(e));
  // Disable the viewer's timed transitions. Only the script advances the camera.
  await page.emulateMediaFeatures([{name:'prefers-reduced-motion',value:'reduce'},
    {name:'prefers-color-scheme',value:'light'}]);
  await page.goto(origin+'/#test');
  await page.addStyleTag({content:`
    #hint, #load, #hover, #eyes { display:none !important }
    #pins { visibility:hidden }
    #picker { min-width:270px }
    #picker button { min-height:48px; font-size:20px }
    #picker h3, #chip { font-size:18px }
    #tap { position:fixed; z-index:50; width:42px; height:42px; pointer-events:none;
      border:3px solid white; background:#196aff38; box-shadow:0 0 0 2px #1256da,0 2px 9px #0006;
      border-radius:50%; translate:-50% -50% }
  `});
  await page.waitForFunction(()=>window.READY && window.TEST,{timeout:90000});
  await page.evaluate(()=>{
    const ring = document.createElement('div');
    ring.id = 'tap'; ring.hidden = true; document.body.append(ring);
    const people = document.getElementById('people');
    if (!people.hidden && people.ariaPressed==='true') people.click();
  });
  return page;
}

async function settle(page) {
  await page.waitForFunction(()=>window.READY && !TEST.sweep && !TEST.PR.queue.length &&
    (TEST.S.mode==='walk' || Object.keys(TEST.view).every(k=>TEST.view[k]===TEST.goal[k])) &&
    (!TEST.post.on || TEST.post.n>=2),{timeout:90000});
  if (await page.evaluate(()=>TEST.PR.errors)) throw Error('Could not render reflections');
}

// Runs inside the viewer. Heading is clockwise from +Y, as in the floor's eye.
function camera(pose) {
  const {eye,view,goal,post,render,groundAt,canStand} = TEST;
  if (Array.isArray(pose)) {
    const [x,y,heading,pitch] = pose;
    if (!canStand(x,y)) throw Error('Blocked walk at '+x+', '+y);
    Object.assign(eye,{x,y,z:groundAt(x,y),yaw:(90-heading)*Math.PI/180,pitch:pitch*Math.PI/180,to:null});
  } else if (pose!==undefined) {
    view.th = goal.th = pose*Math.PI/180;
  }
  // Begin a fresh accumulation. Zero also stops idle sharpening between shots.
  post.n = 0;
  for (let i=0; i<(post.on ? 4 : 1); i++) render();
  post.n = 0;
}

async function record(page,dir) {
  const file = i=>path.join(dir,i+'.jpg');
  const cdp = await page.createCDPSession();
  let index = 0, saved = 0;
  const grab = async (format,quality)=>{
    const {data} = await cdp.send('Page.captureScreenshot',{format,quality});
    return Buffer.from(data,'base64');
  };
  const frames = seconds=>{
    if (!Number.isFinite(seconds) || seconds<=0) throw Error('Expected positive seconds');
    return Math.max(1,Math.round(seconds*fps));
  };
  async function take(repeats=1) {
    const first = file(saved++);
    fs.writeFileSync(first,await grab('jpeg',97));
    if (!values.preview) for (let i=1;i<repeats;i++) fs.linkSync(first,file(saved++));
    index += repeats;
  }
  async function animate(seconds,update) {
    const n = frames(seconds);
    for (let i=0;i<n;i++) {
      if (values.preview && i%Math.round(fps*.65) && i!==n-1) { index++; continue; }
      const t = n===1 ? 1 : i/(n-1);
      await update(t*t*(3-2*t));
      await take();
    }
  }
  async function tap(selector,hold=.35,pose) {
    const [x,y] = await page.$eval(selector,b=>{
      b.scrollIntoView({block:'nearest'});
      const r = b.getBoundingClientRect();
      const x = r.left+r.width/2, y = r.top+r.height/2;
      if (!b.contains(document.elementFromPoint(x,y))) throw Error('Target is covered or hidden');
      return [x,y];
    });
    await page.mouse.move(x,y);
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    await page.evaluate(camera);
    await take(frames(hold));
    const ring = (scale,alpha)=>page.evaluate((x,y,s,a)=>{
      const el = document.getElementById('tap');
      el.hidden = !a;
      Object.assign(el.style,{left:x+'px',top:y+'px',scale:String(s),opacity:String(a)});
    },x,y,scale,alpha);
    await animate(.32,t=>ring(1.65-t,t));
    await page.mouse.click(x,y);
    await page.mouse.move(1,1);
    // A state or finish can load new geometry and rebuild reflection probes.
    if (!selector.startsWith('.pin')) {
      await page.evaluate(()=>TEST.redraw());
      await settle(page);
    }
    await page.evaluate(camera,pose);
    await animate(.4,t=>ring(.65+t*1.35,1-t));
  }
  for (const shot of shots) {
    console.log((index/fps).toFixed(2)+'s',JSON.stringify(shot));
    if ('walk' in shot || 'overview' in shot) {
      const walk = 'walk' in shot, mode = walk ? 'walk' : '3d';
      const point = p=>{
        if (!walk && (p===true || Number.isFinite(p))) return [p===true ? 35 : p];
        if (walk && Array.isArray(p) && [3,4].includes(p.length) && p.every(Number.isFinite))
          return p.length===3 ? [...p,-6] : p;
        throw Error('Invalid camera position '+JSON.stringify(p));
      };
      const a = point(walk ? shot.walk : shot.overview), b = shot.to===undefined ? a : point(shot.to);
      if (await page.evaluate(()=>TEST.S.mode)!==mode) await tap('#mode [data-v="'+mode+'"]',.35,walk ? a : a[0]);
      // Check even the parts of a path skipped by the preview, at 2 cm intervals.
      if (walk) await page.evaluate(([x,y],[u,v])=>{
        const steps = Math.max(1,Math.ceil(Math.hypot(u-x,v-y)/.02));
        for (let i=0;i<=steps;i++) {
          const a = x+(u-x)*i/steps, b = y+(v-y)*i/steps;
          if (!TEST.canStand(a,b)) throw Error('Blocked walk at '+a+', '+b);
        }
      },a,b);
      await animate(shot.seconds ?? 1,async t=>{
        const p = a.map((v,i)=>v+(b[i]-v)*t);
        await page.evaluate(camera,walk ? p : p[0]);
      });
    } else if ('option' in shot) {
      const {option,choice} = shot;
      await page.evaluate(()=>document.getElementById('pins').style.visibility='visible');
      await tap('.pin[data-groups~="'+option+'"]',.65);
      await tap('#picker button[data-group="'+option+'"][value="'+choice+'"]',.85);
      if (await page.$eval('#opt-'+option,b=>b.value)!==choice) throw Error('Choice failed: '+choice);
      await page.evaluate(()=>document.getElementById('pins').style.visibility='');
    } else if ('state' in shot || 'floor' in shot) {
      const key = 'floor' in shot ? 'floor' : 'state';
      await tap('#'+key+' [data-v="'+shot[key]+'"]');
      if (await page.evaluate(k=>TEST.S[k],key)!==shot[key]) throw Error('Switch failed: '+key);
    } else if ('pause' in shot) await take(frames(shot.pause));
    else throw Error('Unknown shot '+JSON.stringify(shot));
    if (!values.preview && (shot.poster || !fs.existsSync(path.join(dir,'poster.webp'))))
      fs.writeFileSync(path.join(dir,'poster.webp'),await grab('webp',90));
  }
  console.log(index+' frames, '+(index/fps).toFixed(2)+'s');
  return saved;
}

function encode(dir,count) {
  const run = (...args)=>execFileSync(process.env.FFMPEG || 'ffmpeg',
    ['-hide_banner','-loglevel','error','-y','-framerate',String(fps),'-i',path.join(dir,'%d.jpg'),...args],
    {stdio:'inherit'});
  if (values.preview) {
    run('-vf','scale=400:250,tile=4x'+Math.ceil(count/4),'-frames:v','1',out+'-preview.png');
    return;
  }
  const color = ['-vf','scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p',
    '-color_range','tv','-colorspace','bt709'];
  console.log('Encoding MP4');
  run(...color,'-c:v','libx264','-crf',String(crf),'-preset','slow','-movflags','+faststart',out+'.mp4');
  console.log('Encoding WebM');
  run(...color,'-c:v','libvpx-vp9','-crf','36','-b:v','0','-row-mt','1','-cpu-used','3',out+'.webm');
  fs.copyFileSync(path.join(dir,'poster.webp'),out+'-poster.webp');
}

fs.mkdirSync(path.dirname(out),{recursive:true});
const dir = fs.mkdtempSync(path.join(os.tmpdir(),'tour-'));
try {
  let browser,count;
  try {
    server.listen(0,'127.0.0.1');
    await once(server,'listening');
    browser = await puppeteer.launch({executablePath:process.env.CHROME,headless:true,
      args:['--disable-background-networking','--disable-component-update','--no-first-run']});
    const page = await openSite(browser);
    await settle(page);
    count = await record(page,dir);
  } finally {
    await browser?.close();
    server.close();
  }
  encode(dir,count);
} finally {
  fs.rmSync(dir,{recursive:true,force:true});
}
