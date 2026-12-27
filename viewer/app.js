import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { loadState, markers } from './scene.js';

const W = (x, y, z = 0) => new T.Vector3(x, z, -y);
const $ = id => document.getElementById(id);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const feet = m => { const h = Math.round(m / .0254 * 2) / 2, f = Math.floor(h / 12); return `${f}′${Math.floor(h - f * 12)}${h % 1 ? '½' : ''}″`; };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), RAD = Math.PI / 180;
function inside(poly, x, y) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [a, b] = poly[i], [d, e] = poly[j]; if ((b > y) !== (e > y) && x < (d - a) * (y - b) / (e - b) + a) c = !c; } return c; }
function signed(poly, x, y) {                        // distance to the outline, negative inside
  let d = 1e9; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [a, b] = poly[j], [c, e] = poly[i], u = c - a, v = e - b, t = clamp(((x - a) * u + (y - b) * v) / (u * u + v * v || 1), 0, 1); d = Math.min(d, Math.hypot(x - a - t * u, y - b - t * v)); }
  return inside(poly, x, y) ? -d : d;
}
const walkable = (meta, x, y) => meta.walk.some(p => inside(p[0], x, y) && !p.slice(1).some(h => inside(h, x, y))) && !inFurniture(meta, x, y) && !inDoor(meta, x, y);
// meta.walk leaves the optional pieces out; the chosen ones block their footprint, with the same .17 m clearance as walls
const inFurniture = (meta, x, y) => Object.keys(meta.options || {}).some(g => (meta.optFoot?.[`${g}:${choiceOf(meta, g)}`] || []).some(p => signed(p, x, y) < .17));

function choiceOf(meta, g) { const o = meta.options?.[g], c = picks[g]?.choice; return o && (o.choices.some(q => q.id === c) ? c : o.default); }
function chosen(st, m) { if (!m.userData.opt) return true; return m.userData.opt.split('&').every(t => { const [g, c] = t.split(':'); return choiceOf(st.meta, g) === c; }); }   // 'g1:c1&g2:c2': a finish inside a geometry choice
function axisSnap(from, p) { const d = p.clone().sub(from), L = d.length(); for (const k of ['x', 'y', 'z']) if (Math.abs(d[k]) > L * .9945) { const q = p[k]; p = from.clone(); p[k] = q; break; } return p; }
const doorState = new Map(), DOORTIME = 500;          // `floor:id` -> { f, from, to, t0, ms }; DOORTIME for a quarter turn or a slide
const bakedAt = d => d.kind === 'slide' || d.open === d.closed ? 0 : clamp((d.baked - d.closed) / (d.open - d.closed), 0, 1);
const doorKey = (meta, id) => meta.floorName + ':' + id;
const doorF = (meta, id) => doorState.get(doorKey(meta, id))?.f ?? bakedAt(meta.doors[id]);
const doorWants = (meta, id) => doorState.get(doorKey(meta, id))?.to ?? bakedAt(meta.doors[id]);
const doorsMoving = () => [...doorState.values()].some(q => q.f !== q.to);
function leafAt(d, f) {                              // the leaf's centre line in plan, as it stands
  const [x, y] = d.pivot; if (d.kind === 'slide') { const X = x + f * d.slide[0], Y = y + f * d.slide[1]; return [[X, Y], [X + d.w, Y]]; }
  const a = (d.closed + f * (d.open - d.closed)) * RAD; return [[x, y], [x + d.w * Math.cos(a), y + d.w * Math.sin(a)]];
}
function toSegment(x, y, [[ax, ay], [bx, by]]) { const u = bx - ax, v = by - ay, t = clamp(((x - ax) * u + (y - ay) * v) / (u * u + v * v || 1), 0, 1); return Math.hypot(x - ax - t * u, y - ay - t * v); }
function inDoor(meta, x, y) {                        // each leaf blocks where it stands, with the walls' clearance; while it moves, all it sweeps
  for (const id in meta.doors || {}) { const d = meta.doors[id], f = doorF(meta, id);
    if (toSegment(x, y, leafAt(d, f)) < .19 || f !== doorWants(meta, id) && signed(d.foot, x, y) < .05) return true; }
  return false;
}
function poseDoors(st) {
  for (const id in st.doors) { const d = st.meta.doors[id], f = doorF(st.meta, id);
    let turn = 0, x = 0, y = 0;
    if (d.kind === 'slide') { x = f * d.slide[0]; y = f * d.slide[1]; }
    else { turn = (d.closed + f * (d.open - d.closed) - d.baked) * RAD; const [px, py] = d.pivot, c = Math.cos(turn), s = Math.sin(turn); x = px - c * px + s * py; y = py - s * px - c * py; }
    for (const m of st.doors[id]) { m.position.set(x, y, 0); m.rotation.z = turn; m.updateMatrixWorld(); }
  }
}
const blockedDoor = d => d.kind === 'swing' && d.open === d.closed;   // hover: same answer as a click
function toggleDoor(id) {
  const meta = cur.meta, d = meta.doors[id];
  if (blockedDoor(d)) { hint('Door blocked'); return; }
  const to = doorWants(meta, id) > .02 ? 0 : 1, set = (i, v) => { const k = doorKey(meta, i), f = doorF(meta, i), e = meta.doors[i];   // one standing part open shuts first
    doorState.set(k, { f, from: f, to: v, t0: performance.now(), ms: DOORTIME * Math.max(1, Math.abs((v - f) * (e.open - e.closed)) / 90) }); };   // a wider swing takes longer
  set(id, to);
  if (d.pair) { if (d.kind === 'swing') set(d.pair, to); else if (to) set(d.pair, 0); }   // double doors move together; a sliding door's partner gets out of its way
  for (const i in meta.doors) if (!to && meta.doors[i].behind?.includes(id) && doorWants(meta, i) > .02) set(i, 0);   // an appliance door shuts with the closet in front of it
  if (to) for (const b of d.behind || []) if (doorWants(meta, b) <= .02) set(b, 1);                                      // and the closet opens to let it out
  if (still) stepDoors(Infinity);
  redraw();
}
function stepDoors(t) {
  if (!doorsMoving()) return false;
  for (const q of doorState.values()) { if (q.f === q.to) continue; const x = clamp((t - q.t0) / q.ms, 0, 1); q.f = x >= 1 ? q.to : q.from + (q.to - q.from) * x * x * (3 - 2 * x); }
  for (const st of ready.values()) poseDoors(st);
  return true;
}

const config = await fetch('data/manifest.json').then(r => r.json());
if (config.schema !== 1) throw Error('Unsupported manifest version');
document.title = $('title').textContent = config.title;
const storeKey = 'housekit.' + config.schema + '.' + config.id;
let picks = {};
try {
  const saved = JSON.parse(localStorage.getItem(storeKey));
  if (saved && typeof saved === 'object' && !Array.isArray(saved)) picks = saved;
} catch {}
const S = {mode:config.mode, eye:config.eyes[0], measuring:false, people:false};
const ready = new Map(), keys = new Set();
const scene = new T.Scene(), canvas = $('view'), mouse = new T.Vector2(), ray = new T.Raycaster();
const renderer = new T.WebGLRenderer({canvas, antialias:true, alpha:true});
renderer.localClippingEnabled=true;
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
const sky = await new T.TextureLoader().loadAsync('data/daylight.webp');
sky.mapping = T.EquirectangularReflectionMapping;
const sun = new T.DirectionalLight(0xfff4df,2.3);
sun.position.copy(W(...config.sun));
scene.add(sun,new T.HemisphereLight(0xffffff,0xdfd5bc,1.6));
const people = config.figures ? markers(config.eyes) : null;
if (people) scene.add(people);
let floor, cur, cam, orbit, ticket=0, drag, tape=[], eye, scan, hot, dirty=false;
const hint = text => $('hint').textContent = text;
const format = m => config.units === 'ft' ? feet(m) : m.toFixed(2)+' m';
const redraw = () => { dirty = true; };
const pressed = (el,on) => el.setAttribute('aria-pressed',String(on));

function select(el, options, value, action) {
  el.replaceChildren(...options.map(o => {
    const b = document.createElement('button');
    b.textContent = o.label;
    b.dataset.v = o.id;
    pressed(b, o.id === value);
    b.onclick = () => {
      if (b.getAttribute('aria-pressed') === 'true') return;
      for (const child of el.children) pressed(child,child===b);
      action(o.id);
    };
    return b;
  }));
}
function sync() {
  const walk = S.mode==='walk';
  for (const b of $('mode').children) pressed(b,b.dataset.v===S.mode);
  for (const b of $('floor').children) pressed(b,b.dataset.v===floor.id);
  $('roof').hidden = S.mode!=='3d' || !!scan || !cur.meshes.some(m=>m.userData.layer==='cover');
  const covered = S.roof && !$('roof').hidden;
  pressed($('roof'),covered);
  for (const m of cur.meshes) {
    const layer=m.userData.layer;
    if (layer==='glass') {
      m.material.clippingPlanes=walk||covered?[]:[new T.Plane(new T.Vector3(0,-1,0),cur.elevation+cur.meta.cut)];
    }
    const full = walk || covered;
    m.visible = chosen(cur,m) && (layer==='cover'?covered:layer==='top'?full:layer==='cap'?!full:true);
  }
  $('people').hidden = !people || walk || !!scan;
  if (people) {
    people.visible = S.people && !walk && !scan;
    people.position.copy(W(...cur.meta.eye.slice(0,2),cur.elevation));
  }
  $('eyes').hidden = !walk || config.eyes.length<2;
  pressed($('people'),S.people);
  pressed($('measure'),S.measuring);
  $('choices').hidden = !!scan;
  $('forward').hidden = !walk;
  canvas.classList.toggle('walk',walk);
  scene.background = walk ? sky : null;
  cur.g.visible = !scan;
  if (walk && !walkable(cur.meta,eye.x,eye.y)) startWalk();
  redraw();
}
function options() {
  $('choices').replaceChildren();
  for (const [id,g] of Object.entries(cur.meta.options || {})) {
    const section = document.createElement('section'), label = document.createElement('h2');
    section.className='seg'; label.textContent=g.label;
    const group = document.createElement('div');
    group.setAttribute('role','group');
    group.setAttribute('aria-label',g.label);
    group.dataset.group=id;
    select(group,g.choices,choiceOf(cur.meta,id),choice => {
      picks[id]={choice};
      try { localStorage.setItem(storeKey,JSON.stringify(picks)); } catch {}
      sync();
    });
    section.append(label,group);
    $('choices').append(section);
  }
}
async function show(level, variant, focus) {
  const turn = ++ticket;
  window.READY=false;
  hint('Loading…');
  hover();
  try {
    const key = variant.key;
    const next = ready.get(key) || await loadState(key,level,config);
    ready.set(key,next);
    if (turn!==ticket) return;
    if (cur) scene.remove(cur.g);
    if (scan) scene.remove(scan);
    scan=null;
    floor=level;
    cur=next;
    scene.add(cur.g);
    Object.assign(S,{floor:floor.id,state:variant.id,measuring:false});
    const states=floor.states;
    select($('state'),states,S.state,id=>show(floor,states.find(s=>s.id===id),'state'));
    $('state').hidden=states.length===1;
    $('scan').hidden=!floor.scan;
    pressed($('scan'),false);
    options();
    poseDoors(cur);
    reset();
    if (focus) $(focus).querySelector('[aria-pressed=true]')?.focus({preventScroll:true});
    window.READY=true;
  } catch(e) {
    hint('Could not open this view. Check the staged files.');
    console.error(e);
  }
}

select($('floor'),config.floors,null,id=>{
  const level=config.floors.find(l=>l.id===id);
  show(level,level.states.find(s=>s.id===S.state) || level.states[0],'floor');
});
$('floor').hidden=config.floors.length===1;
for (const b of $('mode').children) b.onclick=()=>{ S.mode=b.dataset.v; reset(); };
select($('eyes'),config.eyes.map(h=>({id:h,label:format(h)})),S.eye,h=>{ S.eye=h; redraw(); });
$('people').onclick=()=>{ S.people=!S.people; sync(); };
$('roof').onclick=()=>{ S.roof=!S.roof; sync(); };
$('home').onclick=reset;
$('scan').onclick=async()=>{
  if (scan) { scene.remove(scan); scan=null; }
  else {
    const turn=ticket;
    const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
    const asset=await new GLTFLoader().loadAsync('data/'+floor.scan);
    if (ticket!==turn) return;
    scan=asset.scene;
    scan.position.y+=cur.elevation;
    scene.add(scan);
  }
  pressed($('scan'),!!scan);
  sync();
};

function startWalk() {
  const [x,y,yaw]=cur.meta.eye;
  eye={x,y,yaw:yaw*RAD,pitch:-.11};
}
function reset() {
  if (!cur) return;
  tape=[]; S.measuring=false; S.roof=false; keys.clear(); hover(); hint('');
  const [x,y,X,Y]=cur.meta.bounds, w=X-x, d=Y-y;
  const center=W((x+X)/2,(y+Y)/2,cur.elevation+cur.meta.cut*.34);
  const aspect=innerWidth/innerHeight, plan=S.mode==='plan', walk=S.mode==='walk';
  const size=Math.max((w+(plan?0:d*.26))/aspect,d+(plan?0:w*.2));
  const half=size*(innerWidth<640 ? .57 : .69);
  renderer.setSize(innerWidth,innerHeight,false);
  orbit?.dispose();
  cam=plan ? new T.OrthographicCamera(-half*aspect,half*aspect,half,-half,.01,500)
           : new T.PerspectiveCamera(walk?72:32,aspect,.025,500);
  orbit = new OrbitControls(cam,canvas);
  orbit.enabled=!walk;
  orbit.target.copy(center);
  orbit.maxPolarAngle=Math.PI*.485;
  if (walk) {
    startWalk();
    hint('Drag to look · Hold ↑ or use WASD to walk');
  } else {
    if (plan) {
      orbit.enableRotate=false;
      orbit.mouseButtons.LEFT=T.MOUSE.PAN;
      orbit.touches.ONE=T.TOUCH.PAN;
      cam.position.copy(center).add(new T.Vector3(0,30,.0001));
    } else {
      const dist=half/Math.tan(16*RAD);
      cam.position.copy(center).addScaledVector(new T.Vector3(.31,1.18,1).normalize(),dist);
    }
    orbit.update();
    orbit.addEventListener('change',redraw);
  }
  sync();
}
function walk(dt) {
  const down=k=>Number(keys.has(k));
  eye.yaw+=(down('ArrowRight')-down('ArrowLeft'))*dt*1.8;
  const speed=dt*1.55, along=down('KeyW')+down('ArrowUp')-down('KeyS')-down('ArrowDown');
  const right=down('KeyD')-down('KeyA'), s=Math.sin(eye.yaw), c=Math.cos(eye.yaw);
  const x=eye.x+speed*(along*s+right*c), y=eye.y+speed*(along*c-right*s);
  if (walkable(cur.meta,x,eye.y)) eye.x=x;
  if (walkable(cur.meta,eye.x,y)) eye.y=y;
  const cell=cur.meta.cf;
  let h=S.eye;
  if (cell) {
    const i=Math.round((eye.x-cell.x0)/cell.d),j=Math.round((eye.y-cell.y0)/cell.d);
    if (cell.z[i+j*cell.nx]) h=Math.min(h,cell.z[i+j*cell.nx]/100-.1);
  }
  cam.position.copy(W(eye.x,eye.y,cur.elevation+h));
  cam.rotation.set(eye.pitch,-eye.yaw,0,'YXZ');
}
addEventListener('resize',reset);
addEventListener('keydown',e=>{
  if (e.code==='Escape' && S.measuring) $('measure').click();
  if (S.mode==='walk' && /^(Key[WASD]|Arrow(Up|Down|Left|Right))$/.test(e.code)) {
    e.preventDefault(); keys.add(e.code); hint('');
  }
});
addEventListener('keyup',e=>keys.delete(e.code));
addEventListener('blur',()=>keys.clear());
$('forward').onpointerdown=e=>{
  e.target.setPointerCapture(e.pointerId);
  keys.add('KeyW'); hint('');
};
$('forward').onlostpointercapture=()=>keys.delete('KeyW');

function hit(e) {
  mouse.set(2*e.clientX/innerWidth-1,1-2*e.clientY/innerHeight);
  ray.setFromCamera(mouse,cam);
  return ray.intersectObjects(scan?[scan]:cur.meshes.filter(m=>m.visible && m.userData.layer!=='glass'),!!scan)[0];
}
function hover(e) {
  if (hot) hot.material.uniforms.hover.value=0;
  hot=null;
  const tip=$('hover');
  tip.hidden=true;
  if (e && !scan && !drag && !S.measuring && e.pointerType!=='touch') {
    const m=hit(e)?.object, id=m?.userData.door, opt=m?.userData.opt;
    if (id || opt) {
      hot=m; m.material.uniforms.hover.value=.33;
      tip.textContent=id ? (doorWants(cur.meta,id)>.02?'Close door':'Open door') :
        cur.meta.options[opt.split(':')[0]].label;
      tip.style.left=Math.min(innerWidth-135,e.clientX+14)+'px';
      tip.style.top=Math.min(innerHeight-52,e.clientY+14)+'px';
      tip.hidden=false;
    }
  }
  redraw();
}
canvas.addEventListener('pointerdown',e=>{
  if (!cur) return;
  drag={x:e.clientX,y:e.clientY,prevX:e.clientX,prevY:e.clientY};
  canvas.setPointerCapture(e.pointerId);
  hover();
});
canvas.addEventListener('pointermove',e=>{
  if (!cur) return;
  if (!drag) return hover(e);
  if (S.mode==='walk') {
    eye.yaw-=(e.clientX-drag.prevX)*.005;
    eye.pitch=clamp(eye.pitch+(e.clientY-drag.prevY)*.005,-1.46,1.46);
    drag.prevX=e.clientX; drag.prevY=e.clientY;
    redraw();
  }
});
canvas.addEventListener('pointerleave',()=>hover());
canvas.addEventListener('pointercancel',()=>{drag=null;});
canvas.addEventListener('pointerup',e=>{
  const start=drag;
  drag=null;
  if (!start || Math.hypot(e.clientX-start.x,e.clientY-start.y)>5) return;
  const target=hit(e);
  if (!target) return;
  if (S.measuring) {
    if (tape.length===1) {
      tape.push(axisSnap(tape[0],target.point));
      hint(format(tape[0].distanceTo(tape[1])));
    } else { tape=[target.point]; hint('Choose the end point'); }
    redraw();
  } else if (!scan && target.object.userData.door) toggleDoor(target.object.userData.door);
  else if (!scan && target.object.userData.opt) {
    const id=target.object.userData.opt.split(':')[0];
    $('choices').querySelector('[data-group="'+id+'"] button[aria-pressed=false]')?.focus();
  }
});
$('measure').onclick=()=>{
  S.measuring=!S.measuring; tape=[]; hover();
  hint(S.measuring?'Choose two points':'');
  sync();
};
function labels() {
  const root=$('labels');
  root.replaceChildren();
  function xy(p) {
    const v=p.clone().project(cam);
    return [(1+v.x)*innerWidth/2,(1-v.y)*innerHeight/2];
  }
  if (!scan && S.mode==='plan' && !S.measuring) for (const r of cur.meta.rooms) {
    const label=document.createElement('span'), [x,y]=xy(W(...r.at.slice(0,2),cur.elevation));
    label.textContent=r.name;
    Object.assign(label.style,{left:x+'px',top:y+'px'});
    root.append(label);
  }
  if (tape.length) {
    const [a,b]=tape.map(xy), [x,y]=b||a;
    root.innerHTML='<svg><line stroke="#124d43" stroke-width="3" x1="'+a[0]+'" y1="'+a[1]+'" x2="'+x+'" y2="'+y+'"/>'+
      [a,b].filter(Boolean).map(([i,j])=>'<circle r="5" fill="#174e45" stroke="white" cx="'+i+'" cy="'+j+'"/>').join('')+'</svg>';
  }
}

let last=0;
function frame(t) {
  requestAnimationFrame(frame);
  const dt=Math.min(.045,(t-last)/1000);
  last=t;
  if (!cur || !(stepDoors(t)||dirty||keys.size)) return;
  if (S.mode==='walk') {
    if (!doorsMoving() && inDoor(cur.meta,eye.x,eye.y)) startWalk();
    walk(dt);
  }
  renderer.render(scene,cam);
  labels();
  dirty=false;
}
if (location.hash==='#test') window.TEST={
  S,W,walkable,doorF,chosen,get cam(){return cam},get cur(){return cur},get eye(){return eye},get tape(){return tape}
};
requestAnimationFrame(frame);
await show(config.floors[0],config.floors[0].states[0]);
