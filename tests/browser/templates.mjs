import assert from 'node:assert/strict';

const fixtures = {
  garden_house: {
    name:'house-2storey', start:'lower-current', key:'lower-remodel',
    tag:'layout', first:'island', other:'galley', probe:[6.24,3.82],
    door:'x432_281', threshold:[4.82,2.86],
  },
  sky_flat: {
    name:'condo', start:'main-current', key:'main-current',
    tag:'staging', first:'lounge', other:'pair', probe:[8.04,4.55],
    door:'x426_645', threshold:[4.77,6.53],
  }
};

export function templateGroups(manifest, {choose, click, ready, floor, visible, hidden, shot, at, asked}) {
  const f=fixtures[manifest.id];
  if (!f) return;
  const single=f.name==='condo';
  const walkable=(p,xy)=>p.evaluate(([x,y])=>TEST.walkable(TEST.cur.meta,x,y),xy);
  const proposal=async p=>{
    if (!single) await choose(p,'state','remodel');
    await ready(p,f.key);
  };
  const groups={
    async floors(p) {
      assert.equal(await p.title(),manifest.title);
      assert.equal(await p.evaluate(()=>TEST.S.mode),single?'walk':'3d');
      assert(asked.includes('data/'+f.start+'.pack.json'));
      assert(!asked.includes('data/'+f.start+'.json'));
      if (single) {
        assert.deepEqual(manifest.floors.map(l=>[l.elevation,l.states.map(s=>s.key)]),[[0,[f.start]]]);
        for (const id of ['state','floor','people','eyes','scan','roof']) assert(await hidden(p,'#'+id));
        assert.deepEqual(await p.evaluate(()=>TEST.cur.meta.rooms.map(r=>r.name).sort()),
                         ['Bath','Bedroom','Entry','Living + kitchen']);
        assert.equal(await p.$$eval('#floor button, #state button',b=>b.filter(x=>x.offsetWidth).length),0);
      } else {
        assert.equal(await hidden(p,'#state'),false);
        assert(!await walkable(p,[6.2,2.81]));
        assert.equal(await p.$$eval('#choices button',b=>b.length),0);
        await floor(p,'upper','upper-current');
        assert(!await walkable(p,[.75,3]));
        assert.equal(await p.evaluate(()=>TEST.cur.g.position.y),2.88);
        await click(p,'#roof');
        assert(await p.evaluate(()=>TEST.cur.meshes.some(m=>m.userData.layer==='cover'&&m.visible)));
        await shot(p,'roof');
        await floor(p,'lower',f.start);
      }
      await proposal(p);
      if (!single) assert(await walkable(p,[6.2,2.81]));
      await choose(p,'mode','3d');
      await shot(p,f.name+'-3d');
      if (single) {
        for (const id of ['state','floor','roof']) assert(await hidden(p,'#'+id));
      } else {
        await choose(p,'state','current');
        await ready(p,f.start);
      }
    },
    async doors(p) {
      await choose(p,'mode','plan');
      await p.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      assert(!await walkable(p,f.threshold));
      await p.mouse.click(...await at(p,...f.threshold,1.9));
      await p.waitForFunction(id=>TEST.doorF(TEST.cur.meta,id)===1,{timeout:4000},f.door);
      assert(await walkable(p,f.threshold));
      if (single) assert(await walkable(p,[5.6,7.28]));
      await shot(p,'plan');
    },
    async walk(p) {
      await proposal(p);
      await choose(p,'mode','walk');
      await p.mouse.move(2,2);
      await shot(p,f.name+'-walk');
      const y=await p.evaluate(()=>TEST.eye.y);
      await p.keyboard.down('w');
      await p.waitForFunction(y=>TEST.eye.y>y+.12,{timeout:3000},y);
      await p.keyboard.up('w');
    },
    async options(p) {
      await proposal(p);
      await choose(p,'mode','3d');
      assert(await visible(p,f.tag+':'+f.first));
      assert(!await walkable(p,f.probe));
      await choose(p,'choices',f.other);
      assert(!await visible(p,f.tag+':'+f.first));
      assert(await visible(p,f.tag+':'+f.other));
      assert(await walkable(p,f.probe));
      await shot(p,'alternate');
      await p.reload();
      await ready(p,f.start);
      await proposal(p);
      assert(await visible(p,f.tag+':'+f.other));
      await choose(p,'choices',f.first);
    },
    async phone(p) {
      await p.setViewport({width:390,height:844,hasTouch:true,isMobile:true,deviceScaleFactor:1});
      await p.reload();
      await ready(p,f.start);
      await proposal(p);
      await p.tap('#choices [data-v="'+f.other+'"]');
      assert(await visible(p,f.tag+':'+f.other));
      assert(await p.evaluate(()=>[...document.querySelectorAll('button')].every(b=>{
        const r=b.getBoundingClientRect();
        return !r.width || (r.left>=0 && r.right<=innerWidth && r.bottom<=innerHeight);
      })));
      await shot(p,'phone');
      await choose(p,'choices',f.first);
    }
  };
  if (!single) groups.finishes=async p=>{
    await proposal(p);
    await floor(p,'upper','upper-remodel');
    assert(await visible(p,'splash:ocean'));
    const start=asked.length;
    await choose(p,'choices','earth');
    assert(await visible(p,'splash:earth'));
    assert(!await visible(p,'splash:ocean'));
    assert(!asked.slice(start).some(u=>/light|pack/.test(u)));
    await shot(p,'tile');
    await choose(p,'choices','ocean');
  };
  return groups;
}
