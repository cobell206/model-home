// Capture the staged templates with the viewer's own cameras and controls.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import path from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';

// Opaque still captures need only the compressed image chunk. Keep it verbatim.
function plainWebP(bytes) {
  const src = Buffer.from(bytes);
  assert.equal(src.toString('ascii',0,4),'RIFF');
  assert.equal(src.toString('ascii',8,12),'WEBP');
  assert.equal(src.readUInt32LE(4)+8,src.length);
  let frame;
  for (let start=12; start<src.length;) {
    const type = src.toString('ascii',start,start+4);
    const size = src.readUInt32LE(start+4);
    const end = start+8+size+(size%2);
    assert(end<=src.length);
    if (type==='VP8 ' || type==='VP8L') {
      assert(!frame);
      frame = src.subarray(start,end);
    } else {
      assert(['VP8X','ICCP','EXIF','XMP '].includes(type),'Unexpected WebP chunk '+type);
    }
    start = end;
  }
  assert(frame);
  const result = Buffer.concat([src.subarray(0,12),frame]);
  result.writeUInt32LE(result.length-8,4);
  return result;
}

const require = createRequire(import.meta.url);
const puppeteer = require(require.resolve('puppeteer-core', {
  paths: [path.resolve(process.env.HOUSEKIT_MODULES || 'node_modules','..')]
}));
const [directory, out, action] = process.argv.slice(2);
const site = fs.realpathSync(directory);
const manifest = JSON.parse(fs.readFileSync(path.join(site,'data/manifest.json')));
assert(['garden_house','sky_flat'].includes(manifest.id) && !manifest.floors.some(f=>f.scan));
const house = manifest.id==='garden_house';
const prefix = house ? 'house-2storey' : 'condo';
const group = house ? 'layout' : 'staging';
const pin = '.pin[data-groups~="'+group+'"]';
const field = '#opt-'+group;
const movie = action==='movie';
const types = {js:'text/javascript',css:'text/css',html:'text/html',json:'application/json',webp:'image/webp'};
fs.mkdirSync(out,{recursive:true});
const browser = await puppeteer.launch({executablePath:process.env.CHROME,headless:true,
  args:['--disable-background-networking','--disable-component-update','--no-first-run']});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(60000);
  await page.setViewport(movie ? {width:960,height:600} : {width:1600,height:1000});
  await page.emulateMediaFeatures([{name:'prefers-color-scheme',value:'light'}]);
  await page.setRequestInterception(true);
  page.on('request',r=>{
    const u=new URL(r.url());
    if (u.protocol==='data:') return r.continue();
    const file=path.join(site,u.pathname==='/'?'index.html':u.pathname);
    const contentType=types[path.extname(file).slice(1)];
    if (u.origin!=='http://kit.invalid' || !file.startsWith(site+path.sep) ||
        !contentType || !fs.existsSync(file)) {
      errors.push(u.pathname);
      return r.abort();
    }
    return r.respond({contentType,body:fs.readFileSync(file)});
  });
  await page.goto('http://kit.invalid/#test');

  async function settle() {
    await page.waitForFunction(()=>window.READY && !TEST.sweep && !TEST.PR.queue.length &&
      (TEST.S.mode==='walk' || Object.keys(TEST.view).every(k=>TEST.view[k]===TEST.goal[k])) &&
      (!TEST.post.on || TEST.post.n>=2));
    assert.deepEqual(errors,[]);
  }
  async function press(id,v) {
    await page.click('#'+id+' [data-v="'+v+'"]');
    await settle();
  }
  async function pose(x,y,bearing,tilt) {
    const clear = await page.evaluate((x,y,b,t)=>{
      const {eye,groundAt,canStand,redraw}=TEST;
      Object.assign(eye,{x,y,z:groundAt(x,y),yaw:(90-b)*Math.PI/180,pitch:t*Math.PI/180,to:null});
      redraw();
      return canStand(x,y);
    },x,y,bearing,tilt);
    assert(clear,'Obstructed camera at '+[x,y]);
  }
  async function shot(name) {
    await page.mouse.move(2,2);
    await settle();
    await wait(640);
    const bytes = await page.screenshot({type:'webp',quality:94});
    fs.writeFileSync(path.join(out,prefix+'-'+name+'.webp'),plainWebP(bytes));
    console.log(prefix,name);
  }
  async function picker() {
    await page.waitForSelector(pin,{visible:true});
    await page.click(pin);
    await page.waitForSelector('#picker',{visible:true});
  }
  await settle();
  if (movie) {
    assert(!house);
    let index=0;
    async function frame(count=1) {
      await settle();
      const bytes=await page.screenshot({type:'png'});
      for(let i=0;i<count;i++) fs.writeFileSync(path.join(out,String(index++).padStart(4,'0')+'.png'),bytes);
    }
    await pose(4.74,3.68,66,-13);
    await wait(700);
    await frame(12);
    await picker();
    await wait(300);
    await frame(13);
    await page.hover('#picker button[value="pair"]');
    await frame(7);
    await page.click('#picker button[value="pair"]');
    await page.mouse.move(2,2);
    await wait(480);
    assert.equal(await page.$eval(field,e=>e.value),'pair');
    await frame(16);
    for(let i=1;i<=48;i++) {
      const t=.5-.5*Math.cos(Math.PI*i/48);
      await pose(4.74+.52*t,3.68+1.35*t,66+65*t,-13+6*t);
      await frame(i===48?15:1);
    }
    console.log(index,'frames');
  } else {
    if(house) await press('state','remodel');
    await press('mode','3d');
    await shot('3d');
    await press('mode','plan');
    await shot('plan');
    await page.click('#measure');
    const point = await page.evaluate(()=>{
      const v=TEST.W(.18,.4,TEST.cur.meta.cut).project(TEST.cam);
      return [(1+v.x)*innerWidth/2,(1-v.y)*innerHeight/2];
    });
    await page.mouse.move(...point);
    await page.waitForFunction(()=>TEST.ghost.tags.length>1);
    await page.mouse.click(...point);
    const length=await page.evaluate(()=>TEST.meas.at(-1).label.len);
    assert(Math.abs(length-(house?3.65:2.22))<.02);
    await page.click('#measure');
    await shot('measure');
    await page.click('.distance');
    await page.keyboard.press('Delete');
    await press('mode','walk');
    // Dismiss the transient navigation hint with ordinary movement.
    await page.keyboard.press('w');
    await pose(...(house?[4.53,2.36,36,-12]:[4.74,3.68,66,-13]));
    await shot(house?'walk-kitchen':'walk-living');
    await picker();
    await shot('picker');
    await page.keyboard.press('Escape');
    await page.click('#tab');
    await shot('before');
    await page.select(field,house?'galley':'pair');
    assert.equal(await page.$eval(field,e=>e.value),house?'galley':'pair');
    await shot('after');
    await page.select(field,house?'island':'lounge');
    await page.click('#shut');
    if (house) {
      await pose(1.55,2.29,28,-14);
      await shot('walk-living');
      await press('floor','upper');
      await pose(5.32,3.86,58,-13);
      await shot('walk-bath');
    } else {
      await pose(5.24,4.19,156,-12);
      await shot('walk-kitchen');
      await pose(3.32,3.59,-65,-15);
      await shot('walk-bedroom');
    }
  }
  assert.deepEqual(errors,[]);
} finally {
  await browser.close();
}
