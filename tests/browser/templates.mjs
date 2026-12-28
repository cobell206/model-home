// Drive the staged tour using its public registry. Geometry expectations below
// use only the invented examples. Every group also runs in isolation.
import assert from 'node:assert/strict';
import path from 'node:path';

const fixtures = {
  garden_house:{name:'house-2storey', door:'x432_281', probe:[6.24,3.82], group:'layout'},
  sky_flat:{name:'condo', door:'x426_645', probe:[8.04,4.55], group:'staging'},
  courtyard:{name:'demo', door:'y132_392', probe:[5.92,2.55], group:'preparation'}
};
const wait = ms=>new Promise(r=>setTimeout(r,ms));
const click = (p,s)=>p.click(s);
const hidden = (p,s)=>p.$eval(s,e=>e.hidden);
const press = (p,id,v)=>click(p,'#'+id+' [data-v="'+v+'"]');
const at = (p,x,y,z=0)=>p.evaluate((x,y,z)=>{
  const v=TEST.W(x,y,z).project(TEST.cam);
  return [(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight];
},x,y,z);
const settle = async p=>{
  try {
    await p.waitForFunction(()=>window.READY && !TEST.sweep && !TEST.PR.queue.length &&
      (TEST.S.mode==='walk' || Object.keys(TEST.view).every(k=>TEST.view[k]===TEST.goal[k])) &&
      (!TEST.post.on || TEST.post.n>=2) && !TEST.PR.errors);
  } catch (e) {
    // Say which condition was still pending, so a slow machine and a real fault look different.
    console.error('settle timed out:', await p.evaluate(()=>JSON.stringify({ready:!!window.READY, sweep:!!TEST.sweep,
      queue:TEST.PR.queue.length, errors:TEST.PR.errors, mode:TEST.S.mode,
      moving:Object.keys(TEST.view).filter(k=>TEST.view[k]!==TEST.goal[k]), post:TEST.post.on?TEST.post.n:'off'})));
    throw e;
  }
  await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
};
async function mode(p,m) {
  await press(p,'mode',m); await settle(p);
}
async function toggle(p,id) {
  await click(p,'#tab'); await wait(270); await click(p,'#'+id); await click(p,'#shut');
}
async function goto(p,st) {
  const [floor,state]=st.key.split('-');
  if (await p.evaluate(()=>TEST.S.floor)!==floor) {
    await press(p,'floor',floor); await settle(p);
  }
  if (await p.evaluate(()=>TEST.S.state)!==state) {
    await press(p,'state',state); await settle(p);
  }
  assert.equal(await p.evaluate(()=>TEST.cur.key),st.key);
}
const visible = (p,opt)=>p.evaluate(t=>TEST.cur.opts.some(m=>m.visible && m.userData.opt.split('&').includes(t)),opt);
const free = (p,xy)=>p.evaluate(xy=>TEST.canStand(...xy),xy);

export function templateGroups(manifest,{out,asked,read}) {
  const {floors,outside,figures,height}=manifest, start=floors[0].states[0];
  const fixture=fixtures[manifest.id] || {name:manifest.id};
  const states=floors.flatMap(f=>f.states).map(s=>({...s,meta:read(s.key)}));
  const options=states.flatMap(s=>Object.entries(s.meta.options||{}).map(([id,o])=>({
    s,id,...o,first:o.default,other:o.choices.find(c=>c.id!==o.default)?.id,
    footprint:Object.keys(s.meta.optFoot||{}).some(k=>k.startsWith(id+':'))
  })));
  const item=options.find(x=>x.id===fixture.group) || options.find(x=>x.footprint);
  const finish=options.find(x=>!x.footprint);
  const shot=async (p,name)=>{
    await p.mouse.move(2,2); await settle(p); await wait(480);
    await p.screenshot({path:path.join(out,fixture.name+'-'+name+'.png')});
  };
  const groups={
    async floors(p) {
      assert.equal(await p.title(),manifest.title);
      assert.equal(await p.evaluate(()=>TEST.S.mode),manifest.mode);
      assert.deepEqual(await p.$$eval('#floor button',bs=>bs.map(b=>b.textContent)),
        [...floors.map(f=>f.label),...(outside.enabled?[outside.label]:[])]);
      assert.equal(await hidden(p,'#floor'),floors.length===1 && !outside.enabled);
      for (const s of states) {
        await goto(p,s);
        const f=floors.find(f=>f.states.some(q=>q.key===s.key));
        assert.equal(await hidden(p,'#state'),f.states.length===1 && !f.scan);
        assert.equal(await p.$eval('#state [aria-pressed=true]',b=>b.textContent),s.label);
        assert(await p.evaluate(()=>TEST.cur.g.visible && TEST.cur.g.position.y===0 && !TEST.PR.errors));
        assert(asked.includes('data/'+s.key+'.pack.json'));
        assert(!asked.includes('data/'+s.key+'.json'));
      }
      await goto(p,item?.s || start);
      await mode(p,'3d'); await shot(p,'3d');
      await mode(p,'plan');
      assert(await p.evaluate(()=>document.querySelectorAll('.room').length===TEST.cur.meta.rooms.length));
      await shot(p,'plan');
    },
    async switching(p) {
      // Start multiple requests without waiting for previous fetches.
      await p.evaluate(()=>{
        for (const button of document.querySelectorAll('#floor button')) button.click();
        document.querySelector('#floor button').click();
        for (const button of document.querySelectorAll('#state button:not([data-v="@scan"])')) button.click();
        document.querySelector('#state button').click();
      });
      await settle(p);
      assert(await p.evaluate(k=>TEST.cur.key===k && TEST.cur.g.visible && !TEST.cur.outside,start.key));
    },
    async walk(p) {
      await goto(p,item?.s || start); await mode(p,'walk');
      assert.equal(await p.$eval('#eyes',e=>Number(e.ariaValueNow)),height.default);
      const imperial = manifest.units === 'imperial', step = imperial ? 6 : 10;
      const label = h => imperial ? Math.floor(h/12)+'′'+h%12+'″' : (h/100).toFixed(2)+' m';
      const expected = [];
      for (let h=height.min; h<=height.max; h++) if (h%step===0) expected.push(label(h));
      assert.deepEqual(await p.$$eval('#eyes .height-stop',marks=>marks.map(e=>{
        const r=e.getBoundingClientRect(), box=e.closest('#eyes').getBoundingClientRect();
        return r.width && r.right<=box.right && getComputedStyle(e).color!=='rgba(0, 0, 0, 0)' && e.textContent;
      })),expected);
      assert.equal(await p.$eval('#height-value',e=>e.textContent),label(height.default));
      assert(await p.evaluate(()=>TEST.canStand(TEST.eye.x,TEST.eye.y)));
      await shot(p,'walk');
      const xy=await p.evaluate(()=>[TEST.eye.x,TEST.eye.y]);
      await p.keyboard.down('w');
      await p.waitForFunction(([x,y])=>Math.hypot(TEST.eye.x-x,TEST.eye.y-y)>.1,{},xy);
      await p.keyboard.up('w');
      assert(await p.evaluate(()=>TEST.canStand(TEST.eye.x,TEST.eye.y)));
      await p.focus('#eyes');
      for (const [key,n] of [['Home',height.min],['ArrowUp',height.min+1],['End',height.max]]) {
        await p.keyboard.press(key); await settle(p);
        assert.equal(await p.$eval('#eyes',e=>Number(e.ariaValueNow)),n);
        assert(await p.evaluate(n=>Math.abs(TEST.cam.position.y-TEST.eye.z-n+.115)<.001,n*(imperial ? .0254 : .01)));
      }
      await p.reload(); await settle(p);
      assert.equal(await p.evaluate(()=>TEST.S.height),height.max);
      await p.evaluate(()=>localStorage.clear());
    },
    async probes(p) {
      await settle(p);
      assert(await p.evaluate(()=>TEST.post.on && TEST.post.ao && TEST.post.bloom && TEST.PR.done>0 &&
        TEST.PR.done===TEST.cur.rooms.length && !TEST.PR.errors && !TEST.gl.getContext().getError()));
      await toggle(p,'beams'); await mode(p,'walk');
      assert(await p.evaluate(()=>TEST.shafts.active));
      await mode(p,'plan'); assert(!await p.evaluate(()=>TEST.shafts.active));
      await toggle(p,'beams');
      const mirror=states.find(s=>s.meta.mirrors.length);
      if (mirror) {
        await goto(p,mirror); await mode(p,'walk');
        await p.evaluate(()=>{
          const {cur,eye,redraw}=TEST, plane=cur.planes[0], [a,,b]=plane.corners[0];
          const mid=a.clone().lerp(b,.5).addScaledVector(plane.n,1);
          Object.assign(eye,{x:mid.x,y:-mid.z,yaw:Math.atan2(plane.n.z,-plane.n.x),pitch:-.15}); redraw();
        });
        await settle(p);
        assert(await p.evaluate(()=>TEST.cur.planes.some(q=>q.rt && q.meshes[0].visible)));
        await shot(p,'mirror');
      }
    },
    async people(p) {
      assert.equal(await hidden(p,'#people'),!figures);
      assert.deepEqual(await p.evaluate(()=>Object.values(TEST.people).map(q=>Math.round(q.h/.0254))),manifest.figureHeights);
      if (!figures) return;
      await mode(p,'3d');
      assert(await p.evaluate(()=>Object.values(TEST.people).every(q=>q.g.visible && TEST.canStand(...TEST.whereIs(q)))));
      const [x,y]=await p.evaluate(()=>TEST.whereIs(TEST.people[0]));
      const [a,b]=await at(p,x,y,.95);
      await p.mouse.move(a,b); await p.mouse.down(); await p.mouse.move(a+22,b+14,{steps:5}); await p.mouse.up();
      assert(await p.evaluate(([x,y])=>{const [a,b]=TEST.whereIs(TEST.people[0]);return TEST.canStand(a,b) && Math.hypot(a-x,b-y)>.05;},[x,y]));
      await toggle(p,'people');
      assert(await p.evaluate(()=>Object.values(TEST.people).every(q=>!q.g.visible)));
      await toggle(p,'people');
    },
    async scans(p) {
      assert(!asked.some(s=>s.endsWith('.glb')));
      for (const f of floors) {
        await goto(p,f.states[0]);
        assert.equal(!!await p.$('#state [data-v="@scan"]'),!!f.scan);
        if (f.scan) {
          await press(p,'state','@scan'); await settle(p);
          assert(asked.includes('data/'+f.scan));
          assert(!await p.evaluate(()=>TEST.cur.g.visible));
          await mode(p,'plan'); await shot(p,'scan');
          await goto(p,f.states[0]);
        }
      }
    },
    async outdoors(p) {
      if (!outside.enabled) {
        assert(!await p.$('#floor [data-v="@outside"]'));
        await mode(p,'walk');
        assert(await p.evaluate(()=>TEST.cur.part.upper.every(m=>m.visible || m.userData.opt)));
        return;
      }
      await mode(p,'3d'); await press(p,'floor','@outside'); await settle(p);
      assert(await p.evaluate(()=>TEST.cur.outside && TEST.cur.states.every(s=>s.g.visible &&
        s.g.position.y===TEST.HEIGHT[s.floor]-TEST.HEIGHT[TEST.S.floor] &&
        s.part.cover.every(m=>m.visible) && s.part.cap.every(m=>!m.visible))));
      await shot(p,'outside'); await mode(p,'walk');
      assert(await p.evaluate(()=>TEST.canStand(TEST.eye.x,TEST.eye.y)));
      await goto(p,start);
    },
    async grass(p) {
      if (!outside.enabled || !manifest.surfaces.grass) { assert(await hidden(p,'#grass')); return; }
      await press(p,'floor','@outside'); await settle(p); await mode(p,'walk');
      assert(!await hidden(p,'#grass'));
      await p.evaluate(()=>{TEST.grass.HOLD=.45;});
      await toggle(p,'grass'); await settle(p);
      assert(await p.evaluate(()=>TEST.grass.tufts>0 && TEST.grass.shown>0 && TEST.grass.group.visible));
      await shot(p,'grass');
      await toggle(p,'grass'); await settle(p);
      assert(!await p.evaluate(()=>TEST.grass.group.visible));
    },
    async options(p) {
      if (!item) { assert(!await p.$('#choices select')); return; }
      const {s,id,first,other}=item;
      await goto(p,s); await mode(p,'3d');
      assert(await visible(p,id+':'+first));
      if (fixture.probe) {
        assert(!await free(p,fixture.probe));
        await p.waitForFunction(t=>TEST.DS.grid(TEST.cur.key) &&
          TEST.DS.casters.some(c=>c.name===t),{},id+':'+first);
      }
      await click(p,'#tab');
      assert(await p.$$eval('#choices h3',hs=>hs.some(h=>TEST.cur.meta.rooms.some(r=>h.textContent===r.name))));
      await p.select('#opt-'+id,other);
      assert(!await visible(p,id+':'+first));
      if (fixture.probe) assert(await free(p,fixture.probe));
      await shot(p,'options');
      await p.reload(); await settle(p); await goto(p,s);
      assert.equal(await p.$eval('#opt-'+id,e=>e.value),other);
      await p.select('#opt-'+id,first);
    },
    async finishes(p) {
      if (!finish) {
        assert(options.every(o=>o.footprint));
        assert(await p.evaluate(()=>TEST.cur.g.children.some(m=>m.material?.defines?.NMAP)));
        return;
      }
      const {s,id,first,other}=finish;
      await goto(p,s); await mode(p,'3d');
      assert(await visible(p,id+':'+first));
      const before=asked.length;
      await click(p,'#tab'); await p.select('#opt-'+id,other);
      assert(await visible(p,id+':'+other)); assert(!await visible(p,id+':'+first));
      await shot(p,'finish');
      assert(!asked.slice(before).some(s=>/light|pack/.test(s)));
      await p.select('#opt-'+id,first);
    },
    async pick(p) {
      if (!item) { assert(!await p.$('.pin')); return; }
      const {s,id,other}=item;
      await goto(p,s); await mode(p,'3d');
      const pin='.pin[data-groups~="'+id+'"]';
      await p.waitForSelector(pin,{visible:true});
      await p.hover(pin); await p.waitForSelector('#chip',{visible:true});
      assert((await p.$eval('#chip',e=>e.textContent)).includes(item.label));
      await click(p,'#chip');
      assert(await p.evaluate(g=>{
        const buttons=[...document.querySelectorAll('#picker button')].filter(b=>b.dataset.group===g);
        const o=TEST.cur.meta.options[g], value=document.getElementById('opt-'+g).value;
        return buttons.length===o.choices.length && o.choices.every((c,i)=>{
          const b=buttons[i];
          return b.textContent===c.label && b.value===c.id && b.ariaPressed===String(c.id===value);
        });
      },id));
      await shot(p,'picker');
      await p.keyboard.press('ArrowDown'); await p.keyboard.press('Enter');
      assert.equal(await p.$eval('#opt-'+id,e=>e.value),other);
      await p.select('#opt-'+id,item.first); await settle(p);
      await p.waitForSelector(pin,{visible:true});
      const point=await p.$eval(pin,b=>{
        const r=b.getBoundingClientRect();
        return [r.x+r.width/2,r.y+r.height/2];
      });
      await toggle(p,'changes'); assert(await hidden(p,'#pins'));
      await p.mouse.move(...point); await p.waitForSelector('#chip',{visible:true});
      assert((await p.$eval('#chip',e=>e.textContent)).includes(item.label));
      await p.mouse.click(...point); await p.waitForSelector('#picker',{visible:true});
      await p.keyboard.press('Escape'); await p.waitForSelector('#picker',{hidden:true});
      await toggle(p,'changes'); assert(!await hidden(p,'#pins'));
    },
    async measure(p) {
      await mode(p,'plan'); await click(p,'#measure');
      assert.equal(await p.$eval('#tapes [aria-pressed=true]',b=>b.dataset.v),'across');
      const z=states[0].meta.cut;
      // From the west finished face to the opposite partition in the examples.
      const a=await at(p,.18,.4,z);
      await p.mouse.move(...a);
      await p.waitForFunction(()=>TEST.ghost.tags.length>1);
      await p.mouse.click(...a);
      const length=()=>p.evaluate(()=>TEST.meas.at(-1)?.label.len);
      const span=fixture.name==='condo'?2.22:3.65;
      assert(Math.abs(await length()-span)<.02,'wall span '+await length());
      await click(p,'#clear'); await press(p,'tapes','points');
      // Both ends on the same cut wall.
      for (const y of [.41,2.41]) await p.mouse.click(...await at(p,.11,y,z));
      assert(Math.abs(await length()-2)<.03,'two-metre line '+await length());
      await click(p,'#measure'); assert.equal(await p.evaluate(()=>TEST.meas.length),1);
      await shot(p,'measure');
      await click(p,'.distance'); await p.keyboard.press('Delete');
      assert.equal(await p.evaluate(()=>TEST.meas.length),0);
    },
    async access(p) {
      await press(p,'mode','plan');
      assert(await p.evaluate(()=>TEST.view.ph===0 && TEST.goal.ph===0));
      await p.focus('#measure'); await p.keyboard.press('Space'); await p.keyboard.press('Tab');
      assert(await p.evaluate(()=>{
        const b=document.activeElement;
        return b.matches('#tapes button:focus-visible') && getComputedStyle(b).outlineStyle==='solid' &&
          getComputedStyle(b).transitionDuration==='0s';
      }));
      await p.keyboard.press('Tab'); await p.keyboard.press('Enter');
      assert.equal(await p.evaluate(()=>TEST.S.tape),'points');
      await p.focus('#tab'); await p.keyboard.press('Enter'); await p.keyboard.press('Escape');
      assert(await p.evaluate(()=>document.activeElement.id==='tab' && TEST.S.measuring));
      assert(await p.evaluate(()=>[...document.querySelectorAll('button')].every(b=>b.textContent.trim() || b.ariaLabel)));
    },
    async dark(p) {
      await mode(p,'3d');
      assert(await p.evaluate(()=>parseInt(getComputedStyle(document.body).backgroundColor.match(/\d+/)[0])<64));
      await shot(p,'dark');
    },
    async phone(p) {
      await goto(p,item?.s || start);
      await p.tap('#mode [data-v="3d"]'); await settle(p);
      assert(await p.evaluate(()=>!TEST.post.on && !TEST.grass.group));
      await p.waitForFunction(()=>!document.querySelector('#mode button:active') &&
        !document.querySelector('#mode').getAnimations({subtree:true}).length);
      assert(await p.evaluate(()=>[...document.querySelectorAll('nav button, #tab, #measure')].every(b=>{
        const r=b.getBoundingClientRect();
        return !r.width || (r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight && r.height>=44);
      })));
      await shot(p,'phone');
      if (item) {
        const pin='.pin[data-groups~="'+item.id+'"]';
        await p.waitForSelector(pin,{visible:true}); await p.tap(pin);
        await p.tap('#picker button[value="'+item.other+'"]');
        assert.equal(await p.$eval('#opt-'+item.id,e=>e.value),item.other);
        await p.select('#opt-'+item.id,item.first);
      }
      await p.tap('#mode [data-v="walk"]'); await settle(p);
      assert(!await hidden(p,'#eyes'));
      await p.tap('#tab'); await shot(p,'phone-options');
    },
    async fallback(p) {
      const script=await p.evaluateOnNewDocument(()=>{ window.DecompressionStream=undefined; });
      await p.reload(); await settle(p);
      assert(asked.includes('data/'+start.key+'.json'));
      await p.removeScriptToEvaluateOnNewDocument(script.identifier);
    },
    async sale(p) {
      assert.equal(floors.length,1); assert.equal(floors[0].states.length,1);
      assert.equal(await p.evaluate(()=>TEST.S.mode),'walk');
      for (const id of ['floor','state','people']) assert(await hidden(p,'#'+id));
      await groups.fallback(p);
    }
  };
  if (floors.length>1) groups.stacked=async p=>{
    await mode(p,'3d');
    const up=[...floors].sort((a,b)=>b.elevation-a.elevation)[0];
    await p.evaluate(()=>{
      const probe=TEST.PR.cube.update.bind(TEST.PR.cube);
      window.during=0;
      TEST.PR.cube.update=(...args)=>{ if (TEST.sweep) during++; return probe(...args); };
    });
    await goto(p,up.states[0]);
    assert(await p.evaluate(()=>!during && TEST.PR.done===TEST.cur.rooms.length && TEST.PR.done>0));
    const visible=await p.evaluate(()=>[...TEST.ready.values()].filter(s=>s.g.visible).map(s=>[s.floor,s.g.position.y]).sort());
    assert.deepEqual(visible, floors.filter(f=>f===up || outside.enabled && f.elevation<up.elevation)
      .map(f=>[f.id,f.elevation-up.elevation]).sort());
    await shot(p,'upper');
    await mode(p,'plan');
    assert(await p.evaluate(()=>[...TEST.ready.values()].filter(s=>s.g.visible).length===1));
  };
  if (fixture.door) {
    const d=states[0].meta.doors[fixture.door];
    async function doorPoint(p,f=0) {
      const r=(d.closed+(d.open-d.closed)*f)*Math.PI/180;
      return at(p,d.pivot[0]+d.w*.5*Math.cos(r),d.pivot[1]+d.w*.5*Math.sin(r),states[0].meta.cut);
    }
    groups.hover=async p=>{
      await mode(p,'plan');
      await p.mouse.move(...await doorPoint(p)); await p.waitForSelector('#hover',{visible:true});
      assert.equal(await p.$eval('#hover',e=>e.textContent),'Open door');
      await p.mouse.move(4,4); await p.waitForSelector('#hover',{hidden:true});
    };
    groups.doors=async p=>{
      await mode(p,'plan');
      const r=d.closed*Math.PI/180, threshold=[d.pivot[0]+d.w*.5*Math.cos(r),d.pivot[1]+d.w*.5*Math.sin(r)];
      assert(!await free(p,threshold));
      for (const f of [0,1]) {
        await p.mouse.click(...await doorPoint(p,f));
        await p.waitForFunction((id,to)=>TEST.doorF(TEST.cur.meta,id)===to,{},fixture.door,1-f);
        assert.equal(await free(p,threshold),!f);
      }
    };
  }
  return groups;
}
