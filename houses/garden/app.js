import * as T from 'three';
import { mannequin, surfaces } from './scene.js';

import { Line2 } from 'three/addons/lines/Line2.js';
import { LineGeometry } from 'three/addons/lines/LineGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';

// Plan coordinates (metres, x right and y up the drawing, z up) -> three.js (y up).
const W = (x, y, z = 0) => new T.Vector3(x, z, -y);
const $ = id => document.getElementById(id);
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const feet = m => { const h = Math.round(m / .0254 * 2) / 2, f = Math.floor(h / 12); return `${f}′${Math.floor(h - f * 12)}${h % 1 ? '½' : ''}″`; };
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), RAD = Math.PI / 180;
const config = await fetch('data/manifest.json').then(r => {
  if (!r.ok) throw Error('Missing manifest');
  return r.json();
}).catch(e => { fail('Could not load project settings.'); throw e; });
if (config.schema !== 1) { fail('Unsupported project format.'); throw Error('Unsupported manifest'); }
document.title = config.title;
const imperial = config.units === 'imperial';
const format = m => imperial ? feet(m) : m.toFixed(2) + ' m';
const prefix = 'housekit.' + config.schema + '.' + config.id;
const floors = new Map(config.floors.map(f => [f.id, f])), initial = config.floors[0];
const site = config.outside, OUT = '@outside', SCAN = '@scan';
const HEIGHT = Object.fromEntries(config.floors.map(f => [f.id, f.elevation]));
HEIGHT[OUT] = HEIGHT[site.floor];
const RISE = 3 + Math.max(...Object.values(HEIGHT)) - Math.min(...Object.values(HEIGHT)), SWEEP = 800;
const SUN = new T.Vector3(...config.sun).normalize();
if (config.solarTime != null) {
  const minutes = Math.round(config.solarTime*60) % 1440;
  $('beams').title = 'Solar time ' + Math.floor(minutes/60) + ':' + String(minutes%60).padStart(2,'0');
}
const S = { floor: initial.id, state: initial.states[0].id, mode: config.mode, people: config.figures, height: null, measuring: false, tape: 'across' };
const level = () => floors.get(S.floor === OUT ? site.floor : S.floor);
const scanOn = () => S.state === SCAN;
const variant = f => f.states.find(s => s.id === S.state) || f.states[0];
const keyNow = () => variant(level()).key;
function buttons(id, list) {
  $(id).replaceChildren(...list.map(({id, label}) => {
    const b = document.createElement('button'); b.dataset.v = id; b.textContent = label; return b;
  }));
  $(id).hidden = list.length < 2;
}
buttons('floor', site.enabled ? [...config.floors, {id: OUT, label: site.label}] : config.floors);
function versions() {
  const f = level(), options = [...f.states];
  if (S.floor !== OUT && f.scan && config.files[f.scan]) options.push({id: SCAN, label: 'Scan'});
  if (!options.some(o => o.id === S.state)) S.state = f.states[0].id;
  buttons('state', options);
}
versions();

const canvas = $('view'), fade = $('fade');
let gl;
try { gl = new T.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); } catch (e) { fail('This page needs a browser with 3D graphics turned on.'); throw e; }
const DPR = Math.min(devicePixelRatio, 2), PHONE = Math.min(innerWidth, innerHeight) < 600;
let ratio = DPR, moveRatio = DPR;                    // sharp when still, lower while moving if frames are slow
gl.setPixelRatio(ratio);
gl.outputColorSpace = T.LinearSRGBColorSpace;        // the shaders below write display colours themselves
T.ColorManagement.enabled = false;
gl.localClippingEnabled = true;
const ANISO = Math.min(16, gl.capabilities.getMaxAnisotropy()), MAXTEX = gl.capabilities.maxTextureSize;
// desktop: draw into a half-float target and finish it there (see "post" below); phones and old hardware draw straight to the canvas
const HDR = !PHONE && MAXTEX >= 4096 && !!gl.extensions.has('EXT_color_buffer_float') && !/nopost/.test(location.hash + location.search);
const scene = new T.Scene(), cam = new T.PerspectiveCamera(35, 1, .05, 400);
let dirty = true;
const redraw = () => { dirty = true; };

// ---------------------------------------------------------------- shaders
const dataTex = (px, w, h, o) => { const t = new T.DataTexture(px, w, h); Object.assign(t, o); t.needsUpdate = true; return t; };
const white = dataTex(new Uint8Array([255, 255, 255, 255]), 1, 1), none = dataTex(new Uint8Array(4), 1, 1);
const vec4s = n => Array.from({ length: n }, () => new T.Vector4());
const U = {                                          // shared by every material
  hovered: { value: 0 },                              // hover: interactive meshes get their own below
  exposure: { value: 1 }, wb: { value: new T.Vector3(1, 1, 1) }, capture: { value: 0 }, post: { value: 0 }, sunDir: { value: SUN }, groundZ: { value: -1 }, bright: { value: 0 },
  bounce: { value: none }, bounceBox: { value: new T.Vector4() },
  daylight: { value: none },                       // shared log-radiance panorama
  envKind: { value: 0 },                             // 0 a plain room, 1 the captured rooms, 2 outdoors
  atlas: { value: none }, atlasSize: { value: new T.Vector2(1, 1) }, tile0: { value: 128 }, roomMap: { value: none }, mapBox: { value: new T.Vector4() },
  pMin: { value: vec4s(16) }, pMax: { value: vec4s(16) }, pPos: { value: vec4s(16) }, lamps: { value: vec4s(48) },
};
// ---- soft shadows of the things that move (figures, chosen furniture, opened doors)
const DSON = !PHONE && !/nodyn/.test(location.hash + location.search), DSN = 8, DSW = 6, DSTILE = 384;   // casters, wall edges each, pixels of one depth map
const sunOf = () => U.sunDir.value;                  // the one place the shadows get the sun's direction from (plan coordinates)
if (DSON) Object.assign(U, { dsMap: { value: white }, dsN: { value: 0 }, dsTurn: { value: 0 }, dsM: { value: Array.from({ length: DSN }, () => new T.Matrix4()) }, dsU: { value: Array.from({ length: DSN }, () => new T.Matrix4()) },
  dsA: { value: vec4s(DSN) }, dsB: { value: vec4s(DSN) }, dsC: { value: vec4s(DSN) }, dsD: { value: vec4s(DSN) }, dsL: { value: vec4s(DSN) }, dsW: { value: vec4s(DSN * DSW) } });
const DYN = `
  #ifdef DYN
  uniform sampler2D dsMap; uniform int dsN, dsSelf; uniform float dsTurn; uniform mat4 dsM[${DSN}], dsU[${DSN}]; uniform vec4 dsA[${DSN}], dsB[${DSN}], dsC[${DSN}], dsD[${DSN}], dsL[${DSN}], dsW[${DSN * DSW}];
  float dsAt(int tile, vec2 uv){ return texelFetch(dsMap,ivec2(tile%4,tile/4)*${DSTILE}+ivec2(clamp(uv,0.,.9999)*${DSTILE}.),0).x; }
  float dsTest(int tile, vec2 uv, float z){ vec2 q=uv*${DSTILE}.-.5, f=fract(q), b=(floor(q)+.5)/${DSTILE}., d=vec2(1./${DSTILE}.,0.);   // four texels, blended
    return mix(mix(step(dsAt(tile,b),z),step(dsAt(tile,b+d.xy),z),f.x),mix(step(dsAt(tile,b+d.yx),z),step(dsAt(tile,b+d.xx),z),f.x),f.y); }
  vec2 dsDisc(int i, int n, float a){ float r=sqrt((float(i)+.5)/float(n)), t=float(i)*2.3999632+a; return r*vec2(cos(t),sin(t)); }
  bool dsWalled(int c, vec2 a, vec2 b){                  // a wall between the point and the thing: no shadow goes through it
    for(int k=0;k<${DSW};k++){ vec4 w=dsW[c*${DSW}+k]; if(w.xy==w.zw) break; vec2 r=b-a, e=w.zw-w.xy, o=w.xy-a; float den=r.x*e.y-r.y*e.x; if(abs(den)<1e-6) continue;
      float t=(o.x*e.y-o.y*e.x)/den, u=(o.x*r.y-o.y*r.x)/den; if(t>0. && t<1. && u>0. && u<1.) return true; }
    return false; }
  // what is left of the baked light: the part that came from the thing's side is dimmed by its soft shadow, and all of it a little where it touches
  float dsShade(vec3 p, vec3 n, float le){
    float keep=1., spin=6.2831853*fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))+dsTurn);
    for(int c=0;c<${DSN};c++){ if(c>=dsN) break; if(c+1==dsSelf) continue; vec4 A=dsA[c], B=dsB[c], L=dsL[c];
      float nl=dot(n,L.xyz), share=0., touch=0.;
      vec3 q=(dsM[c]*vec4(p+n*.005,1.)).xyz;
      if(B.x>0. && nl>.04 && q==clamp(q,0.,1.)){
        float z=q.z*A.z, lit=B.z>.5?smoothstep(1.0,1.6,le):smoothstep(.45,.95,le/max(dsD[c].z,.02));   // already in a baked shadow: nothing more to take
        share=min(B.x*min(nl/max(L.z,.3),1.2)*1.3,.85)*lit;
        if(share>.004){
          float bias=(.008+.012*(1.-nl))/A.z, search=clamp(A.w*z,.012,B.w), zb=0., hits=0.;
          for(int i=0;i<12;i++){ float d=dsAt(c*2,q.xy+dsDisc(i,12,spin)*search/A.xy); if(d<q.z-bias){ zb+=d; hits+=1.; } }
          if(hits>0.){ float sep=(q.z-zb/hits)*A.z, r=clamp(A.w*sep,1.3*max(A.x,A.y)/${DSTILE}.,B.w), dark=0.;
            for(int i=0;i<16;i++) dark+=dsTest(c*2,q.xy+dsDisc(i,16,spin+1.7)*r/A.xy,q.z-bias);
            share*=dark/16.*(1.-smoothstep(B.y*.6,B.y,sep)); }
          else share=0.;
        }
      }
      if(n.z>.5){ vec3 g=(dsU[c]*vec4(p,1.)).xyz;           // seen from underneath: how close above the point the thing is
        if(g.xy==clamp(g.xy,0.,1.) && p.z<dsD[c].w){ vec2 size=dsD[c].xy; float near=0., wide=0.;
          for(int i=0;i<8;i++){ float d=dsAt(c*2+1,g.xy+dsDisc(i,8,spin)*.07/size), h=dsC[c].w+d*dsC[c].z-p.z; if(d<1. && h>-.015) near+=exp(-max(h,0.)/.09);
            d=dsAt(c*2+1,g.xy+dsDisc(i,8,spin+2.4)*.25/size); h=dsC[c].w+d*dsC[c].z-p.z; if(d<1. && h>-.015) wide+=exp(-max(h,0.)/.45); }
          touch=min((1.3*near+.75*wide)/8.,.78); } }
      if((share>.004 || touch>.004) && !dsWalled(c,p.xy+n.xy*.02,dsC[c].xy)) keep*=(1.-share*L.w)*(1.-touch*L.w);
    }
    return keep; }
  #endif`;

const COMMON = `
  #define PI 3.14159265
  uniform float exposure, post; uniform vec3 wb;
  // hover: a cool lift in display space, strongest at grazing angles. Leave gloss and coverage alone.
  uniform float hovered;
  vec3 hoverTint(vec3 c, float nv){
    float rim=1.-nv;
    return mix(c,post>.5?vec3(.15,.82,2.2):vec3(.48,.80,1.08),hovered*(.07+.30*rim*rim));
  }
  float lum(vec3 c){ return dot(c,vec3(.2126,.7152,.0722)); }
  float dither(){ return (fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))-.5)/255.; }
  // Filmic response fitted to the previous neutral midtones. Compress the gamut before
  // the shoulder so bright coloured surfaces approach white without clipping one channel early.
  vec3 film(vec3 x){
    x=mix(max(x,0.),vec3(max(lum(x),0.)),.22);
    vec3 y=1.078*x*x/(x*(x+.573)+.024);
    return pow(clamp(mix(vec3(lum(y)),y,1.40),0.,1.),vec3(1./2.2));
  }
  // Bring display colours (paper, wall sections, background) into the same space.
  vec3 fromDisplay(vec3 c){
    if(post<.5) return c;
    vec3 y=pow(clamp(c,0.,1.),vec3(2.2)), b=.2865*y, a=1.078-y;
    return (b+sqrt(b*b+.024*a*y))/a;
  }
  vec3 show(vec3 c){
    vec3 x=max(c*wb*exposure,0.);
    return post>.5?min(x,vec3(12.)):film(x)+dither();
  }
  vec3 eyeAt(){ return vec3(cameraPosition.x,-cameraPosition.z,cameraPosition.y); }   // plan coordinates
  vec2 oct(vec3 d){ vec2 p=d.xy/(abs(d.x)+abs(d.y)+abs(d.z)); if(d.z<0.) p=(1.-abs(p.yx))*vec2(p.x>=0.?1.:-1.,p.y>=0.?1.:-1.); return p*.5+.5; }`;
// the same equirectangular radiance and orientation as the bake. Direct sun is separate.
const SKY = `
  uniform vec3 sunDir; uniform float groundZ; uniform sampler2D daylight;
  float h21(vec2 p){ vec3 q=fract(vec3(p.xyx)*.1031); q+=dot(q,q.yzx+33.33); return fract((q.x+q.y)*q.z); }
  float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
  vec3 skyLight(vec3 d,float rough){
    vec2 uv=vec2(.5-atan(d.y,d.x)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/PI);
    vec3 s=textureLod(daylight,uv,log2(1.+155.*rough*rough)).rgb;
    return (exp2(8.*s)-1.)/16.;
  }`;
const ENV = `
  uniform sampler2D atlas, roomMap; uniform vec4 mapBox, pMin[16], pMax[16], pPos[16]; uniform vec2 atlasSize; uniform float tile0, envKind;
  vec3 tileAt(int i, float lv, vec2 uv){ float s=lv>3.5?16.:tile0/exp2(lv), x=tile0*(2.-exp2(1.-lv)); return textureLod(atlas,(vec2(x,float(i)*tile0)+1.+uv*(s-2.))/atlasSize,0.).rgb; }
  vec3 probeAt(int i, vec3 p, vec3 r, float rough){    // the captured room, projected onto its box
    vec3 lo=pMin[i].xyz, hi=pMax[i].xyz, q=clamp(p,lo+.001,hi-.001);
    vec3 rr=r+vec3(lessThan(abs(r),vec3(1e-4)))*2e-4, t=max((hi-q)/rr,(lo-q)/rr);
    vec3 d=normalize(q+r*min(min(t.x,t.y),t.z)-pPos[i].xyz); d=normalize(mix(d,r,rough*rough));
    float lv=rough<.25?clamp((rough-.05)/.2,0.,1.):rough<.5?1.+(rough-.25)/.25:rough<.8?2.+(rough-.5)/.3:3.+clamp((rough-.8)/.2,0.,1.);
    float l0=floor(lv); vec2 uv=oct(d); vec3 c=tileAt(i,l0,uv); return lv>l0?mix(c,tileAt(i,l0+1.,uv),lv-l0):c;
  }
  vec4 roomAt(vec3 p, vec3 n){ return texture2D(roomMap,(p.xy+n.xy*.07-mapBox.xy)*mapBox.zw); }   // r, g: nearest two rooms, b: blend
  vec3 plainRoom(vec3 r, float rough){
    vec3 c=mix(vec3(.13,.11,.09),vec3(.55,.56,.54),smoothstep(-.45,.75,r.z));
    c+=vec3(1.,.97,.9)*.9*pow(max(dot(r,normalize(vec3(.35,-.5,.8))),0.),mix(60.,4.,rough));
    c+=vec3(.85,.93,1.)*.6*pow(max(dot(r,normalize(vec3(-.75,.35,.45))),0.),mix(30.,3.,rough)); return c; }
  vec3 envAt(vec3 p, vec3 n, vec3 r, float rough){
    if(envKind>1.5) return skyLight(r,rough);   // outdoor reflection, including ground
    if(envKind>.5){ vec4 m=roomAt(p,n); if(m.a>.5){ int a=int(m.r*255.+.5), b=int(m.g*255.+.5);
        if(pMin[a].w>.5){ vec3 c=probeAt(a,p,r,rough); if(m.b>.004 && pMin[b].w>.5) c=mix(c,probeAt(b,p,r,rough),m.b); return c; } } }
    return plainRoom(r,rough);
  }`;

const ROOM = `
  attribute vec4 tint, vlit; attribute vec2 luv;
  varying vec2 vUv, vL; varying vec4 vT, vV; varying vec3 vN, vP;
  void main(){ vUv=uv; vL=luv; vT=tint; vV=vlit; vec3 nw=mat3(modelMatrix)*normal; vN=normalize(vec3(nw.x,-nw.z,nw.y)); vec4 w=modelMatrix*vec4(position,1.); vP=vec3(w.x,-w.z,w.y); gl_Position=projectionMatrix*viewMatrix*w; }`;
// begin lawn shading -------------------------------------------------------------------------------------------------
const TREES = site.trees;

const LAWNTONE = `
  float lawnWear(vec2 p){ float w=0., j=(vnoise(p*2.7)-.5)*.6;
    ${TREES.map(([x, y, r]) => `w=max(w,1.-smoothstep(.35,1.,length(p-vec2(${x.toFixed(2)},${y.toFixed(2)}))/${r.toFixed(2)}+j));`).join('\n    ')}
    return w; }
  vec3 lawnTone(vec2 p){
    float a=vnoise(p*.31+3.1)*.55+vnoise(p*.83+9.)*.45, dry=smoothstep(.52,.80,vnoise(p*.47+17.)*.6+vnoise(p*1.9)*.4);
    vec3 m=mix(vec3(.80,.86,.88),vec3(1.20,1.13,1.0),smoothstep(.2,.8,a));
    m*=mix(vec3(1),vec3(1.55,1.18,.72),dry*.55);
    return m*mix(vec3(1),vec3(1.0,.74,.62),lawnWear(p)); }`;
const LAWN = `
  uniform float lawnOn;
  ${LAWNTONE}
  vec3 lawnAlbedo(vec3 alb){
    // the same scan again, turned and at another size, swapped in by patches: no tile repeats
    vec2 u2=mat2(.8,.6,-.6,.8)*vUv*.79+vec2(.37,.11);
    alb=mix(alb,texture2D(map,u2).rgb*pow(vT.rgb,vec3(2.2)),smoothstep(.40,.60,vnoise(vP.xy*1.1+7.)));
    alb*=lawnTone(vP.xy);
    float near_=lawnOn*(1.-smoothstep(4.,12.,length(vP-eyeAt())));      // under the blades the soil is in their shade
    return alb*(1.-.22*near_); }
  vec3 lawnShine(vec3 lit, vec3 v){
    float into=max(dot(normalize(-v.xy+1e-5),normalize(sunDir.xy)),0.), low=1.-clamp(v.z,0.,1.);
    float away=max(dot(normalize(v.xy+1e-5),normalize(sunDir.xy)),0.);
    return lit*(vec3(.55,.62,.18)*pow(into,3.)*low*low+vec3(.10)*pow(away,4.)*low); }`;
// end lawn shading ---------------------------------------------------------------------------------------------------
const SURFACE = `
  uniform sampler2D directionMap; uniform float hasDirection;   // signed plan-space vector
  uniform sampler2D map, light, nmap; uniform float lmScale, nScale, capture; uniform vec4 lamps[48];
  uniform float relRough, sheen, coat; uniform vec2 triScale;   // how this texture is shaded (textures.json)
  varying vec2 vUv, vL; varying vec4 vT, vV; varying vec3 vN, vP;
  ${COMMON} ${SKY} ${ENV}
  #ifdef SHELL
  uniform sampler2D bounce; uniform vec4 bounceBox; uniform mat4 modelMatrix;

  #endif
  #ifdef LAWN
  ${LAWN}
  #endif
  ${DYN}
  #if defined(BOARDS) || defined(TIMBER) || defined(STONE) || defined(TILE)
  #define WEAR
  uniform sampler2D accessMap;
  uniform vec4 accessBox;
  #endif
  #if defined(BRUSHED) || (!defined(NMAP) && !defined(SHELL))
  #define CAN_BRUSH
  vec3 brush=vec3(0.);
  #endif
  vec3 ggx(vec3 n, vec3 v, vec3 l, float rough, vec3 F0){
    float nl=max(dot(n,l),0.); if(nl<=0.) return vec3(0); vec3 h=normalize(l+v); float nh=max(dot(n,h),0.), vh=max(dot(v,h),0.), a2=pow(max(rough*rough,.02),2.);
    float den=nh*nh*(a2-1.)+1.;
  #ifdef CAN_BRUSH
    // Stretch the lobe along the brush, narrowing it across the grain by the same factor.
    const float stretch2=1.6*1.6;
    float along=dot(h,brush), across=dot(h,cross(n,brush));
    den+=(stretch2-1.)*across*across+(1./stretch2-1.)*along*along;
  #endif
    float D=a2/(PI*den*den); vec3 F=F0+(1.-F0)*pow(1.-vh,5.); return F*min(D*.25/max(vh*vh,.1),14.)*nl;
  }
  void main(){

  #ifdef TRI
    // soft shapes: the texture is laid on from three sides by position, so curved cushions have no seams or smears
    vec3 gn=normalize(vN), tw=pow(abs(gn),vec3(4.)); tw/=tw.x+tw.y+tw.z; vec3 sg=vec3(gn.x<0.?-1.:1.,gn.y<0.?-1.:1.,gn.z<0.?-1.:1.);
    vec2 ux=vec2(vP.y*sg.x,vP.z)*triScale, uy=vec2(-vP.x*sg.y,vP.z)*triScale, uz=vec2(vP.x*sg.z,vP.y)*triScale;
    vec4 tx=texture2D(map,ux)*tw.x+texture2D(map,uy)*tw.y+texture2D(map,uz)*tw.z; float alpha=1.;
  #else
    vec4 tx=texture2D(map,vUv); float alpha=1.;
  #endif
  #ifdef CUTOUT
    alpha=clamp((tx.a-.5)/max(fwidth(tx.a),1e-4)+.5,0.,1.); if(alpha<.02) discard;
  #endif
    float g=floor(vT.a*255.+.5), metal=step(128.,g); g=(g-128.*metal)/127.;
  #ifdef EMITTER
    float facing=abs(dot(normalize(vN),normalize(eyeAt()-vP))); vec3 emit=vec3(1.,.925,.80)*(.62+1.15*facing*facing);
    gl_FragColor=vec4(capture>.5?emit*3.5:show(emit*(1.+1.3*facing*facing)),1.); return;
  #endif

    vec3 alb=tx.rgb*pow(vT.rgb,vec3(2.2));
  #ifdef LAWN
    alb=lawnAlbedo(alb);
  #endif
    vec3 e=vV.a>.5?vV.rgb:texture2D(light,vL).rgb; e*=e*lmScale;
    float rough=clamp((1.-g)*(1.-g)*.95+.045,.045,1.);
    vec3 ng=normalize(vN); if(!gl_FrontFacing) ng=-ng;
    // in open shade lift the diffuse exposure and adapt partway to the blue skylight.
  #ifdef SHELL
    float illumination=lum(e), shade=1.-smoothstep(.15,1.12,illumination);
    e=mix(e,vec3(illumination),.61*shade)*(1.+.96*shade);
    e*=mix(vec3(1.055,1.,.93),vec3(.91,1.,1.105),shade);
    if(shade>.02 && abs(ng.z)<.3){
      vec2 uv=(vP.xy+ng.xy*.95-bounceBox.xy)*bounceBox.zw;
      vec4 ground=textureLod(bounce,uv,3.);
      float h=vP.z-modelMatrix[3].y-ground.a;
      e+=ground.rgb*(.065*shade*(1.-smoothstep(.05,1.65,abs(h))));
    }

  #endif
    vec3 v=normalize(eyeAt()-vP), n=ng; float nd=1.;
    vec4 room=roomAt(vP,ng); int ri=int(room.r*255.+.5); bool inRoom=envKind>.5 && envKind<1.5 && room.a>.5;
  #ifdef DYN
    if(dsN>0 && capture<.5) e*=dsShade(vP,ng,lum(e));
  #endif
  #ifdef NMAP
  #ifdef TRI
    vec4 ax=texture2D(nmap,ux), ay=texture2D(nmap,uy), az=texture2D(nmap,uz);
    rough=clamp(rough+dot(vec3(ax.b,ay.b,az.b),tw)-relRough,.045,1.);
    vec2 dx=(ax.rg*2.-1.)*nScale, dy=(ay.rg*2.-1.)*nScale, dz=(az.rg*2.-1.)*nScale;
    vec3 bend=vec3(0,sg.x*dx.x,dx.y)*tw.x+vec3(-sg.y*dy.x,0,dy.y)*tw.y+vec3(sg.z*dz.x,dz.y,0)*tw.z;
    n=normalize(ng+(bend-ng*dot(bend,ng))*(gl_FrontFacing?1.:-1.));
  #else
    vec4 nr=texture2D(nmap,vUv);
  #ifdef REL
    rough=clamp(rough+nr.b-relRough,.045,1.);                // the material's gloss, the texture's variation
  #else
    rough=clamp(nr.b,.045,1.);
  #endif
    vec2 xy=(nr.rg*2.-1.)*nScale; vec3 tn=vec3(xy,sqrt(max(1.-dot(xy,xy),.04)));
  #ifdef PAINT
    // A second, larger roller stipple under the fine orange peel.
    vec2 roller=texture2D(nmap,vUv*.237+vec2(.35,.19)).rg*2.-1.;
  #endif
    vec3 dp1=dFdx(vP), dp2=dFdy(vP); vec2 du1=dFdx(vUv), du2=dFdy(vUv);   // tangent frame from the screen derivatives
    vec3 p2=cross(dp2,ng), p1=cross(ng,dp1), tu=p2*du1.x+p1*du2.x, tv=p2*du1.y+p1*du2.y;
    tu*=inversesqrt(max(dot(tu,tu),1e-24)); tv*=inversesqrt(max(dot(tv,tv),1e-24));
    n=normalize(tu*tn.x+tv*tn.y+ng*tn.z);
  #endif
  #endif
    float coatRough=.16, coatWeight=coat;
  #if defined(WEAR) || defined(PAINT)
    // Two scales on a skew projection in plan metres keep broad changes continuous across seams.
    vec2 p=vP.xy+vP.z*vec2(.71,-.87);
    float broad=vnoise(p*1.65)-.5, mottle=vnoise(mat2(5.3,4.1,-4.1,5.3)*p+8.2)-.5;
    float finish=broad+.65*mottle;
  #ifdef PAINT
    rough+=.12*finish;
  #else
    // Fixed mips soften the walk boundary over about 30 cm, independent of distance.
    float access=textureLod(accessMap,(vP.xy-accessBox.xy)*accessBox.zw,2.35).a;
    float wear=0.;
    float tone=.066*broad-.024*mottle;
  #if defined(BOARDS) || defined(TILE)
    // Short, faint scuffs in the open parts of the floor, strongest along a run.
    vec2 run=(mat2(.96,.28,-.28,.96)*p)*vec2(38.,8.);
    float scuff=smoothstep(.59,.85,vnoise(run))*(1.-smoothstep(.3,.9,length(fwidth(run))));
    float path=access*step(.97,ng.z)*(1.-smoothstep(.09,.28,abs(vP.z)));
    wear=path*(.018+.085*scuff);
    tone+=.021*path*scuff;
    float grain=clamp(nr.b-.32,-.08,.12);
  #ifdef TILE
    finish*=.55;
    wear*=.55;
    tone*=.5;
  #endif
  #else
    // The soft fringe outside walking space reaches the front edge of a top.
    float edge=smoothstep(.02,.24,access)*smoothstep(.90,.99,ng.z)*step(.4,vP.z);
    wear=edge*(.035+.075*vnoise(p*18.3)+.065*mottle);
    // Compare with a softer mip to separate pores and mineral flecks from the base colour.
    float detail=lum(texture2D(map,vUv,2.5).rgb)-lum(tx.rgb);
  #ifdef STONE
    float grain=-clamp(detail,-.09,.14);
    tone+=.55*grain;
    rough+=.022+.45*grain;
    coatWeight*=1.-1.6*grain;
  #else
    float grain=clamp(detail,-.09,.09);
    rough+=.38*grain;
    tone-=.21*grain;
  #endif
  #endif
    rough+=.16*finish+wear;
    alb*=1.+tone;
    coatRough=clamp(.18+.14*finish+wear+.48*grain,.11,.36);
    coatWeight*=clamp(1.-2.8*wear-.36*finish,.55,1.15);
  #endif
    rough=clamp(rough,.06,1.);
  #endif
  #ifdef BRUSHED
    // Brush lines in this map follow v. Project onto the perturbed tangent plane.
    vec3 axis=tv-n*dot(tv,n);
    brush=axis*inversesqrt(max(dot(axis,axis),1e-24));
  #elif defined(CAN_BRUSH)
    // Satin fittings without a texture have an axial finish. Leave bright chrome alone.
    if(metal>.5 && g>.53 && g<.66 && vT.b>.55){
      vec3 axis=vec3(0,0,1)-n*n.z;
      brush=axis*inversesqrt(max(dot(axis,axis),.08));
    }
  #endif
    // diffuse change relative to the flat receiver. Flat normals reproduce the original irradiance.
    vec3 dominant=ng; float strength=0.;
    if(hasDirection>.5 && vV.a<.5){
      vec2 at=vL+.25/vec2(textureSize(directionMap,0));
      vec3 m=(texture2D(directionMap,at).rgb*255.-128.)/127.;
      float magnitude=length(m); strength=min(magnitude,1.);
      if(strength>.02) dominant=m/magnitude;
    #ifdef PAINT
      float rake=strength*(1.-smoothstep(.3,.95,dot(ng,dominant)));
      vec3 relief=tu*roller.x+tv*roller.y;
      n=normalize(ng+(n-ng)*(.72+1.35*rake)+relief*(.45*rake));
      alb*=1.+.048*finish*rake;
    #endif
      float gain=strength/max(dot(ng,dominant),.38);
      nd=clamp(1.+dot(n-ng,dominant)*gain,.50,1.55);
    }
  #ifdef NMAP
    else {  // previous atlases and vertex-lit detail
      vec3 to=envKind>1.5?sunDir:inRoom?normalize(vec3(pPos[ri].xy,pMax[ri].z)-vP):normalize(vec3(.35,.25,.9)), L=normalize(to+ng*.55);
      nd=clamp(1.+(dot(n,L)-dot(ng,L))/max(dot(ng,L),.35)*.9,.62,1.32);
    }
  #endif
  #ifndef SHELL
    // The bake stores total irradiance. Isolate intense light concentrated along the
    // solar direction, after moving shadows, without lifting diffuse window light.
    float direct=smoothstep(.72,1.32,lum(e))*smoothstep(.64,.88,strength*dot(dominant,sunDir));
    if(capture<.5 && dot(ng,sunDir)>.15) e*=1.+direct*3.35;
  #endif
    vec3 nx=dFdx(n), ny=dFdy(n); rough=pow(clamp(pow(rough,4.)+min(dot(nx,nx)+dot(ny,ny),.18),0.,1.),.25);   // thin chrome doesn't sparkle
    float nv=clamp(dot(n,v),1e-3,1.);
    vec3 F0=mix(vec3(sheen>0.?.022:.04),alb,metal);          // cloth barely mirrors
    vec4 k=rough*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04); float a004=min(k.x*k.x,exp2(-9.28*nv))*k.x+k.y; vec2 AB=vec2(-1.04,1.04)*a004+k.zw;
    vec3 Fr=F0*AB.x+AB.y*(1.-.6*rough*(1.-metal));
    Fr*=1.+F0*(1./max(AB.x+AB.y,.3)-1.);                   // give back what a rough surface loses between its own facets
    vec3 R=reflect(-v,n); R=normalize(R+ng*max(-dot(R,ng),0.)*2.);
    float occ=clamp(lum(e)*2.2+.06,0.,1.);                  // dark corners reflect less
    vec3 reflection=envAt(vP,ng,R,rough);
  #ifdef CAN_BRUSH
    if(dot(brush,brush)>.0001){
      vec3 spread=brush*min(1.55*rough*rough,.32);
      reflection=.5*reflection+.25*(envAt(vP,ng,normalize(R+spread),rough)+envAt(vP,ng,normalize(R-spread),rough));
    }
  #endif
    vec3 spec=reflection*Fr*occ;
    if(inRoom && rough<.85 && capture<.5){                  // highlights of this room's lamps
      int s=int(pMax[ri].w+.5), c=int(pPos[ri].w+.5); vec3 sum=vec3(0);
      for(int i=0;i<8;i++){ if(i>=c) break; vec4 Lp=lamps[s+i]; vec3 l=Lp.xyz-vP; float d2=max(dot(l,l),.12); sum+=ggx(n,v,normalize(l),max(rough,.11),F0)*Lp.w/d2; }
      spec+=sum*vec3(1.,.93,.82)*occ;
    }
    // broad reflected lobe for the measured incident light. Keep sharp lamp and sun glints separate.
    if(strength>.10 && rough<.75 && capture<.5){
      float weight=strength*strength*(1.-smoothstep(.48,.75,rough));
      spec+=ggx(n,v,dominant,max(rough,.38),F0)*e*weight*(envKind>1.5?.32:.72);
    }
    if(envKind>1.5) spec+=ggx(n,v,sunDir,max(rough,.12),F0)*clamp((lum(e)-.8)*1.4,0.,1.)*vec3(1.,.92,.78)*2.15;
    vec3 c=alb*e*nd*mix(1.-lum(Fr),.06,metal)+spec;
    if(sheen>0.){ float rim=sheen*pow(1.-nv,3.); c=c*(1.-rim*.35)+(alb*1.3+.035)*e*nd*rim*1.5; }   // fibres standing off woven cloth catch the light at a slant
    if(coat>0.){                                            // clear lacquer: its own smooth, untinted reflection over the colour
      vec3 nc=normalize(mix(ng,n,.2)); float cv=clamp(dot(nc,v),1e-3,1.), Fc=(.04+.96*pow(1.-cv,5.))*coatWeight;
      vec3 Rc=reflect(-v,nc), top=envAt(vP,ng,normalize(Rc+ng*max(-dot(Rc,ng),0.)*2.),coatRough)*occ;
      if(inRoom && capture<.5){ int s=int(pMax[ri].w+.5), m=int(pPos[ri].w+.5); for(int i=0;i<8;i++){ if(i>=m) break; vec4 Lp=lamps[s+i]; vec3 l=Lp.xyz-vP;
          top+=ggx(nc,v,normalize(l),max(.17,coatRough),vec3(1.))*Lp.w/max(dot(l,l),.12)*vec3(1.,.93,.82)*occ; } }
      c=c*(1.-Fc)+top*Fc;
    }
  #ifdef LAWN
    c+=lawnShine(alb*e,normalize(eyeAt()-vP));
  #endif

  #ifdef CUTOUT
    c=alb*max(e,vec3(.22))*(gl_FrontFacing?1.:.8)+alb*vec3(.95,1.,.45)*.16*(lum(e)+.3);   // a little light through the leaf
  #endif
  #ifdef LEADED
    alpha=max(tx.a,.14+Fr.x*2.5);
  #endif
    #if !defined(CUTOUT) && !defined(LEADED)
    alpha=1.-post*.5*clamp((.62-rough)/.45,0.,1.)*(1.-metal);   // post: how glossy, for screen-space reflections
  #endif
    gl_FragColor=capture>.5?vec4(min(c,vec3(8.)),1.):vec4(hoverTint(show(c),nv),alpha);
  }`;
// Select only the finishes that need the extra shading. Exterior materials share some of these maps.
const finishType = { boards: 'BOARDS', tile: 'TILE', wood: 'TIMBER', stone: 'STONE', plaster: 'PAINT', brushed: 'BRUSHED', brush:'BRUSHED', lime:'PAINT', veneer:'TIMBER', mineral:'STONE', brickwork:'TILE' };

const roomMat = (map, light, scale, nm, kind, own, shell) => new T.ShaderMaterial({
  uniforms: { directionMap: { value: light.direction || none }, hasDirection: { value: light.direction ? 1 : 0 },  // per-state atlas
    ...U, ...own, dsSelf: { value: 0 }, map: { value: map }, light: { value: light }, lmScale: { value: scale }, nmap: { value: nm?.tex || none }, nScale: { value: nm?.scale ?? 1 },
    relRough: { value: nm?.rel ?? 0 }, sheen: { value: nm?.sheen ?? 0 }, coat: { value: nm?.coat ?? 0 }, triScale: { value: new T.Vector2(...(nm?.tri || [1, 1]).map(v => 1 / v)) } },
  defines: { ...(!shell && nm?.finish && { [nm.finish]: 1 }), ...(nm && { NMAP: 1 }), ...(nm?.rel !== undefined && { REL: 1 }), ...(nm?.tri && { TRI: 1 }), ...(kind === 'cutout' && { CUTOUT: 1 }), ...(kind === 'leaded' && { LEADED: 1 }), ...(shell && { SHELL: 1 }), ...(DSON && { DYN: 1 }) },   // dsSelf, DYN
  vertexShader: ROOM, fragmentShader: SURFACE, side: kind === 'cutout' ? T.DoubleSide : T.FrontSide, alphaToCoverage: kind === 'cutout', transparent: kind === 'leaded',
});
// Cut wall faces reuse the exported cap geometry.
const flatMat = new T.ShaderMaterial({
  uniforms: { hovered: U.hovered, post: U.post },
  vertexShader: ROOM,
  fragmentShader: `varying vec4 vT; varying vec3 vN; ${COMMON} void main(){ gl_FragColor=vec4(hoverTint(fromDisplay(vT.rgb*(.90+.10*dot(vN,normalize(vec3(.5,-.3,.8))))),0.),1.); }`
});

const glassMat = own => new T.ShaderMaterial({ // clear, a Fresnel reflection, green where you look into the edge
  transparent: true, depthWrite: false, side: T.DoubleSide, uniforms: { ...U, ...own }, blending: T.CustomBlending, blendSrc: T.OneFactor, blendDst: T.OneMinusSrcAlphaFactor,
  vertexShader: `attribute float edge; varying vec3 vN, vP; varying float vE; void main(){ vE=edge; vec3 nw=mat3(modelMatrix)*normal; vN=normalize(vec3(nw.x,-nw.z,nw.y)); vec4 w=modelMatrix*vec4(position,1.); vP=vec3(w.x,-w.z,w.y); gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `varying vec3 vN, vP; varying float vE; ${COMMON} ${SKY} ${ENV}

    void main(){

      vec3 v=normalize(eyeAt()-vP), n=normalize(vN); if(dot(n,v)<0.) n=-n; float F=.04+.96*pow(1.-max(dot(n,v),0.),5.); F=2.*F/(1.+F);
      vec3 r=min(show(envAt(vP,n,reflect(-v,n),.05)),vec3(1.35));
      if(vE>.5) gl_FragColor=vec4(vec3(.105,.160,.138)+r*.05+dither(),.32);
      else gl_FragColor=vec4(r*F*.8+vec3(.002,.007,.005)+dither(),.02+F*.55);
      gl_FragColor.rgb+=hovered*vec3(.016,.041,.064); }` });
const FIGURE = `
  uniform float capture; varying vec4 vT; varying vec3 vN, vP;
  ${COMMON} ${SKY} ${ENV}

  void main(){
    vec3 n=normalize(vN), v=normalize(eyeAt()-vP), a=pow(vT.rgb,vec3(2.2)); float ao=vT.a, nv=clamp(dot(n,v),0.,1.);
    vec3 amb=mix(vec3(.24,.21,.19),vec3(.62,.63,.65),n.z*.5+.5), kd=normalize(vec3(.45,-.5,.75)), kc=vec3(.34,.32,.29);
    if(envKind>1.5){ amb=mix(vec3(.22,.24,.16),vec3(.66,.78,.98),n.z*.5+.5); kd=sunDir; kc=vec3(1.8,1.66,1.4); }
    else if(envKind>.5){ vec4 m=roomAt(vP,vec3(0)); int i=int(m.r*255.+.5);       // lit by the room it stands in
      if(m.a>.5 && pMin[i].w>.5){ amb=tileAt(i,4.,oct(n))*1.05; kc=tileAt(i,4.,oct(vec3(0,0,1)))*.42; kd=normalize(vec3(pPos[i].xy,pMax[i].z)-vP+vec3(.25,-.2,.3)); } }

    vec3 c=a*(amb*mix(.35,1.,ao)+kc*max(dot(n,kd),0.)*mix(.55,1.,ao));
    float rim=pow(1.-nv,3.)*ao;

    c+=(amb+kc)*rim*.035;
    gl_FragColor=vec4(capture>.5?c:hoverTint(show(c),nv),1.);
  }`;
const figMat = () => new T.ShaderMaterial({
  uniforms: { ...U, hovered: { value: 0 } }, fragmentShader: FIGURE,
  vertexShader: `attribute vec4 tint; varying vec4 vT; varying vec3 vN, vP; void main(){ vT=tint; vec3 m=mat3(modelMatrix)*normal; vN=vec3(m.x,-m.z,m.y); vec4 w=modelMatrix*vec4(position,1.); vP=vec3(w.x,-w.z,w.y); gl_Position=projectionMatrix*viewMatrix*w; }`,
});
const scanMat = new T.MeshBasicMaterial({ vertexColors: true, clippingPlanes: [new T.Plane(new T.Vector3(0, -1, 0), 0)] });   // scan colours are already display colours, front faces only so near walls drop away

// full screen triangle whose shader gets the plan direction each pixel looks along
const VRAY = `varying vec3 vD; void main(){ vec3 v=vec3((position.xy+vec2(projectionMatrix[2][0],projectionMatrix[2][1]))/vec2(projectionMatrix[0][0],projectionMatrix[1][1]),-1.); vec3 w=transpose(mat3(viewMatrix))*v; vD=vec3(w.x,-w.z,w.y); gl_Position=vec4(position.xy,1.,1.); }`;
const tri = new T.BufferGeometry(); tri.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const screenMesh = mat => { const m = new T.Mesh(tri, mat); m.frustumCulled = false; m.renderOrder = -10; return m; };
const skyMat = new T.ShaderMaterial({
  depthTest: false, depthWrite: false, uniforms: { ...U, backdrop: { value: 0 }, center: { value: new T.Vector2() }, bgTop: { value: new T.Vector3() }, bgLow: { value: new T.Vector3() } }, vertexShader: VRAY,
  fragmentShader: `uniform float capture, backdrop, bright; uniform vec2 center; uniform vec3 bgTop, bgLow; varying vec3 vD; ${COMMON} ${SKY}

    void main(){ vec3 d=normalize(vD);
      vec3 paper=mix(bgLow,bgTop,smoothstep(-.75,.15,d.z));
      if(backdrop>1.5){ gl_FragColor=vec4(fromDisplay(backdrop>1.5?bgLow:paper),1.); return; }

      // below the horizon project the meadow on grade. Fade into the page in high overhead views.
      vec3 ray=d; float overhead=0.;
      if(backdrop>.5 && d.z<0.){
        vec3 eye=eyeAt(); vec2 p=eye.xy-center+d.xy*max(1.,eye.z-groundZ)/(-d.z);
        ray=normalize(vec3(p,-2.6)); overhead=smoothstep(3.,12.,eye.z)*smoothstep(.03,.34,-d.z);
      }
      vec3 sky=skyLight(ray,overhead*.24)+vec3(15.,13.8,11.7)*smoothstep(.99991,.99996,dot(d,sunDir));
      if(capture>.5){ gl_FragColor=vec4(min(sky,vec3(8.)),1.); return; }
      vec3 c=show(sky*(1.+bright*2.));
      gl_FragColor=vec4(mix(c,fromDisplay(paper),overhead*.93),1.); }` });
const sky = screenMesh(skyMat); sky.visible = false; scene.add(sky);

// ---------------------------------------------------------------- loading
const loads = new Map(), cache = new Map(); let waiting = 0;
function progress() {
  const l = $('load'); if (l.classList.contains('bad')) return;
  let got = 0, all = 0; for (const q of loads.values()) { got += q.got; all += q.size; }
  l.classList.toggle('off', !(waiting && all)); if (all) l.querySelector('b').style.width = Math.min(98, got / all * 100) + '%';
}
function fail(text) { const l = $('load'); l.className = 'bad'; l.firstElementChild.textContent = text; }
function unfail() { const l = $('load'); if (l.classList.contains('bad')) { l.className = 'off'; l.firstElementChild.textContent = 'Loading'; } }
const SIZE = config.files;
async function bytes(name) {                         // counts bytes as they arrive
  const res = await fetch('data/' + name); if (!res.ok) throw new Error(name + ' ' + res.status);
  const l = { got: 0, size: SIZE[name] || 3.4e6 }; loads.set(name, l); progress();
  try { const rd = res.body.getReader(), parts = [];
    for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); l.got += value.length; if (l.got > l.size) l.size = l.got * 1.05; progress(); }
    return new Blob(parts);
  } finally { loads.delete(name); progress(); }
}
const once = (k, f) => { if (!cache.has(k)) cache.set(k, f().catch(e => { cache.delete(k); throw e; })); return cache.get(k); };
const optional = async url => { try { const r = await fetch(url); return r.ok ? await r.json() : null; } catch { return null; } };   // files that may not be there yet
const unpack = (s, Type) => { if (s instanceof ArrayBuffer) return new Type(s); const a = atob(s), u = new Uint8Array(a.length); for (let i = 0; i < a.length; i++) u[i] = a.charCodeAt(i); return new Type(u.buffer); };

const texLoader = new T.TextureLoader();
// one shared sky. The optional direction atlas uses the lightmap's UV convention.
const loadDaylight = () => once('daylight', async () => {
  const t = await texLoader.loadAsync('data/daylight.webp'); t.flipY = false; t.wrapS = T.RepeatWrapping; U.daylight.value = t;
});
async function loadDirection(key) {
  try { const t = await texLoader.loadAsync(`data/${key}-dir.webp`); t.flipY = false; t.generateMipmaps = false; t.minFilter = T.LinearFilter; return t; }
  catch { return null; }
}
const texInfo = () => once('texinfo', async () => await optional('data/textures.json') || {});
async function loadTex(file, srgb) { const t = await texLoader.loadAsync(`data/${file}.webp`); t.wrapS = t.wrapT = T.RepeatWrapping; t.colorSpace = srgb ? T.SRGBColorSpace : T.NoColorSpace; t.anisotropy = ANISO; t.flipY = false; t.needsUpdate = true; return t; }
const cutKind = n => /^(leaf|needle)/.test(n) ? 'cutout' : n === 'leaded' ? 'leaded' : '';
const tile = name => once('tex' + name, async () => { try { const t = await loadTex('tex-' + name, true); return cutKind(name) === 'cutout' ? keepCoverage(t) : t; } catch (e) { console.warn('texture ' + name + ' missing'); return white; } });
const normalMap = name => once('nor' + name, async () => { const i = (await texInfo())[name]; if (!i?.n) return null; try { return { rel: 174/255, sheen: ['cloth','silk'].includes(name) ? .25 : 0, coat: name === 'boards' ? .24 : 0, ...i, finish: i.finish || finishType[name], tex: await loadTex(`tex-${name}-n`, false), scale: i.scale ?? 1 }; } catch { return null; } });
// Rasterize walking space at 16 pixels per metre. Its clearance puts the midpoint
// of the fade about 17 cm in front of furniture.
function accessTexture(meta, footprints = []) {
  const [x, y, x1, y1] = meta.bounds, ppm = 16, pad = .6;
  const c = document.createElement('canvas');
  c.width = Math.ceil((x1 - x + 2 * pad) * ppm); c.height = Math.ceil((y1 - y + 2 * pad) * ppm);
  const ctx = c.getContext('2d');
  ctx.fillStyle = 'white';
  function fill(polygon) {
    ctx.beginPath();
    for (const ring of polygon) {
      ring.forEach(([a, b], i) => ctx[i ? 'lineTo' : 'moveTo']((a - x + pad) * ppm, (b - y + pad) * ppm));
      ctx.closePath();
    }
    ctx.fill('evenodd');
  }
  for (const polygon of meta.walk) fill(polygon);
  // Movable tops have their own footprints, omitted from the permanent walk mask.
  ctx.globalCompositeOperation = 'destination-out'; ctx.lineWidth = .34 * ppm; ctx.lineJoin = 'round';
  for (const ring of footprints) { fill([ring]); ctx.stroke(); }
  const tex = new T.CanvasTexture(c); tex.flipY = false;
  return { accessMap: { value: tex }, accessBox: { value: new T.Vector4(x - pad, y - pad, ppm / c.width, ppm / c.height) } };
}
function keepCoverage(src) {                         // leaf cards: own mipmaps, so leaves don't thin out with distance
  let w = src.image.width, h = src.image.height; const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(src.image, 0, 0);
  let d = new Uint8Array(x.getImageData(0, 0, w, h).data.buffer); const solid = new Uint8Array(w * h); for (let i = 0; i < w * h; i++) solid[i] = d[i * 4 + 3] > 127;
  for (let pass = 0; pass < 10; pass++) {            // spread colour into the clear pixels so edges don't darken
    const next = solid.slice(); for (let y = 0; y < h; y++) for (let X = 0; X < w; X++) { const i = y * w + X; if (solid[i]) continue; let r = 0, g = 0, b = 0, n = 0; for (const j of [y * w + (X + 1) % w, y * w + (X + w - 1) % w, ((y + 1) % h) * w + X, ((y + h - 1) % h) * w + X]) if (solid[j]) { r += d[j * 4]; g += d[j * 4 + 1]; b += d[j * 4 + 2]; n++; } if (n) { d[i * 4] = r / n; d[i * 4 + 1] = g / n; d[i * 4 + 2] = b / n; next[i] = 1; } } solid.set(next);
  }
  const share = (a, k) => { let n = 0; for (let i = 3; i < a.length; i += 4) if (a[i] * k >= 127.5) n++; return n / (a.length / 4); }, want = share(d, 1), mips = [{ data: d, width: w, height: h }];
  while (w > 1 || h > 1) {
    const W2 = Math.max(1, w >> 1), H2 = Math.max(1, h >> 1), o = new Uint8Array(W2 * H2 * 4); for (let y = 0; y < H2; y++) for (let X = 0; X < W2; X++) for (let k = 0; k < 4; k++) o[(y * W2 + X) * 4 + k] = (d[(Math.min(h - 1, 2 * y) * w + Math.min(w - 1, 2 * X)) * 4 + k] + d[(Math.min(h - 1, 2 * y) * w + Math.min(w - 1, 2 * X + 1)) * 4 + k] + d[(Math.min(h - 1, 2 * y + 1) * w + Math.min(w - 1, 2 * X)) * 4 + k] + d[(Math.min(h - 1, 2 * y + 1) * w + Math.min(w - 1, 2 * X + 1)) * 4 + k] + 2) >> 2;
    let lo = 1, hi = 6; for (let i = 0; i < 9; i++) { const m = (lo + hi) / 2; if (share(o, m) < want) lo = m; else hi = m; }
    d = o; w = W2; h = H2; const s = o.slice(); for (let i = 3; i < s.length; i += 4) s[i] = Math.min(255, s[i] * hi); mips.push({ data: s, width: w, height: h });
  }
  const t = dataTex(mips[0].data, mips[0].width, mips[0].height, { mipmaps: mips, generateMipmaps: false, minFilter: T.LinearMipmapLinearFilter, magFilter: T.LinearFilter, wrapS: T.RepeatWrapping, wrapT: T.RepeatWrapping, colorSpace: T.SRGBColorSpace, anisotropy: ANISO }); src.dispose(); return t;
}

function inside(poly, x, y) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [a, b] = poly[i], [d, e] = poly[j]; if ((b > y) !== (e > y) && x < (d - a) * (y - b) / (e - b) + a) c = !c; } return c; }
function signed(poly, x, y) {                        // distance to the outline, negative inside
  let d = 1e9; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [a, b] = poly[j], [c, e] = poly[i], u = c - a, v = e - b, t = clamp(((x - a) * u + (y - b) * v) / (u * u + v * v || 1), 0, 1); d = Math.min(d, Math.hypot(x - a - t * u, y - b - t * v)); }
  return inside(poly, x, y) ? -d : d;
}
const walkable = (meta, x, y) => meta.walk.some(p => inside(p[0], x, y) && !p.slice(1).some(h => inside(h, x, y))) && !inFurniture(meta, x, y) && !inDoor(meta, x, y);
// meta.walk leaves the optional pieces out; the chosen ones block their footprint, with the same .17 m clearance as walls
const inFurniture = (meta, x, y) => Object.keys(meta.options || {}).some(g => (meta.optFoot?.[`${g}:${choiceOf(meta, g)}`] || []).some(p => signed(p, x, y) < .17));

const ready = new Map();                              // the states in the scene, by key
// data/<state>.pack.json: the .json's arrays as raw bytes behind a JSON header, gzipped, as one base64 string. Falls back to the .json.
const ARRAYS = ['p', 'nr', 'uv', 't', 'c', 'l', 'f'];
async function floorRows(key) {
  if (typeof DecompressionStream === 'function') try {
    const [z] = JSON.parse(await (await bytes(key + '.pack.json')).text());
    const buf = await new Response(new Blob([unpack(z, Uint8Array)]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    if (new TextDecoder().decode(new Uint8Array(buf, 0, 4)) !== 'PKB1') throw new Error(key + '.pack.json: not a pack');
    const n = new DataView(buf).getUint32(4, true), at = 8 + n, rows = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 8, n)));
    for (const r of rows.slice(1)) for (const k of ARRAYS) if (Array.isArray(r[k])) r[k] = buf.slice(at + r[k][0], at + r[k][0] + r[k][1]);
    return rows;
  } catch (e) { console.info('using ' + key + '.json:', e.message); }
  return JSON.parse(await (await bytes(key + '.json')).text());
}
const loadState = key => once(key, async () => {
  const [rows, light] = await Promise.all([floorRows(key), texLoader.loadAsync(`data/${key}-light.webp`), loadDaylight()]);  // sky
  light.flipY = false; light.generateMipmaps = false; light.minFilter = T.LinearFilter;
  const [meta, ...recs] = rows, g = new T.Group(), part = { upper: [], cap: [], next: [], cover: [], roof: [] };
  const dir = meta.directional ? loadDirection(key) : null;  // load alongside materials
  const floor = config.floors.find(f => f.states.some(s => s.key === key)).id, q = meta.q, Normals = Int16Array;
  g.rotation.x = -Math.PI / 2;
  const own = { exposure: { value: 1 }, wb: { value: new T.Vector3(1, 1, 1) }, envKind: { value: 0 } };
  const opts = [], doors = {};                         // meshes that belong to a choice of furniture; the meshes of each door
  meta.floorName = floor;
  const glass = glassMat(own), box = new T.Box3(), point = new T.Vector3();
  const names = [...new Set(recs.map(r => r.tex).filter(Boolean))], maps = new Map(await Promise.all(names.map(async n => [n, [await tile(n), await normalMap(n)]])));
  const access = new Map();
  function wearMap(nm, opt) {
    if (!['BOARDS', 'TIMBER', 'STONE', 'TILE'].includes(nm?.finish)) return own;
    const feet = meta.optFoot?.[opt];
    if (!access.has(feet)) access.set(feet, { ...own, ...accessTexture(meta, feet) });
    return access.get(feet);
  }
  light.direction = await dir;  // one texture per state
  const glow = [];
  for (const r of recs) {

    const b = new T.BufferGeometry(), at = (n, Type, s, a, norm) => b.setAttribute(n, new T.BufferAttribute(unpack(a, Type), s, norm));
    at('position', Int16Array, 3, r.p); at('normal', Normals, 3, r.nr, true); at('uv', Float32Array, 2, r.uv); at('luv', Uint16Array, 2, r.t, true); at('tint', Uint8Array, 4, r.c, true); at('vlit', Uint8Array, 4, r.l, true);
    b.setIndex(new T.BufferAttribute(unpack(r.f, Uint32Array), 1)); b.boundingSphere = new T.Sphere(new T.Vector3(), 1e6);
    const [map, nm] = maps.get(r.tex) || [white, null];

    for (const [role, partGeo] of surfaces(b, r, config.surfaces)) add(partGeo, role);
    function add(b, role) {
      if (role === 'grass' && !site.enabled) return;
      if (r.layer === 'base' && !r.door) {
        const p = b.attributes.position;
        if (site.enabled || !config.surfaces.grass) { b.computeBoundingBox(); box.union(b.boundingBox); }
        else for (const i of b.index.array) box.expandByPoint(point.fromBufferAttribute(p,i));
      }
      const shell = role === 'grass' || r.layer === 'cover';
      const mat = r.layer === 'glass' ? glass : r.layer === 'cap' ? flatMat : roomMat(map, light, meta.scale, nm, cutKind(r.tex), wearMap(nm, r.opt), shell);
      if (role === 'glow') { mat.defines.EMITTER = 1; readLights(b, q, r.layer, glow, r.opt); }
      const m = new T.Mesh(b, mat); m.scale.setScalar(q); m.frustumCulled = false;
      m.userData.layer = r.layer;
      if (role === 'grass') { m.userData.bounce = true; lawnMesh(m); }
      if (r.opt || r.door && meta.doors?.[r.door]) {
        // Keep section and lighting shared, but allow individual pieces to light up.
        if (mat === glass) m.material = glassMat(own);
        if (mat === flatMat) { m.material = flatMat.clone(); m.material.uniforms.post = U.post; }
        m.material.uniforms.hovered = { value: 0 };
      }
      if (r.opt) { m.userData.opt = r.opt; m.userData.groups = r.opt.split('&').map(t => t.split(':')[0]); opts.push(m); }
      if (r.door && meta.doors?.[r.door]) {
        const leaf = doors[r.door] ||= [];
        m.material.uniforms.hovered = leaf[0]?.material.uniforms.hovered || { value: 0 };
        b.computeBoundingBox();                         // reject most door rays before testing triangles
        m.userData.door = r.door; leaf.push(m);
      }
      if (r.layer === 'glass') { m.renderOrder = 5; m.userData.glass = true; markEdges(b, q); } else if (cutKind(r.tex) === 'leaded') m.renderOrder = 4;
      const layer = r.layer === 'top' ? 'upper' : r.layer; if (part[layer]) part[layer].push(m); g.add(m);
    }
  }
  const bounds = box.isEmpty() ? meta.bounds : [box.min.x*q, box.min.y*q, box.max.x*q, box.max.y*q];
  const st = { key, floor, g, meta, bounds, part, outside: false, own, opts, doors };

  st.ground = ground(meta); if (st.ground.length) g.add(...st.ground);
  st.beams = lowParts(meta); g.add(st.beams);
  const lamps = clusters(glow); st.glows = lamps.flatMap(c => { const made = glowSprites(c); g.add(...made); if (c.opt) for (const m of made) { m.userData.opt = c.opt; opts.push(m); } if (c.layer === 'top') part.upper.push(...made); return made; });
  st.planes = mirrorPlanes(meta.mirrors || [], g);
  Object.assign(st, roomsOf(meta, lamps.filter(c => !c.opt)));
  poseDoors(st); g.visible = false; scene.add(g); ready.set(key, st);
  return st;
});
const loadScan = name => once(name, async () => {
  const [{GLTFLoader}, {MeshoptDecoder}, data] = await Promise.all([
    import('three/addons/loaders/GLTFLoader.js'), import('three/addons/libs/meshopt_decoder.module.js'), bytes(name)
  ]);
  const {scene: g} = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(await data.arrayBuffer(), '');
  g.traverse(m => {
    if (!m.isMesh) return;
    const map = m.material.map;
    m.material = map ? new T.MeshBasicMaterial({map, clippingPlanes:scanMat.clippingPlanes}) : scanMat;
  });
  g.visible = false; scene.add(g); return { g };
});

function ground(meta) {                              // soft shadow the house stands in
  const [x0, y0, x1, y1] = meta.bounds, pad = 1.6, w = x1 - x0 + 2 * pad, h = y1 - y0 + 2 * pad, k = 48, c = document.createElement('canvas'); c.width = w * k; c.height = h * k; const x = c.getContext('2d');
  x.shadowBlur = 40; x.shadowColor = 'rgba(0,0,0,.42)'; x.shadowOffsetX = 5000; x.beginPath(); meta.outline.forEach(([a, b]) => x.lineTo((a - x0 + pad) * k - 5000, (y1 - b + pad) * k)); x.fill();
  const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: new T.CanvasTexture(c), transparent: true, depthWrite: false })); m.position.set((x0 + x1) / 2, (y0 + y1) / 2, -.165); m.userData.ground = true; return [m];
}
function lowParts(meta) {
  const g = new T.Group();
  for (const l of meta.low) { const [x0, y0, x1, y1] = l.r, b = new T.BoxGeometry(x1 - x0, y1 - y0, 2.02 - l.z), m = new T.Mesh(b, new T.MeshBasicMaterial({ color: '#ffb020', transparent: true, opacity: .0, depthWrite: false }));
    m.position.set((x0 + x1) / 2, (y0 + y1) / 2, (l.z + 2.02) / 2); m.renderOrder = 6; const e = new T.LineSegments(new T.EdgesGeometry(b), new T.LineBasicMaterial({ color: '#ffb020', transparent: true, opacity: 0 })); e.renderOrder = 7; m.add(e); m.userData = l; g.add(m); }
  return g;
}
function markEdges(b, q) {                           // the narrow sides of a pane show its green edge
  const p = b.attributes.position.array, f = b.index.array, edge = new Float32Array(p.length / 3), a = new T.Vector3(), c = new T.Vector3(), d = new T.Vector3(), u = new T.Vector3(), v = new T.Vector3();
  for (let i = 0; i < f.length; i += 3) { a.fromArray(p, f[i] * 3); c.fromArray(p, f[i + 1] * 3); d.fromArray(p, f[i + 2] * 3); u.subVectors(c, a); v.subVectors(d, a);
    const long = Math.max(u.length(), v.length(), c.distanceTo(d)); if (u.cross(v).length() * q / (long || 1) < .016) edge[f[i]] = edge[f[i + 1]] = edge[f[i + 2]] = 1; }
  b.setAttribute('edge', new T.BufferAttribute(edge, 1));
}

// ---------------------------------------------------------------- doors
// meta.doors[id]: how each leaf turns or slides.  f runs from 0 (shut) to 1 (open); a door nobody has touched stands as it was baked.
// Kept per floor, so versions share it, not saved.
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
  if (blockedDoor(d)) { hint('Furniture is against this door', 2500); return; }
  const to = doorWants(meta, id) > .02 ? 0 : 1, set = (i, v) => { const k = doorKey(meta, i), f = doorF(meta, i), e = meta.doors[i];   // one standing part open shuts first
    doorState.set(k, { f, from: f, to: v, t0: performance.now(), ms: DOORTIME * Math.max(1, Math.abs((v - f) * (e.open - e.closed)) / 90) }); };   // a wider swing takes longer
  set(id, to);
  if (d.pair) { if (d.kind === 'swing') set(d.pair, to); else if (to) set(d.pair, 0); }   // double doors move together; a sliding door's partner gets out of its way
  for (const i in meta.doors) if (!to && meta.doors[i].behind?.includes(id) && doorWants(meta, i) > .02) set(i, 0);   // an appliance door shuts with the closet in front of it
  if (to) for (const b of d.behind || []) if (doorWants(meta, b) <= .02) set(b, 1);                                      // and the closet opens to let it out
  if (still || S.quick) stepDoors(Infinity); redraw();
}
function stepDoors(t) {
  if (!doorsMoving()) return false;
  for (const q of doorState.values()) { if (q.f === q.to) continue; const x = clamp((t - q.t0) / q.ms, 0, 1); q.f = x >= 1 ? q.to : q.from + (q.to - q.from) * x * x * (3 - 2 * x); }
  for (const st of ready.values()) poseDoors(st);

  if (cur && cur.key === keyNow() && !doorsMoving()) { clearOfFurniture(); placePeople(); if (PR.st === cur) { PR.queue = cur.rooms.map((_, i) => i); PR.done = 0; } }   // nobody is left standing in a door; reflections catch up, one room a frame
  return true;
}

const doorRay = new T.Raycaster();
function doorAt(px, py) {                            // the door under the pointer, if nothing is in front of it
  if (!cur || scanOn() || !cur.meta.doors) return null;
  cam.updateMatrixWorld(); doorRay.setFromCamera(new T.Vector2(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2), cam);
  const hit = doorRay.intersectObjects(Object.values(cur.doors).flat().filter(m => m.visible), false)[0];
  if (hit) { const p = pick(px, py); if (!p || p.distanceTo(cam.position) > hit.distance - .04) return hit.object.userData.door; }
  if (S.mode !== 'plan') return null;                // from above a leaf is a thin line: near enough will do
  const r = doorRay.ray, t = (cur.meta.cut - r.origin.y) / r.direction.y; if (!(t > 0)) return null;
  const q = r.at(t, new T.Vector3()); let best = null, near = Math.max(.08, 24 * view.half / innerHeight);
  for (const id in cur.meta.doors) { const d = toSegment(q.x, -q.z, leafAt(cur.meta.doors[id], doorF(cur.meta, id))); if (d < near) { near = d; best = id; } }
  return best;
}

// Lamps are grouped by proximity so each fitting has a single halo.
function readLights(b, q, layer, glow, opt) {
  const p = b.attributes.position.array, n = b.attributes.normal;
  for (const i of new Set(b.index.array)) glow.push({ x: p[i*3]*q, y: p[i*3+1]*q, z: p[i*3+2]*q,
    nx: n.getX(i), ny: n.getY(i), nz: n.getZ(i), layer, opt, kind: 'glow' });
}

function clusters(pts) {
  const cell = new Map(), up = pts.map((_, i) => i), find = i => { while (up[i] !== i) i = up[i] = up[up[i]]; return i; }, K = v => Math.floor(v / .07);
  pts.forEach((p, i) => { for (let a = -1; a < 2; a++) for (let b = -1; b < 2; b++) for (let c = -1; c < 2; c++) { const j = cell.get(`${K(p.x) + a},${K(p.y) + b},${K(p.z) + c},${p.layer}${p.kind}${p.opt}`); if (j !== undefined) up[find(j)] = find(i); } cell.set(`${K(p.x)},${K(p.y)},${K(p.z)},${p.layer}${p.kind}${p.opt}`, i); });
  const groups = new Map(); pts.forEach((p, i) => { const k = find(i); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(p); });
  return [...groups.values()].map(g => { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9], n = new T.Vector3(); for (const p of g) { [p.x, p.y, p.z].forEach((v, k) => { lo[k] = Math.min(lo[k], v); hi[k] = Math.max(hi[k], v); }); n.x += p.nx; n.y += p.ny; n.z += p.nz; }
    return { x: (lo[0] + hi[0]) / 2, y: (lo[1] + hi[1]) / 2, z: (lo[2] + hi[2]) / 2, top: hi[2], deep: hi[2] - lo[2], r: Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2, n: n.divideScalar(g.length), layer: g[0].layer, kind: g[0].kind, opt: g[0].opt }; }).filter(c => c.r < .5);
}
const quad2 = new T.PlaneGeometry(2, 2);
const GLOWF = `uniform float power; varying vec2 vC; varying float vF, vY; void main(){ float r=dot(vC,vC); gl_FragColor=vec4(vec3(1.,.84,.58)*exp(-r*4.2)*max(1.-r,0.)*power*vF*smoothstep(0.,.07,vY),1.); }`;   // fades out under a ceiling instead of being cut by it
function glowSprites(c) {                            // cheap bloom: a small card over the lamp, and for ceiling lamps a halo lying on the ceiling
  const flat = c.n.length() > .4, size = c.r * 1.5 + .028, down = flat && c.n.z / c.n.length() < -.6;
  const add = (uniforms, vertexShader, extra) => { const m = new T.Mesh(quad2, new T.ShaderMaterial({ transparent: true, depthWrite: false, blending: T.AdditiveBlending, uniforms, vertexShader, fragmentShader: GLOWF, ...extra }));
    m.userData = { glow: true, lamp: c }; m.frustumCulled = false; m.renderOrder = 8; return m; };
  const card = add({ size: { value: size }, lid: { value: down ? c.top + (c.deep > .03 ? .012 : -.006) : 1e3 }, face: { value: flat ? c.n.clone().normalize() : new T.Vector3() }, power: { value: .17 } },
    `uniform float size, lid; uniform vec3 face; varying vec2 vC; varying float vF, vY; void main(){ vC=position.xy; vec4 w=modelMatrix*vec4(0,0,0,1); vec3 to=normalize(cameraPosition-w.xyz); vF=dot(face,face)>.5?smoothstep(-.05,.35,dot(vec3(face.x,face.z,-face.y),to)):1.; vec4 mv=viewMatrix*w; mv.xy+=position.xy*size; mv.xyz*=1.-min(size*1.4,.3)/length(mv.xyz); vY=lid-(cameraPosition.y+dot(vec3(viewMatrix[1]),mv.xyz)); gl_Position=projectionMatrix*mv; }`);
  card.position.set(c.x, c.y, c.z); if (HDR) card.layers.set(2);       // real bloom instead
  if (!down) return [card];
  const halo = add({ power: { value: .11 } }, `varying vec2 vC; varying float vF, vY; void main(){ vC=position.xy; vF=1.; vY=1.; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`, { side: T.DoubleSide, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  halo.position.set(c.x, c.y, c.top + (c.deep > .03 ? .014 : -.004)); halo.scale.setScalar(c.r * 3 + .07);
  return [card, halo];
}

function mirrorPlanes(list, group) {                 // mirrors sharing a plane share one reflection
  const planes = new Map();
  for (const q of list) {
    const o = new T.Vector3(...q.o), u = new T.Vector3(...q.u), v = new T.Vector3(...q.v), n = u.clone().cross(v).normalize(), k = `${n.x.toFixed(2)},${n.y.toFixed(2)},${n.z.toFixed(2)},${Math.round(n.dot(o) * 100)}`;
    if (!planes.has(k)) planes.set(k, { n: W(n.x, n.y, n.z), p: null, meshes: [], corners: [], mat: mirrorMat() });
    const P = planes.get(k), c = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([a, b]) => o.clone().addScaledVector(u, a * q.w).addScaledVector(v, b * q.h).addScaledVector(n, .0015));
    const geo = new T.BufferGeometry().setFromPoints(c); geo.setIndex([0, 1, 2, 0, 2, 3]); const m = new T.Mesh(geo, P.mat); m.visible = false; m.userData.mirror = true; group.add(m); P.meshes.push(m); P.corners.push(c.map(p => W(p.x, p.y, p.z))); P.p ||= W(o.x, o.y, o.z);
  }
  return [...planes.values()];
}
const mirrorMat = () => new T.ShaderMaterial({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { map: { value: none }, texMatrix: { value: new T.Matrix4() } },
  vertexShader: `uniform mat4 texMatrix; varying vec4 vC; void main(){ vec4 w=modelMatrix*vec4(position,1.); vC=texMatrix*w; gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `uniform sampler2D map; varying vec4 vC; void main(){ gl_FragColor=vec4(texture2DProj(map,vC).rgb*vec3(.925,.945,.94),1.); }` });

// true planar reflections for the mirrors in view while walking
const vcam = new T.PerspectiveCamera(), frustum = new T.Frustum();
function drawMirrors() {
  if (!cur.planes.length) return;
  cam.updateMatrixWorld(); frustum.setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
  const seen = [];
  for (const P of cur.planes) { for (const m of P.meshes) m.visible = false;
    if (P.p.clone().sub(cam.position).dot(P.n) >= 0) continue;                 // behind it
    let best = 1e9; for (const c of P.corners) { const box = new T.Box3().setFromPoints(c); if (frustum.intersectsBox(box)) best = Math.min(best, box.distanceToPoint(cam.position)); }
    if (best < 7) seen.push([best, P]); }
  if (!seen.length) return;
  const w = Math.min(1024, Math.round(canvas.width * .6)), h = Math.round(w * canvas.height / canvas.width), me = S.people && heightStops.get(S.height);
  if (me) { me.g.visible = true; me.g.position.copy(W(eye.x, eye.y, groundAt(eye.x, eye.y))); me.g.rotation.y = eye.yaw - Math.PI / 2; }   // you see yourself
  const chosen = seen.sort((a, b) => a[0] - b[0]).slice(0, 2).map(q => q[1]);
  for (const P of chosen) {
    if (!P.rt) P.rt = new T.WebGLRenderTarget(w, h, { type: HDR ? T.HalfFloatType : T.UnsignedByteType, samples: PHONE ? 0 : 4 }); else if (P.rt.width !== w || P.rt.height !== h) P.rt.setSize(w, h);
    const rot = new T.Matrix4().extractRotation(cam.matrixWorld), mirror = v => v.reflect(P.n);
    const from = mirror(P.p.clone().sub(cam.position)).negate().add(P.p), ahead = new T.Vector3(0, 0, -1).applyMatrix4(rot).add(cam.position), to = mirror(P.p.clone().sub(ahead)).negate().add(P.p);
    vcam.position.copy(from); vcam.up.set(0, 1, 0).applyMatrix4(rot).reflect(P.n); vcam.lookAt(to); vcam.near = cam.near; vcam.far = cam.far; vcam.projectionMatrix.copy(cam.projectionMatrix); vcam.updateMatrixWorld();
    P.mat.uniforms.texMatrix.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(vcam.projectionMatrix).multiply(vcam.matrixWorldInverse);
    const plane = new T.Plane().setFromNormalAndCoplanarPoint(P.n, P.p).applyMatrix4(vcam.matrixWorldInverse), c = new T.Vector4(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant), e = vcam.projectionMatrix.elements;
    const q = new T.Vector4((Math.sign(c.x) + e[8]) / e[0], (Math.sign(c.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]); c.multiplyScalar(2 / c.dot(q)); e[2] = c.x; e[6] = c.y; e[10] = c.z + 1 - .003; e[14] = c.w;   // nothing behind the glass
    gl.setRenderTarget(P.rt); gl.clear(); gl.render(scene, vcam);
  }
  gl.setRenderTarget(null); if (me) me.g.visible = false;
  for (const P of chosen) { P.mat.uniforms.map.value = P.rt.texture; for (const m of P.meshes) m.visible = true; }
  if (me) placePeople();
}

// ---------------------------------------------------------------- reflections of the actual rooms
// Each room gets one small cube map, box projected, stored as octahedral tiles: sharp, three blurred levels and irradiance.
function roomsOf(meta, lamps) {
  const size = p => Math.abs(p.reduce((a, [x, y], i) => { const [u, v] = p[(i + 1) % p.length]; return a + x * v - u * y; }, 0)) / 2;
  const rooms = meta.heights.filter(r => size(r.poly) > 1.2).sort((a, b) => size(b.poly) - size(a.poly)).slice(0, 16).map(r => {
    const xs = r.poly.map(p => p[0]), ys = r.poly.map(p => p[1]), lo = [Math.min(...xs), Math.min(...ys), 0], hi = [Math.max(...xs), Math.max(...ys), r.h];
    const mid = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2]; let pos = [...mid, 1.3], best = -1e9;      // stand clear of walls and fittings
    for (let x = lo[0] + .1; x < hi[0]; x += .12) for (let y = lo[1] + .1; y < hi[1]; y += .12) { const d = signed(r.poly, x, y); if (d > 0) continue;
      const score = Math.min(-d, .8) + (walkable(meta, x, y) ? .5 : 0) - .06 * Math.hypot(x - mid[0], y - mid[1]); if (score > best) { best = score; pos = [x, y, Math.min(1.3, r.h * .6)]; } }
    return { poly: r.poly, lo, hi, pos, lamps: lamps.filter(c => c.z < r.h + .1 && signed(r.poly, c.x, c.y) < .25).slice(0, 8) };
  });
  const [x0, y0, x1, y1] = meta.bounds, pad = .4, cell = .05, nx = Math.ceil((x1 - x0 + 2 * pad) / cell), ny = Math.ceil((y1 - y0 + 2 * pad) / cell), px = new Uint8Array(nx * ny * 4);
  for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const x = x0 - pad + (i + .5) * cell, y = y0 - pad + (j + .5) * cell; let a = 0, b = 0, da = 1e9, db = 1e9;
    rooms.forEach((r, k) => { const d = signed(r.poly, x, y); if (d < da) { b = a; db = da; a = k; da = d; } else if (d < db) { b = k; db = d; } });
    if (da < .5) px.set([a, b, Math.round(127 * clamp(1 - (db - da) / .3, 0, 1)), 255], (j * nx + i) * 4); }
  return { rooms, roomMap: dataTex(px, nx, ny), mapBox: new T.Vector4(x0 - pad, y0 - pad, 1 / (nx * cell), 1 / (ny * cell)) };
}
const PR = { size: PHONE || MAXTEX < 8192 ? 128 : 256, st: null, queue: [], done: 0, errors: 0 };
const filterMat = new T.ShaderMaterial({
  depthTest: false, depthWrite: false, uniforms: { cube: { value: null }, origin: { value: new T.Vector2() }, size: { value: 0 }, rough: { value: 0 }, face: { value: 0 } },
  vertexShader: 'void main(){ gl_Position=vec4(position.xy,0.,1.); }',
  fragmentShader: `uniform samplerCube cube; uniform vec2 origin; uniform float size, rough, face;
    vec3 dirOf(vec2 uv){ vec2 p=uv*2.-1.; if(abs(p.x)>1.) p=vec2(sign(p.x)*(2.-abs(p.x)),-p.y); if(abs(p.y)>1.) p=vec2(-p.x,sign(p.y)*(2.-abs(p.y)));
      vec3 d=vec3(p,1.-abs(p.x)-abs(p.y)); if(d.z<0.) d.xy=(1.-abs(d.yx))*vec2(d.x>=0.?1.:-1.,d.y>=0.?1.:-1.); return normalize(d); }
    vec3 get(vec3 d, float lod){ return textureLod(cube,vec3(d.x,d.z,-d.y),lod).rgb; }
    void main(){ vec3 N=dirOf((gl_FragCoord.xy-origin-1.)/(size-2.));
      if(rough<.01){ gl_FragColor=vec4(get(N,max(0.,log2(face/size)-.3)),1.); return; }
      vec3 T=normalize(cross(abs(N.z)<.9?vec3(0,0,1):vec3(1,0,0),N)), B=cross(N,T), sum=vec3(0); float total=0.;
      for(int i=0;i<64;i++){ float u1=(float(i)+.5)/64., phi=6.2831853*fract(float(i)*.61803398875);
        if(rough>.99){ float r=sqrt(u1); sum+=get(T*r*cos(phi)+B*r*sin(phi)+N*sqrt(1.-u1),log2(face)-3.5); total+=1.; }
        else { float a=rough*rough, ct=sqrt((1.-u1)/(1.+(a*a-1.)*u1)), st=sqrt(1.-ct*ct); vec3 H=T*st*cos(phi)+B*st*sin(phi)+N*ct, L=reflect(-N,H); float nl=dot(N,L);
          if(nl>0.){ float D=a*a/(3.14159*pow(ct*ct*(a*a-1.)+1.,2.)), lod=max(0.,.5*log2((4./(64.*D))/(12.566/(6.*face*face)))+1.); sum+=get(L,lod)*nl; total+=nl; } } }
      gl_FragColor=vec4(sum/total,1.); }` });
const filterScene = new T.Scene(); filterScene.add(screenMesh(filterMat));
function dropProbes(st) {                            // on every change of state: recapture the rooms of the new one
  PR.st = st && !st.outside && st.rooms.length ? st : null; PR.queue = []; PR.done = 0;
  U.pMin.value.forEach(v => v.set(0, 0, 0, 0)); U.roomMap.value = none; U.envKind.value = cur?.outside ? 2 : 0;
  if (!PR.st) return;
  const s = PR.size, n = st.rooms.length;
  if (!PR.atlas || PR.atlas.height !== n * s) { PR.atlas?.dispose(); PR.atlas = new T.WebGLRenderTarget(2 * s, n * s, { type: T.HalfFloatType, depthBuffer: false, generateMipmaps: false }); }
  if (!PR.cubeRT) { PR.cubeRT = new T.WebGLCubeRenderTarget(s, { type: T.HalfFloatType, generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }); PR.cube = new T.CubeCamera(.04, 60, PR.cubeRT); }
  let start = 0;
  st.rooms.forEach((r, i) => { U.pMin.value[i].set(...r.lo, 0); U.pMax.value[i].set(...r.hi, start); U.pPos.value[i].set(...r.pos, Math.min(48-start,r.lamps.length));
    for (const c of r.lamps) if (start < 48) U.lamps.value[start++].set(c.x, c.y, c.z - (c.n.z < -.5 ? .03 : 0), clamp(.04 + c.r * .9, .05, .2)); });
  Object.assign(U.atlas, { value: PR.atlas.texture }); U.atlasSize.value.set(2 * s, n * s); U.tile0.value = s; U.roomMap.value = st.roomMap; U.mapBox.value.copy(st.mapBox); U.envKind.value = 1;
  const at = S.mode === 'walk' ? eye : view, far = r => Math.hypot(r.pos[0] - at.x, r.pos[1] - at.y) + (inside(r.poly, at.x, at.y) ? -100 : 0);
  PR.queue = st.rooms.map((_, i) => i).sort((a, b) => far(st.rooms[a]) - far(st.rooms[b]));
}
function stepProbe() {                               // one room per frame, once the floor has settled
  if (sweep) return;                                 // mid-move the floors are lifted and cut away: the capture would see only sky and lawn
  const i = PR.queue.shift(), st = PR.st; if (i === undefined || cur !== st) return;
  const room = st.rooms[i], keep = [], hide = o => { keep.push([o, o.visible]); o.visible = false; };
  try {
    for (const p of Object.values(people)) hide(p.g);
    for (const o of [lines, st.beams, ...st.ground, ...st.glows]) hide(o);
    for (const o of ready.values()) if (o !== st) hide(o.g);
    for (const m of st.g.children) if (m.userData.glass || m.userData.mirror) hide(m);
    for (const m of st.part.upper) { keep.push([m, m.visible]); m.visible = !m.userData.glow && chosen(st, m); }
    for (const m of st.part.cap) hide(m);
    keep.push([sky, sky.visible]); sky.visible = true; skyMat.uniforms.backdrop.value = 0; U.capture.value = 1; U.envKind.value = 0; st.own.envKind.value = 0; st.own.exposure.value = U.exposure.value;
    PR.cube.position.copy(W(...room.pos)); PR.cube.updateMatrixWorld(); PR.cube.update(gl, scene);
    const s = PR.size, u = filterMat.uniforms; u.cube.value = PR.cubeRT.texture; u.face.value = s; U.atlas.value = none;
    for (let lv = 0; lv < 5; lv++) { const w = lv === 4 ? 16 : s >> lv, x = s * (2 - 2 ** (1 - lv)), y = i * s;
      u.origin.value.set(x, y); u.size.value = w; u.rough.value = [0, .25, .5, .8, 1][lv]; PR.atlas.viewport.set(x, y, w, w); PR.atlas.scissor.set(x, y, w, w); PR.atlas.scissorTest = true; gl.setRenderTarget(PR.atlas); gl.render(filterScene, cam); }
    U.pMin.value[i].w = 1; PR.done++;
  } catch (e) { PR.errors++; console.error(e); }
  finally { gl.setRenderTarget(null); keep.reverse().forEach(([o, v]) => o.visible = v); U.capture.value = 0; U.envKind.value = st.own.envKind.value = 1; U.atlas.value = PR.atlas.texture; redraw(); }
}

// Walk height in whole inches or centimetres. Only a matching figure steps out of the scene and into the mirror.
const slider = $('eyes'), track = $('height-track'), heightStops = new Map();
const {min: minHeight, max: maxHeight, default: startHeight} = config.height, heightRange = maxHeight - minHeight;
const heightStep = imperial ? .0254 : .01, labelStep = imperial ? 6 : 10;
const heightKey = prefix + (imperial ? '.walkHeightIn' : '.walkHeightCm');
slider.ariaValueMin = minHeight; slider.ariaValueMax = maxHeight;
track.style.setProperty('--steps',heightRange);
const heightPosition = h => (h - minHeight) / heightRange * 100 + '%';
function initHeight() {
  for (const p of Object.values(people)) heightStops.set(Math.round(p.h / heightStep), p);
  for (let h = Math.ceil(minHeight / labelStep) * labelStep; h <= maxHeight; h += labelStep) {
    const mark = make('span', 'height-stop', format(h * heightStep)); mark.style.bottom = heightPosition(h); mark.dataset.height = h; track.append(mark);
  }
  let saved;
  try { saved = Number(localStorage.getItem(heightKey)); } catch { /* storage may be off */ }
  setHeight(saved >= minHeight && saved <= maxHeight ? saved : startHeight);
}
function setHeight(value) {
  const h = clamp(Math.round(value), minHeight, maxHeight);
  if (S.height === h) return;
  const previous = S.height;
  S.height = h; track.style.setProperty('--level', heightPosition(h));
  $('height-value').textContent = format(h * heightStep);
  slider.ariaValueNow = String(h);
  slider.ariaValueText = !imperial ? format(h * heightStep) : `${Math.floor(h / 12)} feet ${h % 12} ${h % 12 === 1 ? 'inch' : 'inches'}`;
  if (previous == null) return;
  if (heightStops.has(previous) || heightStops.has(h)) placePeople();
  redraw();
  try { localStorage.setItem(heightKey, h); } catch { /* storage may be off */ }
}
let heightDrag = null;
function dragHeight(e) {
  if (heightDrag?.id !== e.pointerId) return;
  e.stopPropagation();
  const { y, start, perPixel } = heightDrag;
  const h = start + (y - e.clientY) * perPixel;
  for (const stop of heightStops.keys()) if (Math.abs(h - stop) <= 1) return setHeight(stop);
  setHeight(h);
}
slider.addEventListener('pointerdown', e => {
  e.stopPropagation();
  if (heightDrag || e.button !== 0) return;
  slider.setPointerCapture(e.pointerId); slider.classList.add('dragging');
  const { bottom, height } = track.getBoundingClientRect(), perPixel = heightRange / height;
  const handle = e.target === $('height-handle') || e.target === $('height-value');
  const start = handle ? S.height : +e.target.dataset.height || minHeight + (bottom - e.clientY) * perPixel;
  heightDrag = { id: e.pointerId, y: e.clientY, start, perPixel };
  if (!handle) dragHeight(e);
});
slider.addEventListener('pointermove', dragHeight);
for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) slider.addEventListener(type, e => {
  e.stopPropagation();
  if (heightDrag?.id === e.pointerId) { heightDrag = null; slider.classList.remove('dragging'); }
});
// One-inch steps stay available even right beside a magnetic stop.
slider.addEventListener('wheel', e => {
  e.stopPropagation(); e.preventDefault(); setHeight(S.height - Math.sign(e.deltaY));
}, { passive: false });
slider.addEventListener('keydown', e => {
  const h = { ArrowUp: S.height + 1, ArrowRight: S.height + 1, ArrowDown: S.height - 1,
    ArrowLeft: S.height - 1, Home: minHeight, End: maxHeight }[e.key];
  if (h === undefined) return;
  e.stopPropagation(); e.preventDefault(); setHeight(h);
});

// ---------------------------------------------------------------- reference figures
const people = {};
const blobShadow = () => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), gr = x.createRadialGradient(32, 32, 4, 32, 32, 32);
  gr.addColorStop(0, 'rgba(0,0,0,.46)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c); };
let shade;
function addFigure(inches, i) {
  const h = inches*.0254, m = new T.Mesh(mannequin(h, i), figMat());
  m.rotation.x = -Math.PI / 2;
  const s = new T.Mesh(new T.PlaneGeometry(.85,.62), new T.MeshBasicMaterial({map: shade ||= blobShadow(), transparent:true, depthWrite:false}));
  s.rotation.x = -Math.PI / 2; s.position.y = .012; s.visible = !DSON;
  const g = new T.Group(); g.add(m,s); g.visible = false; scene.add(g);
  people[i] = { g, m, h, i, at: {}, tag: tag('who', format(h)) };
}
function startAt(p) {
  const [x,y,yaw] = cur.meta.eye, prior = Object.values(people).slice(0,p.i).map(whereIs);
  const free = (a,b) => canStand(a,b) && prior.every(([u,v]) => Math.hypot(a-u,b-v) > .55);
  // Leave the camera and the floor ahead clear when entering Walk.
  for (const r of cur.outside ? [.7, 1.15, 1.6, 2.2, .6] : [1.15, .8, 1.6, 2.2, .6]) for (let i=0; i<24; i++) {
    const angle = (yaw + (i%2 ? -1 : 1)*(90+Math.floor(i/2)*15))*RAD;
    const a = x+r*Math.sin(angle), b = y+r*Math.cos(angle);
    if (free(a,b) && canStand((a+x)/2,(b+y)/2)) return [a,b,-yaw];
  }
  for (let r=.6; r<4; r+=.3) for (let i=0; i<24; i++) {
    const a=x+r*Math.cos(i*Math.PI/12), b=y+r*Math.sin(i*Math.PI/12);
    if (free(a,b)) return [a,b,-yaw];
  }
  return [x,y,-yaw];
}
const whereIs = p => p.at[S.floor+':'+cur.key] ??= startAt(p);

const canStand = (x, y) => walkable(cur.meta, x, y);
function groundAt(x, y) {                            // standing height outside; floors indoors are at 0
  const h = cur?.meta.hf; if (!h) return 0;
  const i = clamp((x - h.x0) / h.d, 0, h.nx - 1.001), j = clamp((y - h.y0) / h.d, 0, h.ny - 1.001), a = i | 0, b = j | 0, u = i - a, v = j - b, z = (p, q) => h.z[q * h.nx + p];
  return ((z(a, b) * (1 - u) + z(a + 1, b) * u) * (1 - v) + (z(a, b + 1) * (1 - u) + z(a + 1, b + 1) * u) * v) / 100;
}
function ceilingAt(x, y) { const c = cur?.meta.cf; if (!c) return 0; const i = Math.round((x - c.x0) / c.d), j = Math.round((y - c.y0) / c.d); return i < 0 || j < 0 || i >= c.nx || j >= c.ny ? 0 : c.z[j * c.nx + i] / 100; }
function eyeHeight() {                               // you duck where the ceiling is lower than you are
  const full = eye.z + S.height * heightStep - .115, top = ceilingAt(eye.x, eye.y); if (!top) return full; let sum = 0, n = 0;
  for (let a = -2; a <= 2; a++) for (let b = -2; b <= 2; b++) { const q = ceilingAt(eye.x + a * .1, eye.y + b * .1); if (q) { sum += q; n++; } }
  return Math.min(full, sum / n - .09, top - .07);
}
function headroom(x, y) {
  let h = Infinity; for (const r of cur.meta.heights) if (inside(r.poly, x, y)) h = r.h; let low = null;
  for (const l of cur.meta.low) { const [a, b, c, d] = l.r; if (x > a - .1 && x < c + .1 && y > b - .1 && y < d + .1 && l.z < h) { h = l.z; low = l; } } return { h: cur.outside ? Infinity : Math.min(h, ceilingAt(x, y) || h), low };
}
function placePeople() {
  if (!cur || cur.key !== keyNow()) return;           // between floors: the next one's spots are not this one's
  optionView = '';
  const hit = new Set(), walk = S.mode === 'walk';
  for (const p of Object.values(people)) {
    p.g.visible = S.people && !scanOn() && !(walk && p === heightStops.get(S.height)) && !sweep;
    const [x, y, r] = whereIs(p), z = groundAt(x, y); p.g.position.copy(W(x, y, z)); p.g.rotation.y = r * RAD;
    if (!p.tag) continue;
    const room = headroom(x, y), low = p.h > room.h - .005; if (low && p.g.visible && room.low) hit.add(room.low);
    p.tag.e.textContent = low ? `${format(p.h)} under ${format(room.h)}` : format(p.h); p.tag.e.classList.toggle('low', low); p.tag.p = W(x, y, z + p.h + .02); p.tag.on = p.g.visible && (S.mode === '3d' || S.mode === 'plan' && low);
  }
  const moving = drag?.kind === 'person' && !!drag.who.tag; cur.beams.visible = !walk && S.people && !scanOn() && !sweep; for (const m of cur.beams.children) { const h = hit.has(m.userData); m.visible = h || moving; m.material.opacity = h ? .55 : .16; m.children[0].material.opacity = h ? 1 : .5; } redraw();
}

// ---------------------------------------------------------------- labels
const tags = new Set();
function tag(cls, text) { const e = document.createElement('div'); e.className = cls; e.textContent = text; $('labels').append(e); const t = { e, p: new T.Vector3(), on: false, cls }; tags.add(t); return t; }
let roomTags = [];
function nameRooms() {
  roomTags.forEach(t => { t.e.remove(); tags.delete(t); });
  roomTags = (cur?.outside ? [] : cur?.meta.rooms || []).map(r => { const t = tag('room', r.name), size = r.size || r.dims; if (size) { const s = document.createElement('small'); s.textContent = String(size).replace(/'/g, '′').replace(/"/g, '″'); t.e.append(s); t.small = s; } t.p = W(...r.at, .02); return t; });
}
const v = new T.Vector3(), pickedAt = new T.Vector3();
function placeTags() {
  const w = innerWidth, h = innerHeight; cam.updateMatrixWorld();
  const picked = chosen_?.label;
  if (picked) {
    pickedAt.copy(picked.p).project(cam);
    picked.e.classList.toggle('above', pickedAt.y < 0);
    picked.e.style.setProperty('--center', ((pickedAt.x + 1) * w / 2).toFixed(1) + 'px');
  }
  const heads = [];
  for (const t of tags) {
    v.copy(t.p).project(cam);
    const room = t.cls === 'room';
    // Leave space for the picked distance and its action without measuring DOM boxes during a pan.
    const covered = room && picked && pickedAt.z < 1 && Math.abs(v.x - pickedAt.x) * w / 2 < 95 &&
      Math.abs((v.y - pickedAt.y) * h / 2 + (pickedAt.y < 0 ? -24 : 24)) < 62;
    const on = (room ? S.mode === 'plan' && !covered : t.on) && v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05;
    t.e.style.visibility = on ? '' : 'hidden'; if (!on) continue;
    const dy = t.cls === 'who' ? '-100%' : '-50%';
    if (t.cls === 'who') {
      while (heads.some(([x,y])=>Math.abs(v.x-x)*w<142 && Math.abs(v.y-y)*h<54)) v.y += 56/h;
      heads.push([v.x,v.y]);
    }
    t.e.style.transform = `translate(${((v.x + 1) / 2 * w).toFixed(1)}px,${((1 - v.y) / 2 * h).toFixed(1)}px) translate(-50%,${dy})`;
    if (t.small) t.small.style.display = view.half > 9 && w < 760 ? 'none' : '';
  }
}

// ---------------------------------------------------------------- camera
// Orbit camera kept as angles, so 3D <-> Plan is one continuous move.  half = metres from centre to top edge.
const view = { x: 0, y: 0, z: .6, th: 0, ph: .8, half: 6, fov: 32 }, goal = { ...view }, eye = { x: 0, y: 0, z: 0, yaw: 0, pitch: -.04, to: null };
const KEYS = Object.keys(view); let saved3d = null;
const maxTilt = () => cur?.outside ? 1.46 : 1.42;
const maxHalf = () => Math.max(14, (cur.bounds[2]-cur.bounds[0])/cam.aspect, cur.bounds[3]-cur.bounds[1]);
function fit(th, ph, fov) {                          // smallest view that holds the whole floor inside the free part of the screen
  const lower = S.mode === '3d' ? cur.below || [] : [];
  const [x0,y0,x1,y1,z0,z1] = cur.outside ? cur.house : [
    ...cur.bounds.map((v,i)=>(i<2 ? Math.min : Math.max)(v,...lower.map(st=>st.bounds[i]))),
    Math.min(0,...lower.map(st=>HEIGHT[st.floor]-HEIGHT[cur.floor]))-.16, cur.meta.cut];
  const w = innerWidth, h = innerHeight, small = w <= 760, side = small ? 10 : 40, box = id => $(id).getBoundingClientRect();
  const top = Math.max(box('floor').bottom, box('mode').bottom) + 12, bot = h - box('dock').top + 14;
  const c = new T.PerspectiveCamera(fov, w / h, .1, 900), o = { x: (x0 + x1) / 2, y: (y0 + y1) / 2, z: (z0+z1)*.45, th, ph, fov, half: Math.max(1, (x1-x0)/2,(y1-y0)/2) };
  for (let i = 0; i < 14; i++) { put(c, o); let a = 1e9, b = -1e9, d = 1e9, e = -1e9; for (const X of [x0, x1]) for (const Y of [y0, y1]) for (const Z of [z0, z1]) { v.copy(W(X, Y, Z)).project(c); a = Math.min(a, v.x); b = Math.max(b, v.x); d = Math.min(d, v.y); e = Math.max(e, v.y); }
    const sx = (b - a) / (2 * (1 - 2 * side / w)), sy = (e - d) / (2 * (1 - (top + bot) / h)); const px = (a + b) / 2 * o.half * w / h, py = ((d + e) / 2 - (bot - top) / h) * o.half; const s = Math.sin(th), k = Math.cos(th), up = py / Math.max(Math.cos(ph), .35);
    o.x += px * k - up * s; o.y += px * s + up * k; o.half *= clamp(Math.max(sx, sy), .6, 1.6); }
  return o;
}
function put(c, o) {
  const d = o.half / Math.tan(o.fov * Math.PI / 360), s = Math.sin(o.ph), t = W(o.x, o.y, o.z); c.fov = o.fov; c.up.set(-Math.cos(o.ph) * Math.sin(o.th), s, -Math.cos(o.ph) * Math.cos(o.th));
  c.position.set(t.x + d * s * Math.sin(o.th), t.y + d * Math.cos(o.ph), t.z + d * s * Math.cos(o.th)); if (cur?.outside) c.position.y = Math.max(c.position.y, groundAt(c.position.x, -c.position.z) + .4);
  c.near = Math.max(.05, d * .05); c.far = d + (cur?.outside ? 120 : 60); c.lookAt(t); c.updateProjectionMatrix(); c.updateMatrixWorld();
}
const home = () => S.mode === 'plan' ? fit(0, 0, 7) : cur.outside ? fit(.52, 1.10, 32) : innerWidth < innerHeight ? fit(.26, .62, 32) : fit(.62, .84, 32);
let settled = false;                                 // true once the person has moved the camera
function aim(o, jump) { Object.assign(goal, o); if (jump || still) Object.assign(view, goal); redraw(); }
function pan(dx, dy) { const k = 2 * goal.half / innerHeight, s = Math.sin(goal.th), c = Math.cos(goal.th), X = -dx * k, Y = dy * k / Math.max(Math.cos(goal.ph), .3), b = cur.bounds; goal.x = clamp(goal.x + X * c - Y * s, b[0], b[2]); goal.y = clamp(goal.y + X * s + Y * c, b[1], b[3]); settled = true; }
function zoom(f, px, py) { const h0 = goal.half; goal.half = clamp(h0 * f, .9, maxHalf()); const k = goal.half / h0; if (px != null) { pan((px - innerWidth / 2) * (1 - 1 / k), (py - innerHeight / 2) * (1 - 1 / k)); } settled = true; redraw(); }

// ---------------------------------------------------------------- what is on screen
let cur = null, shown = null, busy = 0, shownFloor = null;
// Outside reuses the actual storeys including their cladding, porches and cover.
function exterior(base, states) {
  const bounds = site.bounds || base.bounds, [a,b,c,d] = bounds;
  let top = 0, bottom = site.grade-.16;
  for (const st of states) {
    const dz = HEIGHT[st.floor]-HEIGHT[base.floor];
    bottom = Math.min(bottom,dz-.16);
    top = Math.max(top, ...st.meta.heights.map(r => dz+r.h));
    for (const m of st.part.cover) {
      m.geometry.computeBoundingBox();
      top = Math.max(top,dz+m.geometry.boundingBox.max.z*m.scale.z);
    }
  }
  const meta = {...base.meta, eye: site.eye || base.meta.eye};
  const step = Math.max(.15,(c-a)/300,(d-b)/300);
  // Use the walk mask outside the outline (a deck or porch) when one is present.
  if (!site.eye) {
    let best = .2;
    for (let x=a; x<c; x+=step) for (let y=b; y<d; y+=step) {
      const dist = signed(meta.outline,x,y);
      if (dist > best && walkable(meta,x,y) && walkable(meta,x+.2,y) && walkable(meta,x-.2,y)) {
        best = dist; meta.eye = [x,y,Math.atan2((a+c)/2-x,(b+d)/2-y)/RAD];
      }
    }
  }
  return {...base, outside:true, meta, bounds, house:[...bounds,bottom,top], states};
}

async function show(first) {
  const my = ++busy, floor = S.floor; window.READY = false; press(); unfail(); waiting++; progress(); let st, sc;
  try {
    [st, sc] = await Promise.all([loadState(keyNow()), scanOn() ? loadScan(level().scan) : null]);
    if (my === busy && !sc) {
      if (floor === OUT) st = exterior(st, await stack());
      else if (site.enabled) st.below = await stack(f => f.elevation < HEIGHT[floor]);
    }
  } catch (e) { console.error(e); waiting--; if (my === busy) { unshow(); fail('Couldn’t load the model. Check your connection and reload.'); } return; }
  waiting--; progress(); if (my !== busy) return;

  const floorChanged = !cur || shownFloor !== S.floor, from = shownFloor; stopSweep();
  const sweeps = floorChanged && !first && !!cur && S.mode === '3d' && !still && !S.quick && !scanOn() && !shown?.scan; if (!first && cur && !sweeps) dissolve();
  if (shown?.scan) shown.scan.visible = false; shown = { scan: scanOn() ? sc.g : null }; if (shown.scan) shown.scan.visible = true; cur = st; shownFloor = S.floor; const [x,y,X,Y] = st.bounds;
  skyMat.uniforms.center.value.set((x+X)/2,(y+Y)/2);
  if (from && floorChanged) { const dz = HEIGHT[from] - HEIGHT[S.floor]; view.z += dz; goal.z += dz; }      // the same spot, in the new floor's frame
  nameRooms(); clearTape();
  if (floorChanged) { settled = false; saved3d = null; if (S.mode === 'walk') startWalk(); else aim(home(), !sweeps); } else if (S.mode === 'walk' && !canStand(eye.x, eye.y)) startWalk();
  if (sweeps) startSweep(from);
  arrange(); clearOfFurniture(); placePeople(); dropProbes(scanOn() ? null : st); panel(); redraw(); window.READY = true;

}
// ---------------------------------------------------------------- the stacked house
async function stack(include = () => true) {
  const states = [];
  const keys = config.floors.filter(include).map(f=>variant(f).key);
  for (const key of keys) states.push(await loadState(key));
  return states;
}

let sweep = null;                                    // the move from one floor to another
function startSweep(from) {
  const to = S.floor;
  const floors = new Map();                          // floor -> how far it is lifted at the start and at the end
  for (const {id:f} of config.floors) {
    const was = from === OUT || f === from, will = to === OUT || f === to;
    if (was && will) floors.set(f, [0, 0]); else if (will) floors.set(f, [HEIGHT[f] > HEIGHT[from] ? RISE : 0, 0]); else if (was) floors.set(f, [0, HEIGHT[f] > HEIGHT[to] ? RISE : 0]);
  }
  sweep = { from, to, floors, t0: performance.now(), k: 0, view: { ...view } };
  const turn = Math.round((goal.th - view.th) / (2 * Math.PI)); sweep.view.th += turn * 2 * Math.PI;
}
function stepSweep(t) {
  const x = clamp((t - sweep.t0) / SWEEP, 0, 1); sweep.k = x * x * (3 - 2 * x);
  for (const q of KEYS) view[q] = sweep.view[q] + (goal[q] - sweep.view[q]) * sweep.k;
  if (x >= 1) stopSweep(); else arrange(); dirty = true;
}
function stopSweep() { if (!sweep) return; sweep = null; Object.assign(view, goal); arrange(); placePeople(); redraw(); }
// which states are in the scene, how high, and which parts of each
function arrange() {
  for (const st of ready.values()) st.g.visible = false;
  if (!cur) return;
  const out = cur.outside, walk = S.mode === 'walk', base = HEIGHT[S.floor], scan = scanOn();
  const put = (st,lift,whole) => {
    st.g.visible = true; st.g.position.y = HEIGHT[st.floor] - base + lift;
    for (const m of st.part.upper) m.visible = whole;
    for (const m of st.part.cap) m.visible = !whole;
    for (const m of st.part.next) m.visible = walk;
    for (const m of st.part.cover) m.visible = whole;
    for (const m of st.part.roof) m.visible = out && !st.part.cover.length;
    for (const m of st.opts) m.visible = chosen(st,m) && (!st.part.upper.includes(m) || whole) && (!st.part.cap.includes(m) || !whole);
    for (const m of st.ground) m.visible = !whole && (S.mode === 'plan' || !st.below?.length);
    st.beams.visible = false; for (const P of st.planes) for (const m of P.meshes) m.visible = false;
  };
  const lifted = f => { const l = sweep?.floors.get(f); return l ? l[0] + (l[1] - l[0]) * sweep.k : 0; };
  if (!scan) {
    if (out) for (const st of cur.states) put(st,lifted(st.floor),true);
    else {
      put(cur,lifted(S.floor),walk);
      if (!sweep && S.mode !== 'plan') for (const st of cur.below || []) put(st,0,true);
      if (sweep) for (const f of config.floors) if (f.id !== S.floor && sweep.floors.has(f.id)) {
        const st = ready.get(variant(f).key); if (st) put(st,lifted(f.id),true);
      }
    }
  }
  scanMat.clippingPlanes[0].constant = !scan || walk ? 999 : cur.meta.cut;

}
function relight() {                                 // each state's own exposure and surroundings
  for (const st of ready.values()) {
    if (!st.g.visible && st !== cur) continue; const o = st.own;
    if (st.g === cur.g) { o.exposure.value = U.exposure.value; o.wb.value.copy(U.wb.value); o.envKind.value = U.envKind.value; }
    else { o.exposure.value = cur.outside ? U.exposure.value : st.meta.ev; o.wb.value.set(1, 1, 1); o.envKind.value = cur.outside ? 2 : 0; }
  }
}

function unshow() {                                  // a floor whose file isn't there: empty screen, the other floors still work
  if (shown?.scan) shown.scan.visible = false; shown = null; cur = null; shownFloor = null; sweep = null; arrange(); dropProbes(null); panel();
  nameRooms(); clearTape(); for (const p of Object.values(people)) { p.g.visible = false; if (p.tag) p.tag.on = false; }
  for (const t of tags) t.e.style.visibility = 'hidden'; hint(''); press(); gl.setRenderTarget(null); ground_(); gl.clear();
}
function dissolve() {                                // cross-fade: keep the old picture on top and let it go
  if (still || S.quick) return; render(); fade.width = canvas.width; fade.height = canvas.height; fade.getContext('2d').drawImage(canvas, 0, 0); fade.style.transition = 'none'; fade.style.opacity = 1; fade.offsetWidth; fade.style.transition = 'opacity .45s'; fade.style.opacity = 0;
}
function press() {
  closePicker(); resetPins();
  clearHover();                                       // hover: discard the previous tool, mode or floor
  for (const id of ['floor','state','mode','tapes']) {
    const list = $(id), value = id === 'tapes' ? S.tape : S[id];
    for (const [i,b] of [...list.children].entries()) {
      b.setAttribute('aria-pressed', b.dataset.v === value);
      if (b.dataset.v === value) list.style.setProperty('--step', 100*i+'%');
    }
  }

  $('eyes').hidden = S.mode !== 'walk'; $('people').setAttribute('aria-pressed', S.people); $('measure').setAttribute('aria-pressed', S.measuring); $('tapes').hidden = !S.measuring;
  $('clear').hidden = !meas.length; canvas.style.cursor = S.measuring ? 'crosshair' : 'grab'; panel();
}
const coarse = matchMedia('(pointer: coarse)').matches;
function setMode(m) {
  if (m === S.mode || !cur) return;
  const from = S.mode; dissolveIf(m === 'walk' || from === 'walk'); if (from === '3d') saved3d = settled ? { ...goal } : null;
  stopSweep(); S.mode = m; arrange(); press();
  if (m === 'walk') startWalk(); else aim(m === '3d' && saved3d ? saved3d : home(), from === 'walk'); placePeople();
  hint(S.measuring ? '' : m === 'walk' ? (coarse ? 'Drag to look. Tap the floor to walk there.' : 'Drag to look. Click the floor or use arrow keys to walk.') : '', 6000);
}
const dissolveIf = c => { if (c) dissolve(); };
function startWalk() { const [x, y, r] = cur.meta.eye; Object.assign(eye, { x, y, z: groundAt(x, y), yaw: Math.PI/2 - r * RAD, pitch: cur.outside ? .02 : -.10, to: null }); redraw(); }
let hintT; function hint(text, ms) { clearTimeout(hintT); $('hint').textContent = text; $('hint').classList.toggle('off', !text); if (text && ms) hintT = setTimeout(() => $('hint').classList.add('off'), ms); }

// Selections stay local to this project and schema.
let picks = {};
try {
  const saved = JSON.parse(localStorage.getItem(prefix));
  if (saved && typeof saved === 'object' && !Array.isArray(saved)) picks = saved;
} catch { /* optional storage */ }

function choiceOf(meta, g) { const o = meta.options?.[g], c = picks[g]?.choice; return o && (o.choices.some(q => q.id === c) ? c : o.default); }
function chosen(st, m) { if (!m.userData.opt) return true; return m.userData.opt.split('&').every(t => { const [g, c] = t.split(':'); return choiceOf(st.meta, g) === c; }); }   // 'g1:c1&g2:c2': a finish inside a geometry choice

function changed() {                                 // a choice changed, here or elsewhere: show it, and what can now be walked on
  clearHover();
  arrange(); if (cur) { clearOfFurniture(); placePeople(); dropProbes(scanOn() ? null : cur); } panel(); redraw();
}
function nearestFree(x, y) { for (let r = .08; r < 2; r += .08) for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12, q = [x + r * Math.cos(a), y + r * Math.sin(a)]; if (canStand(...q)) return q; } return null; }
function clearOfFurniture() {                        // whoever now stands inside a piece steps out of it
  if (inFurniture(cur.meta, eye.x, eye.y) || inDoor(cur.meta, eye.x, eye.y)) { const q = nearestFree(eye.x, eye.y); if (q) [eye.x, eye.y] = q; eye.to = null; }
  for (const p of Object.values(people)) { const at = whereIs(p); if (inFurniture(cur.meta, at[0], at[1]) || inDoor(cur.meta, at[0], at[1])) { const q = nearestFree(at[0], at[1]); if (q) [at[0], at[1]] = q; } }
}
function pickChoice(g, choice) {
  if (choiceOf(cur.meta,g) === choice) return;
  picks[g] = {choice};
  try { localStorage.setItem(prefix, JSON.stringify(picks)); } catch { /* optional storage */ }
  changed();
}

const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
let built = '', open = false;
function openPanel(on) { open = on; panel(); if (on) $('shut').focus(); else if (!$('tab').hidden) $('tab').focus(); }
function panel() {

  syncPicker();
  const groups = cur && !cur.outside && !scanOn() ? Object.entries(cur.meta.options || {}) : [];
  $('tab').hidden = !cur || open; $('panel').hidden = !cur || !open; $('tab').setAttribute('aria-expanded', open);
  if (!cur) return;
  $('people').hidden = !config.figures || scanOn();
  $('grass').hidden = !GRASS || scanOn() || !lawnState();
  $('beams').hidden = !HDR || scanOn() || cur.outside || !cur.meta.directional;
  $('changes').hidden = !groups.length;
  const key = [cur.key,...groups.map(g => g[0])].join(':');
  if (key !== built) {
    built = key; const rooms = new Map();         // choices under the name of the room they're in
    for (const [g, o] of groups) { const r = roomOfGroup(g); if (!rooms.has(r)) rooms.set(r, []); rooms.get(r).push([g, o]); }
    $('choices').replaceChildren(...[...rooms].flatMap(([r, list]) => [make('h3', 'sub', r), ...list.map(([g, o]) => {
      const s = make('section'), label = make('label'), pick = make('select'); s.dataset.group = g; label.htmlFor = pick.id = 'opt-' + g; label.textContent = o.label;
      for (const c of o.choices) { const q = make('option', '', c.label); q.value = c.id; pick.append(q); }
      pick.addEventListener('change', () => pickChoice(g, pick.value));
      const head = make('div','head'); head.append(label); s.append(head,pick); return s;
    })]));
  }
  edges();
  for (const s of $('choices').querySelectorAll('section')) s.querySelector('select').value = choiceOf(cur.meta,s.dataset.group);

}
// The room a choice sits in: the middle of its pieces (any choice's), inside one of the floor's room outlines.
function roomOfGroup(g) {
  const box = new T.Box3(), b = new T.Box3();
  for (const m of cur.opts) if (m.isMesh && m.userData.opt.split('&').some(t => t.startsWith(g + ':'))) { m.updateWorldMatrix(true, false); m.geometry.computeBoundingBox(); box.union(b.copy(m.geometry.boundingBox).applyMatrix4(m.matrixWorld)); }
  if (box.isEmpty()) return 'Other';
  const c = box.getCenter(new T.Vector3()), x = c.x, y = -c.z;        // world back to plan (W(x, y, z) = (x, z, -y))
  return cur.meta.rooms?.find(r => r.poly && inside(r.poly, x, y))?.name || 'Other';
}
// A soft fade at the top and bottom of the choices when there is more to scroll to.
function edges() { const e = $('groups'); e.classList.toggle('up', e.scrollTop > 1); e.classList.toggle('down', e.scrollTop + e.clientHeight < e.scrollHeight - 1); }
$('groups').addEventListener('scroll', edges, { passive: true }); new ResizeObserver(edges).observe($('groups'));
$('tab').addEventListener('click', () => openPanel(true)); $('shut').addEventListener('click', () => openPanel(false));
// ---------------------------------------------------------------- options on the model
const pins = $('pins'), chip = $('chip'), picker = $('picker'), changes = $('changes');
let showPins = true, optionView = '', items = [], pixels, activePin, hoverGroups;
try { showPins = localStorage.getItem(prefix+'.changes') !== 'off'; } catch { /* storage may be off */ }
// Introduce the dots once, only when a choice is actually in view.
let seenPins = false;
try { seenPins = localStorage.getItem(prefix+'.pinsSeen') === 'yes'; } catch {}
function introducePins() {
  if (seenPins || !showPins || open || !pins.childElementCount) return;
  seenPins = true;
  try { localStorage.setItem(prefix+'.pinsSeen', 'yes'); } catch {}
  const tip = coarse ? 'Tap a blue dot to try another option.' : 'Hover over a blue dot to see what you can change.';
  hint(tip, 8000);
  function dismiss() {
    if ($('hint').textContent === tip) hint('');
    removeEventListener('pointerdown', dismiss, true);
    removeEventListener('keydown', dismiss, true);
  }
  addEventListener('pointerdown', dismiss, true);
  addEventListener('keydown', dismiss, true);
}
changes.setAttribute('aria-pressed', showPins);
changes.addEventListener('click', () => {
  showPins = !showPins;
  try { localStorage.setItem(prefix+'.changes', showPins ? 'on' : 'off'); } catch { /* storage may be off */ }
  changes.setAttribute('aria-pressed', showPins);
  pins.hidden = !showPins;
});
const canPick = () => cur && cur.key === keyNow() && !cur.outside && !scanOn() && !S.measuring && cur.opts.length;
const optionText = (groups, short = false) => groups.map(g => {
  const o = cur.meta.options[g];
  const label = o.choices.find(c => c.id === choiceOf(cur.meta, g)).label;
  const brief = label.replace(/ \([^()]+\)$/, '');
  return o.label + ' · ' + (short && o.choices.filter(c => c.label.startsWith(brief)).length === 1 ? brief : label);
}).join('\n');

// Draw a small map of the visible choices once when the camera settles. A blank pixel is
// background or an occluder. Mouse moves then cost a lookup, even over complex furniture.
const optionRT = new T.WebGLRenderTarget(1, 1), idMaterials = [];
function resetPins() {
  optionView = ''; pins.replaceChildren(); redraw();
}
function optionAt(x, y) {
  if (!optionView || !canPick()) return;
  const { width, height } = optionRT;
  const col = Math.floor(x * width / innerWidth), row = height - 1 - Math.floor(y * height / innerHeight);
  return items[pixels[4 * (row * width + col)]]?.groups;
}
function mapOptions() {
  if (!canPick() || sweep || doorsMoving() || moved) {
    if (optionView || pins.childElementCount) resetPins();
    return;
  }
  const key = [cur.key, S.mode, innerWidth, innerHeight, ...cam.matrixWorld.elements, cam.fov].join();
  if (key === optionView) return;
  optionView = key;
  const width = innerWidth, height = innerHeight, scale = Math.min(1, 1024 / Math.max(width, height));
  const w = Math.max(1, Math.round(width * scale)), h = Math.max(1, Math.round(height * scale));
  optionRT.setSize(w, h);
  if (pixels?.length !== 4 * w * h) pixels = new Uint8Array(4 * w * h);
  const layer = new T.Scene(), ids = new Map();
  items = [null];
  function add(m) {
    const { opt, groups, glow, ground, glass, mirror } = m.userData;
    if (!m.visible || !m.isMesh || glow || ground || mirror || glass && !opt) return;
    if (opt && !ids.has(opt)) {
      ids.set(opt, items.length);
      items.push({ groups, x: 0, y: 0, count: 0, best: Infinity });
    }
    const id = ids.get(opt) || 0;
    const mat = idMaterials[id] ||= new T.MeshBasicMaterial({ color: new T.Color(id / 255, 0, 0) });
    const mesh = new T.Mesh(m.geometry, mat);
    mesh.matrixAutoUpdate = false; mesh.matrix.copy(m.matrixWorld);
    layer.add(mesh);
  }
  cur.g.children.forEach(add);
  for (const p of Object.values(people)) if (p.g.visible) add(p.m);
  const bg = gl.getClearColor(new T.Color()), alpha = gl.getClearAlpha();
  gl.setRenderTarget(optionRT); gl.setClearColor(0, 0); gl.render(layer, cam);
  gl.readRenderTargetPixels(optionRT, 0, 0, w, h, pixels);
  gl.setRenderTarget(null); gl.setClearColor(bg, alpha);

  // The point on the item nearest its visible centre, even for a hollow shape.
  for (let i = 0; i < w * h; i += 1) {
    const a = items[pixels[4 * i]];
    if (a) { a.x += i % w; a.y += Math.floor(i / w); a.count++; }
  }
  // Keep dots off the fixed controls and room/height labels. Keep the original
  // IDs under these overlays for direct picking when they fade or move.
  const margin = coarse ? 22 : 13;
  const avoid = [...document.querySelectorAll('#floor, #mode, #tab, #dock > *, .room, .who, .kept, #hint:not(.off):not(:empty)')]
    .filter(e => !e.hidden && e.style.visibility !== 'hidden').map(e => {
      const r = e.getBoundingClientRect(), pad = e.matches('.room, .who') ? 11 : margin;
      return { left: r.left - pad, right: r.right + pad, top: r.top - pad, bottom: r.bottom + pad };
    });
  const clear = (x, y) => x >= margin && x <= width - margin && y >= margin && y <= height - margin &&
    !avoid.some(r => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom);
  const visible = items.filter(a => a && a.count >= 5);
  for (const a of visible) { a.x /= a.count; a.y /= a.count; }
  for (let i = 0; i < w * h; i++) {
    const a = items[pixels[4 * i]]; if (!a) continue;
    const x = i % w, y = Math.floor(i / w), d = (a.x - x) ** 2 + (a.y - y) ** 2;
    if (d >= a.best) continue;
    const px = (x + .5) * width / w, py = (h - y - .5) * height / h;
    if (clear(px, py)) { a.best = d; a.px = px; a.py = py; }
  }
  const spots = [];
  for (const a of visible.sort((a, b) => b.count - a.count)) {
    if (!isFinite(a.best)) continue;
    const near = spots.find(b => Math.hypot(a.px - b.px, a.py - b.py) < (coarse ? 46 : 30) ||
      a.groups[0] === b.groups[0]);
    if (near) near.groups = [...new Set([...near.groups, ...a.groups])];
    else spots.push({ ...a });
  }
  pins.hidden = !showPins;
  const focused = document.activeElement.dataset.groups;
  pins.replaceChildren(...spots.map(({ groups, px, py }) => {
    const b = make('button', 'pin');
    b.dataset.groups = groups.join(' '); b.setAttribute('aria-label', optionText(groups));
    b.setAttribute('aria-haspopup', 'dialog'); b.setAttribute('aria-controls', 'picker');
    b.style.transform = `translate(${Math.round(px)}px,${Math.round(py)}px) translate(-50%,-50%)`;
    b.addEventListener('click', () => openPicker(groups, px, py, b));
    b.addEventListener('pointerenter', e => {
      if (!coarse && e.pointerType === 'mouse' && !drag && picker.hidden) showChip(groups, px, py);
    });
    b.addEventListener('pointerleave', leaveTarget);
    return b;
  }));
  introducePins();
  if (focused) ([...pins.children].find(b => b.dataset.groups === focused) || canvas).focus({ preventScroll: true });
}

function positionChoice(e, x, y) {
  const w = e.offsetWidth, h = e.offsetHeight, gap = e === chip ? 13 : 18;
  const above = y - h - gap, below = y + gap;
  const crowded = e === chip && [...document.querySelectorAll('.pin, .room')].some(b => {
    if (b.style.visibility === 'hidden') return false;
    const r = b.getBoundingClientRect();
    return r.width && r.right > x - w / 2 && r.left < x + w / 2 && r.top < y - gap && r.bottom > above;
  });
  const top = above < 8 || crowded && below + h < innerHeight - 8 ? below : above;
  const left = clamp(x - w / 2, 8, innerWidth - w - 8);
  e.style.left = left + 'px';
  e.style.setProperty('--anchor', (x - left) + 'px');
  e.style.top = clamp(top, 8, innerHeight - h - 8) + 'px';
  e.classList.toggle('below', top > y);
}
function showChip(groups, x, y) {
  if (hoverGroups?.join() === groups.join() && !chip.hidden) return;
  clearHover(); hoverGroups = groups; redraw();
  canvas.style.cursor = 'pointer'; chip.ariaLabel = chip.textContent = optionText(groups, true); chip.hidden = false;
  positionChoice(chip, x, y);
  chip.onclick = () => openPicker(groups, x, y);
}
function leaveTarget(e) {
  if (e.relatedTarget !== chip) clearHover();
}
chip.addEventListener('pointerleave', clearHover);
function syncPicker() {
  if (picker.hidden) return;
  if (!canPick()) return closePicker();
  for (const b of picker.querySelectorAll('button')) b.setAttribute('aria-pressed', b.value === choiceOf(cur.meta, b.dataset.group));
}
function openPicker(groups, x, y, pin) {
  if (!canPick()) return;
  eye.to = null; keys.clear(); clearHover(); activePin = pin;
  picker.replaceChildren(...groups.map(g => {
    const o = cur.meta.options[g], section = make('section'), title = make('h3', '', o.label);
    title.id = 'pick-' + g; section.setAttribute('role', 'group'); section.setAttribute('aria-labelledby', title.id); section.append(title);
    for (const c of o.choices) {
      const b = make('button', '', c.label); b.dataset.group = g; b.value = c.id;
      b.onclick = () => { closePicker(true); pickChoice(g, c.id); };
      section.append(b);
    }
    return section;
  }));
  picker.hidden = false; syncPicker(); positionChoice(picker, x, y);
  picker.scrollTop = 0; picker.querySelector('[aria-pressed=true]').focus({ preventScroll: true });
}
function closePicker(restore = false) {
  if (picker.hidden) return;
  picker.hidden = true;
  if (restore) (activePin?.isConnected ? activePin : canvas).focus({ preventScroll: true });
  activePin = null;
}
for (const event of ['focusin', 'pointerdown']) addEventListener(event, e => {
  if (!picker.contains(e.target)) closePicker();
}, true);
addEventListener('resize', () => closePicker());
picker.addEventListener('keydown', e => {
  e.stopPropagation();
  if (e.key === 'Escape') return closePicker(true);
  const buttons = [...picker.querySelectorAll('button')], i = buttons.indexOf(e.target);
  const next = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: buttons.length - 1 }[e.key];
  if (next != null) { e.preventDefault(); buttons[(next + buttons.length) % buttons.length].focus(); }
});

// ---------------------------------------------------------------- picking: draw world position into one float pixel
const pickRT = new T.WebGLRenderTarget(1, 1, { type: T.FloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
const pickMat = new T.ShaderMaterial({ clipping: true, clippingPlanes: scanMat.clippingPlanes, vertexShader: `#include <clipping_planes_pars_vertex>\nvarying vec3 wp;void main(){vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;vec4 mvPosition=viewMatrix*w;gl_Position=projectionMatrix*mvPosition;\n#include <clipping_planes_vertex>\n}`, fragmentShader: '#include <clipping_planes_pars_fragment>\nvarying vec3 wp;void main(){\n#include <clipping_planes_fragment>\ngl_FragColor=vec4(wp,1.);}' });
const normMat = new T.ShaderMaterial({ clipping: true, clippingPlanes: scanMat.clippingPlanes, vertexShader: pickMat.vertexShader, fragmentShader: '#include <clipping_planes_pars_fragment>\nvarying vec3 wp;void main(){\n#include <clipping_planes_fragment>\nvec3 n=normalize(cross(dFdx(wp),dFdy(wp)));if(dot(n,cameraPosition-wp)<0.)n=-n;gl_FragColor=vec4(n,1.);}' });   // the face's own normal, toward the viewer
function pick(px, py) { const b = gpuRead(pickMat, cam, px, py); return b && new T.Vector3(b[0], b[1], b[2]); }
function gpuRead(mat, camera, px, py) {                // one pixel of what camera sees: under the pointer, or (no px) the centre
  const off = [], hide = o => { if (o.visible) { o.visible = false; off.push(o); } };
  for (const p of Object.values(people)) hide(p.g); hide(cur.beams); hide(sky); hide(lines);
  for (const o of ready.values()) if (!cur.outside && o !== cur) hide(o.g);
  cur.g.children.forEach(m => { if (m.userData.ground || m.userData.glow || m.userData.mirror || m.userData.glass) hide(m); });
  if (px != null) camera.setViewOffset(innerWidth, innerHeight, px, py, 1, 1); scene.overrideMaterial = mat; gl.setRenderTarget(pickRT); gl.setClearColor(0, 0); gl.clear(); gl.render(scene, camera); const b = new Float32Array(4); gl.readRenderTargetPixels(pickRT, 0, 0, 1, 1, b);
  gl.setRenderTarget(null); scene.overrideMaterial = null; if (px != null) camera.clearViewOffset(); ground_(); off.forEach(o => o.visible = true);
  return b[3] ? b : null; // hover: an offscreen pick alone needn't restart frame accumulation
}

// ---------------------------------------------------------------- measuring
// Surfaces: point at a wall or surface, the distance straight out to what it faces; after a click, a click on another
// surface parallel to the first measures to that one instead (past whatever stands between).  Points: any two points.  With a mouse, a live preview follows the pointer.  A kept
// measurement is a group: its lines, dots, label and the surfaces it runs between; click its label to pick it, then delete it.
const lines = new T.Group(); scene.add(lines); let tape = [], start = null, overlayDirty = false, meas = [], unfinished = null, chosen_ = null, startLit = [];
const ghost = { objs: [], tags: [] }, TAPEHINT = { across: coarse ? 'Tap a surface to measure across' : 'Point at a surface to measure across. Click to keep it.', points: 'Pick two points' };
const tapeHint = () => TAPEHINT[S.tape];
const BLUE = 0x1f5fe0, thick = (linewidth, color, o = {}) => new LineMaterial({ linewidth, color, depthTest: false, transparent: true, ...o });
const LM = { edge: thick(7, 0xffffff, { opacity: .9 }), line: thick(3.5, BLUE), ghostEdge: thick(6, 0xffffff, { opacity: .7 }), ghost: thick(3, BLUE, { dashed: true, dashSize: .08, gapSize: .05 }), wall: thick(10, BLUE, { opacity: .45 }), pick: thick(5, 0xffffff), picked: thick(4.5, 0xf08a00) };
const fillMat = new T.MeshBasicMaterial({ color: BLUE, transparent: true, opacity: .2, depthTest: false, side: T.DoubleSide });
const sizeLines = () => { for (const m of Object.values(LM)) m.resolution.set(innerWidth, innerHeight); }; sizeLines(); addEventListener('resize', sizeLines);
function drop(o) { lines.remove(o); o.geometry.dispose(); }
function clearGhost() { ghost.objs.forEach(drop); ghost.tags.forEach(t => { t.e.remove(); tags.delete(t); }); ghost.objs = []; ghost.tags = []; }
function clearTape() { clearGhost(); tape.forEach(t => { t.e.remove(); tags.delete(t); }); tape = []; meas = []; unfinished = null; chosen_ = null; startLit = []; start = null; follow = null; lines.clear(); press(); redraw(); }
function mark(p) { const d = tag('dot', ''); d.p = p; d.on = true; tape.push(d); (unfinished ||= { objs: [], tags: [], surfs: [] }).tags.push(d); return d; }
function line2(a, b, mat, into) { const g = new LineGeometry(); g.setPositions([a.x, a.y, a.z, b.x, b.y, b.z]); const l = new Line2(g, mat); l.computeLineDistances(); l.renderOrder = 9; lines.add(l); into.push(l); return l; }
function segment(a, b, ghostly) {                       // a white edge under the blue, so it reads on any floor
  const into = ghostly ? ghost.objs : (unfinished ||= { objs: [], tags: [], surfs: [] }).objs;
  line2(a, b, ghostly ? LM.ghostEdge : LM.edge, into); return line2(a, b, ghostly ? LM.ghost : LM.line, into);
}
function highlight(s, into) {                           // the surface a measurement starts or ends on
  if (s.wall) {                                         // a wall face: along its cut top, and down its face to the floor
    const [ax, ay, bx, by] = s.wall, top = s.p.y, low = W(ax, ay, 0).y + .01, a = new T.Vector3(ax, top, -ay), b = new T.Vector3(bx, top, -by);
    line2(a, b, LM.wall, into);
    const g = new T.BufferGeometry().setFromPoints([new T.Vector3(ax, low, -ay), new T.Vector3(bx, low, -by), b, new T.Vector3(ax, low, -ay), b, a]);
    const m = new T.Mesh(g, fillMat); m.renderOrder = 8; lines.add(m); into.push(m); return;
  }
  const u = new T.Vector3(), v = new T.Vector3(); u.crossVectors(s.n, Math.abs(s.n.y) > .9 ? new T.Vector3(1, 0, 0) : new T.Vector3(0, 1, 0)).normalize(); v.crossVectors(s.n, u);
  const c = s.p.clone().addScaledVector(s.n, .004), q = (i, j) => c.clone().addScaledVector(u, i * .2).addScaledVector(v, j * .2);
  const g = new T.BufferGeometry().setFromPoints([q(-1, -1), q(1, -1), q(1, 1), q(-1, -1), q(1, 1), q(-1, 1)]), m = new T.Mesh(g, fillMat); m.renderOrder = 8; lines.add(m); into.push(m);
  for (const [a, b] of [[q(-1, -1), q(1, -1)], [q(1, -1), q(1, 1)], [q(1, 1), q(-1, 1)], [q(-1, 1), q(-1, -1)]]) line2(a, b, LM.wall, into);
}
function lay(a, b, surfs = []) {                        // a kept measurement: the line, its length, and what it spans
  segment(a, b);
  const t = tag('tape kept', ''), pick = make('button', 'distance', format(a.distanceTo(b))), del = make('button', 'del');
  pick.setAttribute('aria-pressed', false);
  del.setAttribute('aria-label', 'Delete this measurement');
  del.innerHTML = `<svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <path d="M2.5 5h15M7 5V2h6v3M4.5 5l1 13h9l1-13M8 8v6m4-6v6"/></svg>Delete`;
  t.e.append(pick, del);
  t.p = a.clone().lerp(b, .5); t.on = true; t.len = a.distanceTo(b); tape.push(t);
  const g = unfinished; unfinished = null; g.tags.push(t); g.surfs = surfs; g.label = t; g.lit = []; meas.push(g);
  g.pick = pick;
  pick.addEventListener('click', () => choose(chosen_ === g ? null : g));
  del.addEventListener('click', () => unmeasure(g));
  return t;
}
function choose(g) {                                    // the picked measurement: bolder, its surfaces lit, a delete button
  if (chosen_) {
    chosen_.label.e.classList.remove('sel');
    chosen_.pick.setAttribute('aria-pressed', false);
    chosen_.lit.forEach(drop); chosen_.lit = [];
    for (const o of chosen_.objs) if (o.material === LM.picked) o.material = LM.line;
  }
  clearGhost(); chosen_ = g;
  if (g) {
    hint('');
    g.label.e.classList.add('sel');
    g.pick.setAttribute('aria-pressed', true);
    g.surfs.forEach(s => highlight(s, g.lit));
    for (const o of g.objs) if (o.material === LM.line) o.material = LM.picked;
  }
  overlayDirty = true; placeTags();
}
function unmeasure(g) {
  if (g.label.e.contains(document.activeElement)) $('measure').focus({ preventScroll: true });
  g.objs.forEach(drop); g.lit.forEach(drop); g.tags.forEach(t => { t.e.remove(); tags.delete(t); tape.splice(tape.indexOf(t), 1); });
  meas.splice(meas.indexOf(g), 1); if (chosen_ === g) chosen_ = null; press(); overlayDirty = true;
}
function axisSnap(from, p) { const d = p.clone().sub(from), L = d.length(); for (const k of ['x', 'y', 'z']) if (Math.abs(d[k]) > L * .9945) { const q = p[k]; p = from.clone(); p[k] = q; break; } return p; }
function measureAt(p) {
  if (!start) { start = p; mark(p); hint('Pick the second point'); } else { p = axisSnap(start, p); mark(p); lay(start, p); start = null; hint(tapeHint()); }
  press(); redraw();
}
// A surface under the pointer: {p, n} in world, n facing the viewer.  In the plan and 3D views a wall shows only its cut
// top, so a pick on or near one snaps to the wall's face in plan (s.wall), where the facing wall is found in plan too.
function surfaceAt(px, py) {
  const p = pick(px, py); if (!p) return null;
  const b = gpuRead(normMat, cam, px, py), n = b && new T.Vector3(b[0], b[1], b[2]); if (!n || !(n.lengthSq() > .5)) return null;
  if (S.mode === 'plan' || flat() && Math.abs(n.y) > .7) { const w = wallNear(p); if (w) return w; }   // from above, a wall near the pointer wins over what stands by it
  for (const k of ['x', 'y', 'z']) if (Math.abs(n[k]) > .9986) { n.set(0, 0, 0); n[k] = Math.sign(b[['x', 'y', 'z'].indexOf(k)]); }   // square to the house within 3°
  return { p, n: n.normalize() };
}
function wallNear(p, fixed) {
  const walls = cur.meta.walls; if (!walls) return null;
  const a = p.clone().project(cam), b = p.clone().add(new T.Vector3(.1, 0, 0)).project(cam), perM = Math.hypot((b.x - a.x) * innerWidth / 2, (b.y - a.y) * innerHeight / 2) / .1;
  const x = p.x, y = -p.z, tol = fixed || Math.min(.5, 16 / Math.max(perM, 1)); let best = null;
  for (const poly of walls) for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, ay] = poly[j], [bx, by] = poly[i], u = bx - ax, v = by - ay, L2 = u * u + v * v; if (L2 < 1e-6) continue;
    const t = clamp(((x - ax) * u + (y - ay) * v) / L2, 0, 1), qx = ax + t * u, qy = ay + t * v, d = Math.hypot(x - qx, y - qy);
    if (d < tol && (!best || d < best.d)) best = { d, poly, qx, qy, nx: v / Math.sqrt(L2), ny: -u / Math.sqrt(L2), seg: [ax, ay, bx, by] };
  }
  if (!best) return null; let { qx, qy, nx, ny } = best; if (inside(best.poly, qx + nx * .01, qy + ny * .01)) { nx = -nx; ny = -ny; }   // the face looks out of the wall
  return { p: new T.Vector3(qx, p.y, -qy), n: new T.Vector3(nx, 0, -ny), wall: best.seg };
}
const laser = new T.PerspectiveCamera(.5, 1, .002, 60);
function across(s) {                                    // the point straight out from a surface where it meets the next one
  if (s.wall) {
    const x = s.p.x, y = -s.p.z, dx = s.n.x, dy = -s.n.z; let tmin = Infinity;
    for (const poly of cur.meta.walls) for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
      const [ax, ay] = poly[j], [bx, by] = poly[i], ex = bx - ax, ey = by - ay, den = dx * ey - dy * ex; if (Math.abs(den) < 1e-9) continue;
      const t = ((ax - x) * ey - (ay - y) * ex) / den, u = ((ax - x) * dy - (ay - y) * dx) / den; if (t > .005 && u >= 0 && u <= 1 && t < tmin) tmin = t;
    }
    if (!(tmin < 40)) return null; const p = new T.Vector3(x + dx * tmin, s.p.y, -(y + dy * tmin)); return { p, s: wallNear(p, .02) || { p, n: s.n.clone().negate() } };
  }
  laser.position.copy(s.p).addScaledVector(s.n, .003); laser.up.set(Math.abs(s.n.y) > .9 ? 1 : 0, Math.abs(s.n.y) > .9 ? 0 : 1, 0); laser.lookAt(laser.position.clone().add(s.n)); laser.updateMatrixWorld();
  const b = gpuRead(pickMat, laser); if (!b) return null; const p = new T.Vector3(b[0], b[1], b[2]); return { p, s: { p, n: s.n.clone().negate() } };
}
function gap(a, b) { if (Math.abs(a.n.dot(b.n)) < .9976) return null; return a.p.clone().addScaledVector(a.n, b.p.clone().sub(a.p).dot(a.n)); }   // parallel within 4°
// After a kept Surfaces measurement, a click on a surface parallel to where it started measures to that one instead.
let follow = null;                                      // {s, g}: the start surface and the measurement it made
const another = (a, b) => Math.abs(a.n.dot(b.n)) > .9976 && Math.abs(b.p.clone().sub(a.p).dot(a.n)) > .02;   // parallel, and not the same face
function measureClick(px, py) {
  if (S.tape === 'points') { const p = pick(px, py); if (p) measureAt(p); return; }
  const s = surfaceAt(px, py); clearGhost();
  if (!s) { follow = null; hint(flat() ? 'Point at a wall' : 'Point at a wall or surface'); return; }
  if (follow && meas.includes(follow.g) && another(follow.s, s)) {
    const a = follow.s, e = gap(a, s); unmeasure(follow.g); follow = null; mark(a.p); mark(e); lay(a.p, e, [a, s]); hint(tapeHint());
  } else {
    const e = across(s); if (!e) { follow = null; hint('Nothing straight across from there'); return; }
    mark(s.p); mark(e.p); lay(s.p, e.p, [s, e.s]); follow = { s, g: meas.at(-1) }; hint(coarse ? 'Tap a parallel surface to change the end' : 'Click a parallel surface to change the end', 4500);
  }
  press(); redraw();
}
function ghostTag(cls, p, text) { const t = tag(cls + ' ghost', text); t.p = p; t.on = true; ghost.tags.push(t); }
function preview(px, py) {                              // what a click here would measure
  clearGhost(); overlayDirty = true; if (!S.measuring || !cur) return;
  if (S.tape === 'points') { const p = pick(px, py); if (!p) return; if (start) { const q = axisSnap(start, p); segment(start, q, true); ghostTag('tape', start.clone().lerp(q, .5), format(start.distanceTo(q))); } ghostTag('dot', p, ''); return; }
  const s = surfaceAt(px, py); if (!s) return; ghostTag('dot', s.p, ''); highlight(s, ghost.objs);   // the surface it snapped to
  if (follow && meas.includes(follow.g) && another(follow.s, s)) {   // measuring from the last start surface to this one instead
    const a = follow.s, e = gap(a, s); highlight(a, ghost.objs); segment(a.p, e, true); ghostTag('tape', a.p.clone().lerp(e, .5), format(a.p.distanceTo(e))); return;
  }
  const hit = across(s); if (!hit) return; highlight(hit.s, ghost.objs);
  segment(s.p, hit.p, true); ghostTag('tape', s.p.clone().lerp(hit.p, .5), format(s.p.distanceTo(hit.p)));
}
let previewFrame = 0;
function previewSoon(x, y) {
  cancelAnimationFrame(previewFrame);
  previewFrame = requestAnimationFrame(() => preview(x, y));
}

// ---------------------------------------------------------------- input
const ray = new T.Raycaster(), ptr = new Map(), keys = new Set(); let drag = null;
const cast = (px, py) => { ray.setFromCamera(new T.Vector2(px / innerWidth * 2 - 1, 1 - py / innerHeight * 2), cam); return ray.ray; };
function floorAt(px, py) {                           // where the pointer meets the floor or the ground
  const r = cast(px, py); let h = 0, p = null;
  for (let i = 0; i < (cur.meta.hf ? 6 : 1); i++) { const t = (h - r.origin.y) / r.direction.y; if (!(t >= 0)) return null; p = r.at(t, new T.Vector3()); h = groundAt(p.x, -p.z); }
  return [p.x, -p.z];
}
const screen2 = q => [(q.x + 1) / 2 * innerWidth, (1 - q.y) / 2 * innerHeight];
function personAt(px, py) {
  let best = null, bd = innerWidth < 760 ? 30 : 20;
  for (const p of Object.values(people)) { if (!p.g.visible) continue; let d;

    { const a = p.g.position.clone().project(cam), b = p.g.position.clone().setY(p.g.position.y + p.h).project(cam), [ax, ay] = screen2(a), [bx, by] = screen2(b); if (a.z > 1) continue;
      const t = clamp(((px - ax) * (bx - ax) + (py - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2 + 1e-6), 0, 1), wide = Math.hypot(ax - bx, ay - by) * .15; d = Math.hypot(px - ax - t * (bx - ax), py - ay - t * (by - ay)) - wide; }
    if (d < bd) { bd = d; best = p; } }
  return best;
}
const flat = () => S.mode === '3d' || S.mode === 'plan';
// hover: use the same targets and priority as pointerdown. Only the latest mouse position needs a pick.
const hoverLabel = document.createElement('div');
hoverLabel.id = 'hover'; hoverLabel.hidden = true; $('labels').append(hoverLabel);
let hoverLight = null, hoverPending = false, hoverX, hoverY, hoverSince;
function clearHover() {
  hoverPending = false;
  if (!hoverLight && !hoverGroups) return;
  hoverGroups = null; chip.hidden = true;
  hoverLight = null; hoverLabel.hidden = true; canvas.style.cursor = S.measuring ? 'crosshair' : 'grab'; redraw();
}
function stepHover(t, doorMoved) {
  if (!hoverPending && !hoverLight && !hoverGroups) return;
  if (drag || S.measuring || keys.size || !picker.hidden || cur.key !== keyNow()) return clearHover();
  if (sweep || doorMoved || (flat() ? KEYS.some(k => view[k] !== goal[k]) : eye.to)) {
    if (hoverLight || hoverGroups) clearHover();
    return;
  }
  if (hoverPending) {
    hoverPending = false;
    const who = flat() && personAt(hoverX, hoverY), id = !who && doorAt(hoverX, hoverY);
    const mesh = who ? who.m : id && cur.doors[id]?.[0];
    const groups = !mesh && optionAt(hoverX, hoverY);
    if (groups) return showChip(groups, hoverX, hoverY);
    if (hoverGroups) clearHover();
    if (!mesh) return clearHover();
    const light = mesh.material.uniforms.hovered;
    if (light !== hoverLight) {
      hoverLight = light; hoverSince = t; redraw();
      canvas.style.cursor = who ? 'grab' : 'pointer';
      hoverLabel.hidden = true;
      hoverLabel.textContent = who ? 'Drag to move' : blockedDoor(cur.meta.doors[id]) ? 'Furniture is in the way' : doorWants(cur.meta, id) > .02 ? 'Close door' : 'Open door';
    }
  } else if (hoverGroups || !hoverLabel.hidden) return;
  if (t - hoverSince < 150) return;
  hoverLabel.hidden = false;
  const w = hoverLabel.offsetWidth, h = hoverLabel.offsetHeight;
  const x = hoverX + w + 24 > innerWidth ? hoverX - w - 14 : hoverX + 14;
  const y = hoverY + h + 30 > innerHeight ? hoverY - h - 12 : hoverY + 20;
  hoverLabel.style.transform = `translate(${Math.max(6, x)}px,${Math.max(6, y)}px)`;
}
function drawView() {                                 // hover: only the main camera sees the tint, never mirrors or probe captures
  const lit = hoverGroups && cur.opts.filter(m => m.visible && m.userData.groups?.some(g => hoverGroups.includes(g)));
  if (lit) for (const m of lit) m.material.uniforms.hovered.value = .72;
  if (hoverLight) hoverLight.value = 1;
  gl.render(scene, cam);
  if (hoverLight) hoverLight.value = 0;
  if (lit) for (const m of lit) m.material.uniforms.hovered.value = 0;
}
canvas.addEventListener('pointerleave', e => {
  leaveTarget(e);
  if (S.measuring) { cancelAnimationFrame(previewFrame); clearGhost(); overlayDirty = true; }
});
addEventListener('blur', clearHover);
addEventListener('resize', clearHover);
function grab(e) {
  clearHover();
  stopSweep(); canvas.setPointerCapture(e.pointerId); ptr.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (ptr.size > 1 || !cur) { drag = { kind: 'two' }; return; }
  const pin = e.target.closest('.pin');
  if (pin) e.preventDefault(); // pointerup handles the tap after deciding whether this was a drag
  const who = flat() && !S.measuring && personAt(e.clientX, e.clientY); drag = { kind: who ? 'person' : !flat() ? 'look' : S.mode === 'plan' || e.button === 2 || e.shiftKey ? 'pan' : 'turn', who, pin, moved: 0 };
  if (who) { const f = floorAt(e.clientX, e.clientY), at = whereIs(who); drag.off = f ? [at[0] - f[0], at[1] - f[1]] : [0, 0]; } canvas.style.cursor = S.measuring ? 'crosshair' : 'grabbing';
}
canvas.addEventListener('pointerdown', grab);
pins.addEventListener('pointerdown', grab);
canvas.addEventListener('pointermove', e => {
  const p = ptr.get(e.pointerId);
  if (!p) {
    if (e.pointerType === 'mouse' && !coarse && !e.buttons && cur && !S.measuring) {
      hoverX = e.clientX; hoverY = e.clientY; hoverPending = true;
    }
    if (e.pointerType === 'mouse' && !e.buttons && cur && S.measuring) previewSoon(e.clientX, e.clientY);
    return;
  }
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  if (ptr.size === 2) { const [a, b] = [...ptr.values()], d0 = Math.hypot(a.x - b.x, a.y - b.y); p.x = e.clientX; p.y = e.clientY; const d1 = Math.hypot(a.x - b.x, a.y - b.y); if (flat() && cur) { zoom(d0 / Math.max(d1, 1)); pan(dx / 2, dy / 2); redraw(); } return; }
  p.x = e.clientX; p.y = e.clientY; if (!drag || !cur) return; drag.moved += Math.abs(dx) + Math.abs(dy); const k = drag.kind; if (drag.moved < 4) return;
  if (k === 'turn') { goal.th -= dx * .006; goal.ph = clamp(goal.ph - dy * .005, .12, maxTilt()); settled = true; } else if (k === 'pan') pan(dx, dy);
  else if (k === 'look') { const s = cam.fov / innerHeight * RAD * 1.15; eye.yaw += dx * s; eye.pitch = clamp(eye.pitch + dy * s, -1.35, 1.35); }
  else if (k === 'person') { const f = floorAt(e.clientX, e.clientY), at = whereIs(drag.who); if (f) { const x = f[0] + drag.off[0], y = f[1] + drag.off[1]; if (canStand(x, y)) { at[0] = x; at[1] = y; } else if (canStand(x, at[1])) at[0] = x; else if (canStand(at[0], y)) at[1] = y; placePeople(); } }
  redraw();
});
const lift = e => {
  if (drag?.moved) redraw();
  const had = ptr.delete(e.pointerId), d = drag; if (!had) return; if (!ptr.size) { drag = null; if (d?.kind === 'person') placePeople(); } canvas.style.cursor = S.measuring ? 'crosshair' : 'grab'; if (!d || !cur || d.kind === 'two' || d.moved > 6 || e.type === 'pointercancel') return;
  if (S.measuring) { if (chosen_) choose(null); measureClick(e.clientX, e.clientY); return; }
  if (d.pin && e.button === 0) { d.pin.click(); return; }
  const door = d.kind !== 'person' && e.button === 0 && doorAt(e.clientX, e.clientY); if (door) { toggleDoor(door); return; }
  const groups = d.kind !== 'person' && e.button === 0 && optionAt(e.clientX, e.clientY);
  if (groups) return openPicker(groups, e.clientX, e.clientY);
  if (S.mode === 'walk') { const p = pick(e.clientX, e.clientY); if (p && p.y - groundAt(p.x, -p.z) < .35) { eye.to = [p.x, -p.z]; hint(''); } }
};
canvas.addEventListener('pointerup', lift); canvas.addEventListener('pointercancel', lift); canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('dblclick', e => { if (S.measuring || !flat() || !cur || doorAt(e.clientX, e.clientY) || optionAt(e.clientX, e.clientY)) return; const p = pick(e.clientX, e.clientY); if (p) { settled = true; aim({ x: p.x, y: -p.z, half: Math.max(1.6, goal.half * .5) }); } });
function wheelView(e) {
  clearHover(); closePicker(); e.preventDefault();
  if (!cur || S.mode === 'walk') return;
  stopSweep(); const f = Math.exp(clamp(e.deltaY * (e.deltaMode ? 20 : 1), -120, 120) * (e.ctrlKey ? .01 : .0022));
  zoom(f, e.clientX, e.clientY);
}
for (const target of [canvas, pins, chip]) target.addEventListener('wheel', wheelView, { passive: false });
addEventListener('keydown', e => {
  const k = e.key; if (e.target.closest?.('#panel') || e.target.id === 'tab' && k === 'Escape' && open) { if (k === 'Escape') openPanel(false); return; }
  if (chosen_ && (k === 'Delete' || k === 'Backspace')) { e.preventDefault(); unmeasure(chosen_); return; }
  if (k === 'Escape' && chosen_) { if (e.target.matches('.del')) chosen_.pick.focus(); choose(null); return; }
  if (k === 'Escape' && S.measuring) { S.measuring = false; hint(''); clearTape(); }
  if (!cur) return;
  if (k.startsWith('Arrow') || 'wasdWASD'.includes(k)) { keys.add(k.toLowerCase()); if (k.startsWith('Arrow')) e.preventDefault(); if (!flat()) hint(''); redraw(); } else if (k === '+' || k === '=') zoom(.85); else if (k === '-') zoom(1.18);
});
addEventListener('keyup', e => { if (keys.delete(e.key.toLowerCase())) redraw(); }); addEventListener('blur', () => keys.clear());
const onPick = (id, f) => $(id).addEventListener('click', e => { const b = e.target.closest('button'); if (b) f(b.dataset.v); });
onPick('floor', x => { if (x === S.floor && cur) return; S.floor = x; versions(); show(); });
onPick('state', x => { if (x !== S.state || !cur) { S.state = x; show(); } }); onPick('mode', setMode);
$('home').addEventListener('click', () => {
  stopSweep(); saved3d = null; settled = false; openPanel(false);
  if (S.mode === 'walk') startWalk(); else aim(home());
});
$('people').addEventListener('click', () => { S.people = !S.people; press(); placePeople(); });
function cancelPoint() {
  if (unfinished) {
    unfinished.objs.forEach(drop);
    unfinished.tags.forEach(t => { t.e.remove(); tags.delete(t); tape.splice(tape.indexOf(t), 1); });
    unfinished = null;
  }
  startLit.forEach(drop); startLit = []; start = null; follow = null;
  clearGhost(); overlayDirty = true;
}
$('measure').addEventListener('click', () => {
  S.measuring = !S.measuring;
  if (!S.measuring) cancelPoint();
  hint(S.measuring ? tapeHint() : ''); press();
});
$('clear').addEventListener('click', () => {
  $('measure').focus({ preventScroll: true });
  clearTape(); if (S.measuring) hint(tapeHint());
});
onPick('tapes', v => {
  cancelPoint(); S.tape = v; hint(tapeHint()); press();
});

// begin grass --------------------------------------------------------------------------------------------------------
// Instanced blades on the lawn near the eye, fading into the ground texture.  Where the lawn is, how high, and the light
// baked on it are read from the loaded house itself: a top view of its 'grass' faces into a float picture, and a second
// of everything else to find the edges (paving and beds: overhang; walls and fences: ragged).  No extra files.
const GRASS = !PHONE && MAXTEX >= 4096 && !!gl.extensions.has('EXT_color_buffer_float') && !/nograss/.test(location.hash + location.search);
let grassWanted = (() => { try { return localStorage.getItem(prefix+'.grass') === 'on'; } catch { return false; } })();   // off unless this viewer turned it on: it costs frame time
const GR = { on: GRASS && grassWanted, st: null, chunks: [], group: null, mat: null, stirred: 0, amp: 0, shown: 0, tufts: 0,
  HOLD: 10, H: .052, SPACE: .052, NEAR: 4.5, FAR0: 11, FAR1: 17 };     // seconds of wind after you last did something; metres
const lawnOn = { value: 0 }, windT = { value: 0 }, windAmp = { value: 0 }, grassZoom = { value: 1 };
function lawnMesh(m) { m.userData.lawn = true; m.material.defines.LAWN = 1; m.material.uniforms.lawnOn = lawnOn; }

const bladeMat = (own, map, tint) => new T.ShaderMaterial({
  uniforms: { ...U, ...own, dsSelf: { value: 0 }, map: { value: map }, tint: { value: tint }, windT, windAmp, grassZoom }, defines: { SHELL: 1, ...(DSON && { DYN: 1 }) }, side: T.DoubleSide,
  vertexShader: `
    attribute vec4 g, iA, iB; attribute vec3 iPos, iE; uniform float windT, windAmp, grassZoom;
    varying vec3 vP, vN, vE; varying vec3 vB;
    void main(){
      vec4 at=modelMatrix*vec4(iPos,1.); float d=length(at.xyz-cameraPosition)*grassZoom;
      // beyond NEAR fewer tufts stand (by rank), the rest wider; beyond FAR none
      float keep=d<${GR.NEAR.toFixed(1)}?1.:pow(${GR.NEAR.toFixed(1)}/d,1.5);
      float there=clamp((keep*1.12-iA.w)/.12,0.,1.)*(1.-smoothstep(${GR.FAR0.toFixed(1)},${GR.FAR1.toFixed(1)},d));
      float H=${GR.H.toFixed(3)}*iA.y*there, wide=iA.z*min(2.3,inversesqrt(max(keep,.05)))*step(.001,there), t=g.w;
      float co=cos(iA.x), si=sin(iA.x); mat2 R=mat2(co,si,-si,co);
      vec2 xy=R*(position.xy*wide+g.xy*H)+iB.xy*H*t*t; float z=g.z*H;
      float gust=sin(windT*1.3+iPos.x*.7+iPos.y*.45)*.6+sin(windT*2.9+iB.w+iPos.x*2.1)*.4;
      xy+=vec2(.82,.57)*(gust+.35*sin(windT*.53+iPos.y*.9))*windAmp*H*.16*t*t;
      vec4 w=modelMatrix*vec4(iPos+vec3(xy,z),1.); vP=vec3(w.x,-w.z,w.y);
      vec3 n=vec3(R*normal.xy,normal.z); vec3 nw=mat3(modelMatrix)*n; vN=vec3(nw.x,-nw.z,nw.y);
      vE=iE; vB=vec3(t,position.z,iB.z);
      gl_Position=projectionMatrix*viewMatrix*w; }`,
  fragmentShader: `
    uniform sampler2D map; uniform vec3 tint; uniform float capture; varying vec3 vP, vN, vE, vB;
    ${COMMON} ${SKY}

    ${LAWNTONE}
    ${DYN}
    void main(){

      float t=vB.x, hue=vB.y, dry=clamp(vB.z,0.,1.);
      vec3 mean=textureLod(map,vec2(.5),20.).rgb*tint;                        // the ground's own average, so one runs into the other
      vec3 alb=mean*mix(vec3(.85,.88,.8),vec3(1.75,1.70,1.35),t)*(1.+(hue-.5)*vec3(.55,.35,.25));
      alb=mix(alb,vec3(.19,.145,.055)*(.55+.65*t),smoothstep(.62,.95,hue*.55+dry*.6));    // straw
      alb*=lawnTone(vP.xy);
      vec3 v=normalize(eyeAt()-vP), n=normalize(vN); if(dot(n,v)<0.) n=-n;
      float sunlit=clamp((lum(vE)-.8)*1.4,0.,1.), ao=mix(.48,1.12,smoothstep(0.,.85,t));
      vec3 e=vE*ao;
    #ifdef DYN
      if(dsN>0 && capture<.5) e*=dsShade(vP,vec3(0,0,1),lum(vE));
    #endif
      vec3 c=alb*e*(.94+.34*sunlit*(abs(dot(n,sunDir))-.45));
      float into=max(dot(-v,sunDir)*.5+.5,0.), back=max(dot(normalize(-v.xy+1e-5),normalize(sunDir.xy)),0.);
      c+=alb*e*vec3(1.25,1.35,.45)*(.55*pow(back,3.)*t+.10*into*t);            // light through the blade when the sun is behind it
      vec3 h=normalize(v+sunDir); c+=vec3(1.,.95,.78)*pow(max(dot(n,h),0.),22.)*.05*t*(.35+.65*sunlit)*lum(e);   // sheen toward the sun
      gl_FragColor=capture>.5?vec4(c,1.):vec4(show(c),1.); }` });

const rng32 = s => () => { s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t ^= t + Math.imul(t ^ t >>> 7, 61 | t); return ((t ^ t >>> 14) >>> 0) / 4294967296; };
function tuftShape(seed, kind) {                     // a handful of blades: two segments and a point, each its own height and bend
  const r = rng32(seed), pos = [], nor = [], g = [], idx = [], N = 7;
  for (let k = 0; k < N; k++) {
    const a = k / N * 6.283 + r() * 1.5, ox = Math.cos(a), oy = Math.sin(a), base = .006 + r() * .022, hue = r();
    const h = (kind === 2 ? .45 : .6) + r() * .65, lean = (kind === 1 ? .75 : .42) * (.3 + r()), w = (kind === 0 ? .0030 : .0024) + r() * .0014, droop = r() * (kind === 1 ? .28 : .12);
    const side = a + 1.5708 + (r() - .5) * 1.2, sx = Math.cos(side), sy = Math.sin(side), o = pos.length / 3;
    for (const [s, t, z, l, wide] of [[-1, 0, -.08, 0, 1], [1, 0, -.08, 0, 1], [-1, .55, .66 * h, .32 * lean, .72], [1, .55, .66 * h, .32 * lean, .72], [0, 1, h * (1 - droop), lean, 0]]) {
      pos.push(ox * base + sx * w * s * wide, oy * base + sy * w * s * wide, hue); g.push(ox * l * h, oy * l * h, z, t);
      const n = new T.Vector3(ox * (.35 + t), oy * (.35 + t), 1.05 - t * .5).normalize(); nor.push(n.x, n.y, n.z);
    }
    idx.push(o, o + 1, o + 3, o, o + 3, o + 2, o + 2, o + 3, o + 4);
  }
  return { position: new T.Float32BufferAttribute(pos, 3), normal: new T.Float32BufferAttribute(nor, 3), g: new T.Float32BufferAttribute(g, 4), index: idx };
}

// ---- the lawn read back from the house
function topViews(st) {
  const lawns = st.g.children.filter(m => m.userData.lawn); if (!lawns.length) return null;
  const box = new T.Box3(), p = new T.Vector3();
  for (const m of lawns) { const a = m.geometry.attributes.position, f = m.geometry.index.array, q = m.scale.x; for (let i = 0; i < f.length; i++) box.expandByPoint(p.fromBufferAttribute(a, f[i]).multiplyScalar(q)); }
  const [ax,ay,bx,by] = site.bounds || st.bounds;
  const x0 = Math.max(box.min.x,ax), y0 = Math.max(box.min.y,ay), x1 = Math.min(box.max.x,bx), y1 = Math.min(box.max.y,by);
  if (x1<=x0 || y1<=y0) return null;
  const RES = Math.max(.03, (x1-x0)/2048, (y1-y0)/2048);
  const nx = Math.ceil((x1 - x0) / RES), ny = Math.ceil((y1 - y0) / RES), w = nx * RES, h = ny * RES;
  const top = new T.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, 1, 200); top.position.set(x0 + w / 2, y0 + h / 2, 100); top.updateMatrixWorld();
  const rt = () => new T.WebGLRenderTarget(nx, ny, { type: T.FloatType, minFilter: T.NearestFilter, magFilter: T.NearestFilter }), A = rt(), B = rt();
  const VS = `attribute vec4 vlit; attribute vec2 luv; varying vec2 vL; varying vec4 vV; varying vec3 vP; void main(){ vL=luv; vV=vlit; vec4 w=modelMatrix*vec4(position,1.); vP=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`;
  const draw_ = (list, to) => { const s = new T.Scene(); s.add(...list); gl.setRenderTarget(to); gl.setClearColor(0, 0); gl.clear(); gl.render(s, top); };
  const copy = (m, mat) => { const c = new T.Mesh(m.geometry, mat); c.scale.copy(m.scale); c.frustumCulled = false; return c; };
  const mats = [], shader = o => { const m = new T.ShaderMaterial({ side: T.DoubleSide, vertexShader: VS, ...o }); mats.push(m); return m; };
  const keep = gl.getClearColor(new T.Color()), alpha = gl.getClearAlpha();
  // A: the light on the grass (as SURFACE reads it) and its height + 10
  draw_(lawns.map(m => copy(m, shader({ uniforms: { light: m.material.uniforms.light, lmScale: m.material.uniforms.lmScale }, blending: T.NoBlending,
    fragmentShader: `uniform sampler2D light; uniform float lmScale; varying vec2 vL; varying vec4 vV; varying vec3 vP; void main(){ vec3 e=vV.a>.5?vV.rgb:texture2D(light,vL).rgb; gl_FragColor=vec4(e*e*lmScale,vP.z+10.); }` }))), A);
  // B: r = something lies or stands on the grass, g = highest thing below head height + 10
  const spec = { uniforms: { ground: { value: A.texture }, box: { value: new T.Vector4(x0, y0, 1 / w, 1 / h) } }, depthTest: false, depthWrite: false, transparent: true,
    blending: T.CustomBlending, blendEquation: T.MaxEquation, blendSrc: T.OneFactor, blendDst: T.OneFactor,
    fragmentShader: `uniform sampler2D ground; uniform vec4 box; varying vec3 vP; void main(){ if(vP.z>1.9) discard; float z=texture2D(ground,(vP.xy-box.xy)*box.zw).a-10.; float on=z>-9.&&vP.z-z>.012&&vP.z-z<1.2?1.:0.; gl_FragColor=vec4(on,vP.z+10.,0.,1.); }` };
  const other = shader(spec), edges = shader({ ...spec, wireframe: true });      // upright panels have no area from above: their edges still draw
  const rest = st.g.children.filter(m => m.isMesh && !m.userData.lawn && m.material.uniforms?.light);   // the house's own surfaces only
  draw_(rest.flatMap(m => [copy(m, other), copy(m, edges)]), B);
  const a = new Float32Array(nx * ny * 4), b = new Float32Array(nx * ny * 4); gl.readRenderTargetPixels(A, 0, 0, nx, ny, a); gl.readRenderTargetPixels(B, 0, 0, nx, ny, b);
  gl.setRenderTarget(null); gl.setClearColor(keep, alpha); A.dispose(); B.dispose(); mats.forEach(m => m.dispose());
  return { a, b, nx, ny, x0, y0, RES };
}
function nearestEdge({ a, b, nx, ny }) {             // for each lawn pixel, the closest pixel that is not open lawn
  const open = i => a[i * 4 + 3] > .5 && b[i * 4] < .5, seed = new Int32Array(nx * ny).fill(-1), dist = new Float32Array(nx * ny).fill(1e9);
  for (let i = 0; i < nx * ny; i++) if (!open(i)) { seed[i] = i; dist[i] = 0; }
  const take = (i, x, y, j) => { const s = seed[j]; if (s < 0) return; const d = Math.hypot(x - s % nx, y - (s / nx | 0)); if (d < dist[i]) { dist[i] = d; seed[i] = s; } };
  for (let y = 0; y < ny; y++) for (let x = 0; x < nx; x++) { const i = y * nx + x; if (!dist[i]) continue; if (x) take(i, x, y, i - 1); if (y) { take(i, x, y, i - nx); if (x) take(i, x, y, i - nx - 1); if (x < nx - 1) take(i, x, y, i - nx + 1); } }
  for (let y = ny - 1; y >= 0; y--) for (let x = nx - 1; x >= 0; x--) { const i = y * nx + x; if (!dist[i]) continue; if (x < nx - 1) take(i, x, y, i + 1); if (y < ny - 1) { take(i, x, y, i + nx); if (x) take(i, x, y, i + nx - 1); if (x < nx - 1) take(i, x, y, i + nx + 1); } }
  return { seed, dist, open };
}

function sowGrass(st) {
  GR.st = st; const V_ = topViews(st); if (!V_) return;
  const { a, b, nx, ny, x0, y0, RES } = V_, { seed, dist, open } = nearestEdge(V_), r = rng32(5), cells = new Map(), S_ = Math.max(GR.SPACE,RES);
  const value = (x, y) => { const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7) * 43758.5453; return s - Math.floor(s); }, i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
  const wearAt = (x, y) => Math.max(0, ...TREES.map(([tx, ty, tr]) => clamp((1 - Math.hypot(x - tx, y - ty) / tr) / .65, 0, 1)));
  for (let gy = 0; gy * S_ < ny * RES; gy++) for (let gx = 0; gx * S_ < nx * RES; gx++) {
    const x = x0 + (gx + r()) * S_, y = y0 + (gy + r()) * S_, i = Math.floor((x - x0) / RES), j = Math.floor((y - y0) / RES), k = j * nx + i;
    if (i >= nx || j >= ny || !open(k)) continue;
    const s = seed[k], d = s < 0 ? 9 : dist[k] * RES, z = a[k * 4 + 3] - 10;
    const tall = s >= 0 && b[s * 4 + 1] - 10 - z > .3, wear = wearAt(x, y), clump = value(x * 3.1, y * 3.1), patch = value(x * .9 + 31, y * .9);
    let p = .9 + .2 * patch, hs = .55 + .65 * clump + .25 * patch, ws = 1, dry = r() * .5 + (1 - patch) * .25, lx = 0, ly = 0, kind = clump > .66 ? 1 : clump < .3 ? 2 : 0;
    const ex = s < 0 ? 0 : s % nx - i, ey = s < 0 ? 0 : (s / nx | 0) - j, el = Math.hypot(ex, ey) || 1;       // toward the edge
    if (tall) { if (d < .26) { const q = 1 - d / .26; p = 1 - .3 * q; hs *= 1 + q * (.6 + 1.3 * r() * r()); dry += .35 * q; kind = r() < .6 ? 1 : kind; lx = -ex / el * .25 * q; ly = -ey / el * .25 * q; } }
    else if (d < .045) { p = .95; hs *= 1.05 + .5 * r(); lx = ex / el * (.45 + .6 * r()); ly = ey / el * (.45 + .6 * r()); kind = 1; }   // hanging over the path or the bed
    else if (d < .3) p *= .62 + .38 * (d - .045) / .255;
    p *= 1 - .7 * wear; hs *= 1 - .4 * wear; dry += .55 * wear;
    if (r() > p) continue;
    if (!tall && d < .05 && r() < .7) {                // a second, longer tuft right on the edge, so no border is a ruled line
      const c = `${Math.floor(x / 1.5)},${Math.floor(y / 1.5)}`; if (!cells.has(c)) cells.set(c, []);
      cells.get(c).push([x + ex / el * d * .7 + (r() - .5) * .03, y + ey / el * d * .7 + (r() - .5) * .03, z - .003, r() * 6.283, hs * (1.1 + .6 * r() * r()), ws, a[k * 4], a[k * 4 + 1], a[k * 4 + 2], ex / el * (.5 + .7 * r()), ey / el * (.5 + .7 * r()), dry + .1, r() * 6.283, 1]);
    }
    const key = `${Math.floor(x / 1.5)},${Math.floor(y / 1.5)}`; if (!cells.has(key)) cells.set(key, []);
    cells.get(key).push([x, y, z - .003, r() * 6.283, hs, ws * (.85 + .35 * r()), a[k * 4], a[k * 4 + 1], a[k * 4 + 2], lx + (r() - .5) * .25, ly + (r() - .5) * .25, dry, r() * 6.283, kind]);
  }
  const lawn = st.g.children.find(m => m.userData.lawn), c = lawn.geometry.attributes.tint.array, f = lawn.geometry.index.array[0] * 4;
  GR.mat = bladeMat(st.own, lawn.material.uniforms.map.value, new T.Vector3(...[0, 1, 2].map(k => Math.pow(c[f + k] / 255, 2.2))));
  GR.group = new T.Group(); GR.group.userData.ground = true;                // picking passes through it
  const shapes = [tuftShape(1, 0), tuftShape(2, 1), tuftShape(3, 2), tuftShape(4, 0), tuftShape(5, 1), tuftShape(6, 2)];
  let n_ = 0;
  for (const [key, list] of cells) {
    for (let kind = 0; kind < 3; kind++) {
      const some = list.filter(t => t[13] === kind); if (!some.length) continue;
      for (let i = some.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [some[i], some[j]] = [some[j], some[i]]; }
      const n = some.length, geo = new T.InstancedBufferGeometry(), sh = shapes[kind + (n_ % 2) * 3];
      geo.setIndex(sh.index); for (const q of ['position', 'normal', 'g']) geo.setAttribute(q, sh[q]);
      const iPos = new Float32Array(n * 3), iA = new Float32Array(n * 4), iE = new Float32Array(n * 3), iB = new Float32Array(n * 4), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
      some.forEach((t, i) => { iPos.set(t.slice(0, 3), i * 3); iA.set([t[3], t[4], t[5], i / n], i * 4); iE.set(t.slice(6, 9), i * 3); iB.set(t.slice(9, 13), i * 4); for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], t[k]); hi[k] = Math.max(hi[k], t[k]); } });
      for (const [q, v, m] of [['iPos', iPos, 3], ['iA', iA, 4], ['iE', iE, 3], ['iB', iB, 4]]) geo.setAttribute(q, new T.InstancedBufferAttribute(v, m));
      geo.instanceCount = n; geo.boundingSphere = new T.Sphere(new T.Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), Math.hypot(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2 + .15);
      const m = new T.Mesh(geo, GR.mat); m.userData = { n, lo, hi }; GR.group.add(m); GR.chunks.push(m); GR.tufts += n; n_++;
    }
  }
  st.g.add(GR.group); lawnOn.value = 1;
}
const eyeL = new T.Vector3();
function lawnState() {
  return [...ready.values()].find(st => st.g.visible && st.g.children.some(m=>m.userData.lawn));
}
function grassUpdate() {                             // before each drawing: sow once, then how many of each patch to draw
  const st = lawnState();
  if (GR.st && GR.st !== st) {
    if (GR.group) { GR.st.g.remove(GR.group); for (const m of GR.chunks) m.geometry.dispose(); GR.mat.dispose(); }
    Object.assign(GR,{st:null, group:null, mat:null, chunks:[], shown:0, tufts:0}); lawnOn.value = 0;
  }
  if (!GR.on || !st) {
    if (GR.group) GR.group.visible = false;
    lawnOn.value = GR.shown = 0; return;
  }
  if (GR.group) { GR.group.visible = true; lawnOn.value = 1; }
  if (GR.st !== st) { const t0 = performance.now(); try { sowGrass(st); } catch (e) { console.warn('grass', e); GR.on = false; return; } GR.ms = performance.now() - t0; }

  if (!GR.group) return;
  grassZoom.value = Math.tan(cam.fov * RAD / 2) / Math.tan(33 * RAD);        // a long lens far off sees what a near eye sees
  st.g.updateMatrixWorld(); st.g.worldToLocal(eyeL.copy(cam.position)); let shown = 0;
  for (const m of GR.chunks) {
    const { n, lo, hi } = m.userData, d = Math.hypot(Math.max(lo[0] - eyeL.x, 0, eyeL.x - hi[0]), Math.max(lo[1] - eyeL.y, 0, eyeL.y - hi[1]), Math.max(lo[2] - eyeL.z, 0, eyeL.z - hi[2])) * grassZoom.value;
    m.visible = d < GR.FAR1; if (!m.visible) continue;
    const k = d < GR.NEAR ? 1 : Math.pow(GR.NEAR / d, 1.5); shown += m.geometry.instanceCount = Math.min(n, Math.ceil(n * k * 1.12));
  }
  GR.shown = shown;
}
for (const e of ['pointerdown', 'pointermove', 'wheel', 'keydown', 'click']) addEventListener(e, () => { GR.stirred = performance.now(); }, { passive: true, capture: true });
GR.stirred = performance.now();
$('grass').hidden = !GRASS; $('grass').setAttribute('aria-pressed', GR.on);
$('grass').addEventListener('click', () => { grassWanted = !grassWanted; GR.on = GRASS && grassWanted; try { localStorage.setItem(prefix+'.grass', grassWanted ? 'on' : 'off'); } catch { /* storage may be off */ } $('grass').setAttribute('aria-pressed', GR.on); redraw(); });
let windWas = false;
function grassWind(t, dt) {                          // a breeze while you look about outdoors; it drops, and the picture sharpens, once you rest
  const can = !still && !S.quick && GR.group && cur?.outside && S.mode === 'walk' && GR.shown > 0;
  if (!windWas && can) GR.stirred = t; windWas = !!can;
  const want = can ? clamp(1 - ((t - GR.stirred) / 1000 - GR.HOLD) / 2.5, 0, 1) : 0;
  const was = windAmp.value; windAmp.value = GR.amp = can ? was + (want - was) * Math.min(1, dt * 2.5) : 0;
  if (can && want === 0 && windAmp.value < .02) windAmp.value = GR.amp = 0;
  if (windAmp.value > 0) windT.value += dt;
  return !!can && (windAmp.value > 0 || was > 0);
}
// end grass ----------------------------------------------------------------------------------------------------------
// ---------------------------------------------------------------- post: ambient occlusion, floor reflections, supersampling while still, bloom
// The multisampled scene, reflections, accumulation and bloom share exposed linear light. Scans retain their display colours.
// while nothing moves, up to STILL slightly shifted drawings are averaged.
const STILL = 40, PV = 'varying vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }';
const passMat = (fragmentShader, uniforms, extra) => new T.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: PV, fragmentShader: 'varying vec2 vUv;\n' + fragmentShader, uniforms, ...extra });
const passMesh = screenMesh(null), passScene = new T.Scene(); passScene.add(passMesh);
const draw = (mat, to) => { passMesh.material = mat; gl.setRenderTarget(to); gl.render(passScene, cam); };
const V = v => ({ value: v }), DEPTH = `
  uniform sampler2D depth; uniform mat4 proj, projInv;
  vec3 viewPos(vec2 uv){ vec2 ds=vec2(textureSize(depth,0)); uv=(floor(uv*ds+.25)+.5)/ds; vec4 p=projInv*vec4(vec3(uv,textureLod(depth,uv,0.).x)*2.-1.,1.); return p.xyz/p.w; }
  vec3 viewNormal(vec2 uv, vec3 P, vec2 px){                     // from the nearer neighbour on each axis, so edges stay edges
    vec3 a=viewPos(uv+vec2(px.x,0.))-P, b=P-viewPos(uv-vec2(px.x,0.)), c=viewPos(uv+vec2(0.,px.y))-P, d=P-viewPos(uv-vec2(0.,px.y));
    return normalize(cross(abs(a.z)<abs(b.z)?a:b, abs(c.z)<abs(d.z)?c:d)); }
  float ign(vec2 p){ return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715)))); }`;
const cameraUniforms = { depth: V(null), proj: V(new T.Matrix4()), projInv: V(new T.Matrix4()) };
// Small projections of existing meshes in floor coordinates. Higher z wins. A shear
// projects along the fixed sun direction, so one texel follows a ray through the room.
function lightProjection(meshes, box, slope, fragment, extra = {}) {
  const rt = new T.WebGLRenderTarget(192, 224, { type: T.HalfFloatType,
    ...(slope.lengthSq() === 0 && { generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter }) });
  const s = new T.Scene(), color = gl.getClearColor(new T.Color()), alpha = gl.getClearAlpha(), target = gl.getRenderTarget();
  const vertexShader = `
    attribute vec4 vlit; attribute vec2 luv; uniform vec4 box; uniform vec2 slope;
    varying vec4 vV; varying vec2 vL; varying float z;
    void main(){
      vec3 p=(modelMatrix*vec4(position,1.)).xyz; z=p.z; vV=vlit; vL=luv;
      gl_Position=vec4(((p.xy-slope*z)-box.xy)*box.zw*2.-1.,-z/64.,1.);
    }`;
  for (const m of meshes) {
    const { light, lmScale, directionMap } = m.material.uniforms;
    const mat = new T.ShaderMaterial({ side: T.DoubleSide, vertexShader,
      uniforms: { light, lmScale, directionMap, box: V(box), slope: V(slope), lawn: V(+!!m.userData.lawn), sunDir: U.sunDir, ...extra },
      fragmentShader: `
        varying vec4 vV; varying vec2 vL; varying float z;
        uniform sampler2D light, directionMap; uniform float lmScale, lawn; uniform vec3 sunDir;
        float level(){ vec3 e=vV.a>.5?vV.rgb:texture2D(light,vL).rgb; return dot(e*e*lmScale,vec3(.2126,.7152,.0722)); }
        ${fragment}` });
    const copy = new T.Mesh(m.geometry, mat); copy.frustumCulled = false;
    m.updateMatrix(); copy.matrixAutoUpdate = false; copy.matrix.copy(m.matrix); s.add(copy);
  }
  gl.setRenderTarget(rt); gl.setClearColor(0, 0); gl.clear(); gl.render(s, cam);
  gl.setRenderTarget(target); gl.setClearColor(color, alpha);
  for (const m of s.children) m.material.dispose();
  return rt;
}
function groundLight(house) {
  if (!house) return;
  // Sunlit grass and paving, including local grade. Filter over a broad footprint.
  const [x,y,X,Y] = site.bounds || house.bounds;
  U.bounceBox.value.set(x,y,1/(X-x),1/(Y-y));
  if (house.bounce) return;
  const ground = house.g.children.filter(m => m.userData.bounce);
  const map = lightProjection(ground, U.bounceBox.value, new T.Vector2(), `
    void main(){
      if(z>.8) discard;
      vec3 tint=mix(vec3(1.,.79,.57),vec3(.56,1.,.33),lawn);
      gl_FragColor=vec4(tint*smoothstep(.65,1.6,level()),z);
    }`);
  U.bounce.value = (house.bounce = map).texture;
}
const slope = new T.Vector2(SUN.x / SUN.z, SUN.y / SUN.z);
const shafts = { on: false, key: '', map: null, box: new T.Vector4(), top: V(0) };
try { shafts.on = HDR && localStorage.getItem(prefix+'.beams') === 'on'; } catch { /* optional */ }
$('beams').hidden = !HDR; $('beams').setAttribute('aria-pressed', shafts.on);
$('beams').addEventListener('click', () => {
  shafts.on = !shafts.on; $('beams').setAttribute('aria-pressed', shafts.on);
  try { localStorage.setItem(prefix+'.beams', shafts.on ? 'on' : 'off'); } catch { /* optional */ }
  redraw();
});
function beamMap() {
  if (!shafts.on || sweep || scanOn() || !['walk', '3d'].includes(S.mode) || cur.outside || !cur.meta.directional) return none;
  const key = cur.key + Object.keys(cur.meta.options || {}).map(g => choiceOf(cur.meta, g)).join();
  if (key !== shafts.key) {
    const [x,y,X,Y] = cur.meta.bounds, h = shafts.top.value = Math.max(cur.meta.cut,...cur.meta.heights.map(r=>r.h));
    shafts.box.set(x-Math.max(0,h*slope.x), y-Math.max(0,h*slope.y), 1/(X-x+h*Math.abs(slope.x)), 1/(Y-y+h*Math.abs(slope.y)));
    // Find where each ray enters glass and the first solid surface behind it.
    // Only that surface's baked direct light can illuminate the air between them.
    const panes = cur.g.children.filter(m => m.userData.glass && !m.userData.door);
    const entry = lightProjection(panes, shafts.box, slope, 'void main(){ gl_FragColor=vec4(z); }');
    const solid = cur.g.children.filter(m => m.material?.uniforms?.light && (!m.userData.opt || m.visible));
    shafts.map?.dispose();
    shafts.map = lightProjection(solid, shafts.box, slope, `
      uniform sampler2D entry;
      void main(){
        float top=texelFetch(entry,ivec2(gl_FragCoord.xy),0).r;
        if(z>=top || top<.15 || z<-.02) discard;
        vec3 dir=(texture2D(directionMap,vL+.25/vec2(textureSize(directionMap,0))).rgb*255.-128.)/127.;
        float sun=vV.a>.5?0.:smoothstep(.72,1.32,level())*smoothstep(.64,.88,dot(dir,sunDir));
        gl_FragColor=vec4(sun,sun*z,sun*top,1.);
      }`, { entry: V(entry.texture) });
    entry.dispose(); shafts.key = key;
  }
  return shafts.map.texture;
}
const aoMat = passMat(`${DEPTH}
  uniform vec2 size, turn; uniform float radius;
  uniform sampler2D shafts; uniform vec2 slope; uniform vec4 beamBox; uniform float beams, beamTop;
  float scatter(vec3 P, float seed){
    vec3 from=vec3(cameraPosition.x,-cameraPosition.z,cameraPosition.y);
    vec3 ray=transpose(mat3(viewMatrix))*P; ray=vec3(ray.x,-ray.z,ray.y);
    float len=length(ray); ray/=len;
    float start=from.z>beamTop?(from.z-beamTop)/max(.001,-ray.z):0.;
    float stepSize=clamp(len-start,0.,11.)/32., sum=0.;
    for(int i=0;i<32;i++){
      vec3 p=from+ray*(start+(float(i)+seed)*stepSize);
      if(p.z<0. || p.z>beamTop+.01) break;
      vec2 uv=(p.xy-p.z*slope-beamBox.xy)*beamBox.zw;
      vec3 m=textureLod(shafts,uv,0.).rgb;
      vec2 h=m.yz/max(m.x,.001);
      sum+=m.x*smoothstep(0.,.12,p.z-h.x)*smoothstep(0.,.12,h.y-p.z)*exp(-.7*max(0.,h.y-p.z));
    }
    return sum*stepSize;
  }
  void main(){
    float z=textureLod(depth,vUv,0.).x; if(z>=1.){ gl_FragColor=vec4(1.,1e4,0.,0.); return; }
    vec2 px=1./size; vec3 P=viewPos(vUv), N=viewNormal(vUv,P,px), Vd=normalize(-P);
    float rp=clamp(radius*proj[1][1]*.5*size.y/-P.z,3.,.12*size.y), n0=fract(ign(gl_FragCoord.xy)+turn.x), n1=fract(ign(gl_FragCoord.yx+17.)+turn.y), vis=0., contact=0.;
    for(int i=0;i<3;i++){
      float phi=(float(i)+n0)*1.04719755; vec2 dir=vec2(cos(phi),sin(phi)); vec3 D=vec3(dir,0.), axis=normalize(cross(D,Vd)), pn=N-axis*dot(N,axis);
      float ln=max(length(pn),1e-4), cn=clamp(dot(pn,Vd)/ln,-1.,1.), g=sign(dot(D-Vd*dot(D,Vd),pn))*acos(cn);
      vec2 h=vec2(cos(g+1.5707963),cos(g-1.5707963)), low=h; vec2 crease=vec2(0);
      for(int j=0;j<6;j++){ float t=(float(j)+n1)/6.; vec2 o=dir*max(t*t*rp,1.+float(j))*px;
        for(int s=0;s<2;s++){ vec3 d=viewPos(vUv+(s==0?o:-o))-P; float l=length(d);
          vec3 unit=d/max(l,1e-5);
          float c=mix(dot(unit,Vd)-.045,s==0?low.x:low.y,smoothstep(radius*.45,radius,l));
          h[s]=max(h[s],c);
          // Reuse the inner taps for short-range occlusion above the tangent plane.
          // A normal bias rejects the surface itself. The distance limit rejects silhouettes.
          if(j<4) crease[s]=max(crease[s],(dot(N,unit)-.09)*(1.-smoothstep(.022,.09,l)));
        }
      }
      contact+=crease.x+crease.y;
      float a=g+min(acos(clamp(h.x,-1.,1.))-g,1.5707963), b=g+max(-acos(clamp(h.y,-1.,1.))-g,-1.5707963);
      vis+=ln*.25*(2.*cn+2.*(a+b)*sin(g)-cos(2.*a-g)-cos(2.*b-g));
    }
    gl_FragColor=vec4(clamp(vis/3.,0.,1.),-P.z,beams>.5?scatter(P,n1):0.,contact/6.); }`, { ...cameraUniforms,
    beamTop: shafts.top, beams: V(0), shafts: V(none), beamBox: V(shafts.box), slope: V(slope), size: V(new T.Vector2()), turn: V(new T.Vector2()), radius: V(.3) });
const blurMat = passMat(`uniform sampler2D src;
  void main(){ ivec2 q=ivec2(gl_FragCoord.xy), top=textureSize(src,0)-1; vec4 c=texelFetch(src,q,0), sum=vec4(0);
    float total=0., tight=0.;
    for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++){
      vec4 s=texelFetch(src,clamp(q+ivec2(i,j),ivec2(0),top),0);
      float w=exp(-abs(s.y-c.y)/(.015*c.y+.01)), k=w*w/(1.+float(i*i+j*j));
      sum.xz+=s.xz*w; total+=w; sum.w+=s.w*k; tight+=k;
    }
    gl_FragColor=vec4(sum.x/total,c.y,sum.z/total,sum.w/tight); }`, { src: V(null) });
const mixMat = passMat(`${DEPTH}
  uniform sampler2D scene, ao; uniform float weight, aoPower, mirrorOn; uniform vec3 up; uniform vec2 jit;
  uniform float scan;
  void main(){
    vec4 col=texture2D(scene,vUv); vec3 c=scan>.5?pow(max(col.rgb,0.),vec3(2.2)):col.rgb; float z=textureLod(depth,vUv,0.).x;
    if(z<1.){
      vec3 P=viewPos(vUv); float dist=-P.z, gloss=clamp((1.-col.a)*2.,0.,1.);
      if(mirrorOn>.5 && gloss>.02){
        vec2 px=1./vec2(textureSize(depth,0)); vec3 N=viewNormal(vUv,P,px), Vd=normalize(-P);
        if(dot(N,up)>.97){                                    // floors, counters, table tops
          float nv=max(dot(up,Vd),0.), w=gloss*(.035+.75*pow(1.-nv,4.));
          vec3 r=vec3(ign(gl_FragCoord.xy+jit*61.),ign(gl_FragCoord.yx+jit*113.+7.),ign(gl_FragCoord.xy+jit*29.+31.))-.5;
          vec3 R=reflect(-Vd,normalize(up+r*(.015+.11*(1.-gloss))*step(1e-6,abs(jit.x)+abs(jit.y))));
          float t=.02, last=0., step_=.025, start=ign(gl_FragCoord.xy+jit*41.), hit=-1.; t+=step_*start;
          for(int i=0;i<30;i++){ vec3 Q=P+R*t; vec4 s=proj*vec4(Q,1.); vec2 uv=s.xy/s.w*.5+.5; if(s.w<=0. || uv!=clamp(uv,0.,1.)) break;
            float behind=viewPos(uv).z-Q.z; if(behind>.004 && behind<.06+step_*1.5){ hit=t; break; } last=t; t+=step_; step_*=1.14; }
          if(hit>0.){ float a=last, b=hit; for(int i=0;i<6;i++){ float m=(a+b)*.5; vec3 Q=P+R*m; vec4 s=proj*vec4(Q,1.); if(viewPos(s.xy/s.w*.5+.5).z-Q.z>.004) b=m; else a=m; }
            vec4 s=proj*vec4(P+R*b,1.); vec2 uv=s.xy/s.w*.5+.5, e=smoothstep(vec2(0.),vec2(.08),uv)*smoothstep(vec2(0.),vec2(.08),1.-uv);
            vec3 seen=texture2D(scene,uv).rgb; c=mix(c,min(seen,1.5),w*e.x*e.y*(1.-smoothstep(1.2,3.2,b))); }
        }
      }
      if(aoPower>0.){                                          // half size occlusion, brought up along depth edges
        vec2 half_=vec2(textureSize(ao,0)), p=vUv*half_-.5, f=fract(p); ivec2 q=ivec2(floor(p)), top=ivec2(half_)-1; vec3 sum=vec3(0); float total=0.;
        for(int i=0;i<4;i++){ ivec2 o=ivec2(i&1,i>>1); vec4 s=texelFetch(ao,clamp(q+o,ivec2(0),top),0); vec2 g=mix(1.-f,f,vec2(o)); float k=g.x*g.y*exp(-abs(s.y-dist)/(.01*dist+.008)); sum+=s.xzw*k; total+=k; }
        vec3 shade=total>1e-4?sum/total:vec3(1.,0.,0.);
        float v=max(1.-(1.-shade.x)*aoPower,.35)*(1.-min(.35,shade.z*1.12));
        c*=mix(v,1.,smoothstep(.55,.95,dot(c,vec3(.2126,.7152,.0722))));    // bright things are lit, not shadowed
        c+=vec3(1.,.92,.78)*min(.055,shade.y*.135);
      }
    }
    gl_FragColor=vec4(c,weight); }`, { ...cameraUniforms, scan: V(0), scene: V(null), ao: V(null), weight: V(1), aoPower: V(1), mirrorOn: V(1), up: V(new T.Vector3()), jit: V(new T.Vector2()) },
  { transparent: true });
const downMat = passMat(`uniform sampler2D src, depth; uniform vec2 px; uniform float cut;
  vec3 at(float x, float y){
    vec3 c=texture2D(src,vUv+vec2(x,y)*px).rgb;
    if(cut<.5) return c;
    if(cut>1.5 && textureLod(depth,vUv+vec2(x,y)*px,0.).x>=1.) return vec3(0.);
    float l=dot(c,vec3(.2126,.7152,.0722));
    return c*(smoothstep(1.55,3.,l)*min(1.,5./max(l,.01)));
  }
  void main(){ gl_FragColor=vec4((at(0.,0.)*4.+at(-1.,-1.)+at(1.,-1.)+at(-1.,1.)+at(1.,1.))/8.,1.); }`, { src: V(null), px: V(new T.Vector2()), depth: cameraUniforms.depth, cut: V(0) });
const upMat = passMat(`uniform sampler2D src; uniform vec2 px;
  vec3 at(float x, float y){ return texture2D(src,vUv+vec2(x,y)*px).rgb; }
  void main(){ gl_FragColor=vec4((at(0.,0.)*4.+(at(1.,0.)+at(-1.,0.)+at(0.,1.)+at(0.,-1.))*2.+at(1.,1.)+at(-1.,1.)+at(1.,-1.)+at(-1.,-1.))/16.,1.); }`, { src: V(null), px: V(new T.Vector2()) },
  { transparent: true, blending: T.AdditiveBlending });
const showMat = passMat(`${COMMON} uniform sampler2D src, glow; uniform float scan; uniform float strength;
  void main(){ vec3 c=texture2D(src,vUv).rgb+texture2D(glow,vUv).rgb*strength;
    gl_FragColor=vec4((scan>.5?pow(clamp(c,0.,1.),vec3(1./2.2)):film(c))+dither(),1.); }`, { src: V(null), glow: V(none), scan: mixMat.uniforms.scan, strength: V(.016) });
const post = { n: 0, on: HDR, ao: true, mirror: true, bloom: true, rt: null };
function halton(i, b) { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }
function targets() {
  const s = gl.getDrawingBufferSize(new T.Vector2()), w = s.x, h = s.y; if (post.rt && post.w === w && post.h === h) return;
  if (post.rt) [post.rt, post.sum, post.aoA, post.aoB, ...post.chain].forEach(t => t.dispose());
  const make = (w, h, o) => new T.WebGLRenderTarget(Math.max(1, w), Math.max(1, h), { type: T.HalfFloatType, depthBuffer: false, ...o });
  post.w = w; post.h = h; post.n = 0;
  post.rt = make(w, h, { depthBuffer: true, samples: w * h > 8e6 ? 2 : 4, depthTexture: new T.DepthTexture(w, h, T.UnsignedIntType) });
  post.sum = make(w, h); post.aoA = make(w >> 1, h >> 1, { minFilter: T.NearestFilter, magFilter: T.NearestFilter }); post.aoB = post.aoA.clone();
  post.chain = [1, 2, 3, 4, 5].map(k => make(w >> k, h >> k));
}
// one more drawing of the current view, finished and put on the canvas
function compose() {
  targets(); const n = post.n, jx = n ? halton(n, 2) - .5 : 0, jy = n ? halton(n, 3) - .5 : 0, e = cam.projectionMatrix.elements, e8 = e[8], e9 = e[9];
  e[8] += 1.9 * jx / post.w; e[9] += 1.9 * jy / post.h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  const base = lawnState();
  groundLight(base); U.bounce.value = base?.bounce?.texture || none;
  const beams = beamMap(); shafts.active = beams !== none; aoMat.uniforms.shafts.value = beams; aoMat.uniforms.beams.value = +shafts.active;
  U.post.value = scanOn() ? 0 : 1; if (S.mode === 'walk' && !scanOn() && !cur.outside) drawMirrors();
  const drawn = lines.visible; lines.visible = false; gl.setRenderTarget(post.rt); drawView(); U.post.value = 0;
  const scan = scanOn(), aoOn = post.ao && !scan, depth = post.rt.depthTexture;
  cameraUniforms.depth.value = depth; cameraUniforms.proj.value.copy(cam.projectionMatrix); cameraUniforms.projInv.value.copy(cam.projectionMatrixInverse);
  gl.autoClear = false;
  if (aoOn) { aoMat.uniforms.size.value.set(post.aoA.width, post.aoA.height); aoMat.uniforms.turn.value.set(n * .618034 % 1, n * .754877 % 1); aoMat.uniforms.radius.value = S.mode === 'walk' ? .32 : .4;
    draw(aoMat, post.aoA); blurMat.uniforms.src.value = post.aoA.texture; draw(blurMat, post.aoB); }
  const u = mixMat.uniforms; u.scan.value = +scan; u.scene.value = post.rt.texture; u.ao.value = post.aoB.texture; u.weight.value = 1 / (n + 1); u.aoPower.value = aoOn ? .65 : 0; u.mirrorOn.value = post.mirror && !scan && S.mode !== 'plan' ? 1 : 0;
  u.up.value.set(0, 1, 0).transformDirection(cam.matrixWorldInverse); u.jit.value.set(jx, jy); draw(mixMat, post.sum);
  if (post.bloom && !scan) { let from = post.sum; post.chain.forEach((to, i) => { downMat.uniforms.src.value = from.texture; downMat.uniforms.px.value.set(1 / from.width, 1 / from.height); downMat.uniforms.cut.value = i ? 0 : S.mode === 'walk' ? 1 : 2; draw(downMat, to); from = to; });
    for (let i = post.chain.length - 1; i > 0; i--) { const a = post.chain[i]; upMat.uniforms.src.value = a.texture; upMat.uniforms.px.value.set(1 / a.width, 1 / a.height); draw(upMat, post.chain[i - 1]); } }
  showMat.uniforms.src.value = post.sum.texture; showMat.uniforms.glow.value = post.bloom && !scan ? post.chain[0].texture : none; draw(showMat, null);
  e[8] = e8; e[9] = e9; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert();
  lines.visible = drawn; if (lines.children.length) { gl.clearDepth(); gl.render(lines, cam); }     // the tape stays on top, untouched
  gl.autoClear = true; post.n = n + 1;
}

// ---------------------------------------------------------------- moving shadows
// Each caster has two small depth maps: along the light it mostly stands in (the soft shadow) and from underneath (where it touches).
// Indoors that light comes from data/<state>-shade.json: per spot of floor its direction, the share of the
// baked light it gives, its softness and the baked level there.  Outdoors it is the sun.  Redrawn only when something has moved.
const DS = DSON && (() => {
  const rt = new T.WebGLRenderTarget(4 * DSTILE, Math.ceil(DSN / 2) * DSTILE, { depthTexture: new T.DepthTexture(4 * DSTILE, Math.ceil(DSN / 2) * DSTILE, T.UnsignedIntType), minFilter: T.NearestFilter, magFilter: T.NearestFilter });
  U.dsMap.value = rt.depthTexture;
  const scenes = new T.Scene(), flat_ = new T.MeshBasicMaterial({ colorWrite: false, side: T.DoubleSide }), ocam = new T.OrthographicCamera(), grids = new Map(), box = new T.Box3(), p = new T.Vector3(), L = new T.Vector3();
  const toWorld = new T.Matrix4().set(1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0, 0, 0, 0, 1), bias = new T.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  let sig = '', marked = [], info = [], draws = 0;
  function grid(st) {
    if (st.outside) return null;
    if (!grids.has(st.key)) { grids.set(st.key, null); optional(`data/${st.key}-shade.json`).then(j => { if (!j) return; grids.set(st.key, { ...j, v: unpack(j.v, Int8Array), s: unpack(j.s, Uint8Array), e: unpack(j.e, Uint8Array) }); sig = ''; redraw(); }); }
    return grids.get(st.key);
  }
  function lightAt(x, y) {                           // the light a thing at (x, y) stands in
    if (cur.outside) return { dir: sunOf().clone(), share: .63, tan: .014, level: 1.6, reach: 5, out: 1 };
    const g = grid(cur); if (!g) return { dir: new T.Vector3(0, 0, 1), share: 0, tan: .3, level: .4, reach: 2.6, out: 0 };
    const i = clamp((x - g.x0) / g.d, 0, g.nx - 1.001), j = clamp((y - g.y0) / g.d, 0, g.ny - 1.001), a = i | 0, b = j | 0, u = i - a, v = j - b, v3 = new T.Vector3(); let tan = 0, level = 0;
    for (const [c, r, w] of [[a, b, (1 - u) * (1 - v)], [a + 1, b, u * (1 - v)], [a, b + 1, (1 - u) * v], [a + 1, b + 1, u * v]]) { const k = r * g.nx + c; v3.x += g.v[k * 3] * w / 127; v3.y += g.v[k * 3 + 1] * w / 127; v3.z += g.v[k * 3 + 2] * w / 127; tan += g.s[k] * w / 255; level += g.e[k] * w / 40; }
    const share = v3.length(), dir = share > .01 ? v3.divideScalar(share) : v3.set(0, 0, 1);
    if (dir.z < .4) { const h = Math.hypot(dir.x, dir.y) || 1; dir.set(dir.x / h * .9165, dir.y / h * .9165, .4); }   // a low window would throw shadows across the whole floor
    return { dir, share, tan: clamp(tan, .1, .55), level, reach: 2.6, out: 0 };
  }
  function casters() {
    const list = []; if (!cur || cur.key !== keyNow() || sweep || scanOn() || !cur.g.visible) return list;
    for (const q of Object.values(people)) if (q.g.visible) list.push({ name: 'figure'+q.i, meshes: [q.m], k: 1 });
    const opts = {}; for (const m of cur.opts) if (m.visible && m.isMesh && !m.userData.glass && !m.userData.glow && cur.meta.optFoot?.[m.userData.opt]) (opts[m.userData.opt] ||= []).push(m);
    for (const name in opts) list.push({ name, meshes: opts[name], k: 1, self: true });
    for (const id in cur.doors) { const k = clamp(Math.abs(doorF(cur.meta, id) - bakedAt(cur.meta.doors[id])) * 4, 0, 1), meshes = cur.doors[id].filter(m => m.visible && !m.userData.glass); if (k > .02 && meshes.length) list.push({ name: id, meshes, k, self: true }); }   // a door where the light was baked already has its shadow
    return list;
  }
  function boundsOf(c) {                             // in world axes
    box.makeEmpty(); for (const m of c.meshes) { m.updateWorldMatrix(true, false); if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); box.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld)); }
    return box;
  }
  function aim_(b, dir, up, margin, reach) {          // an orthographic camera looking against dir that holds the box, and reach beyond it
    const mid = b.getCenter(new T.Vector3()); ocam.position.copy(mid).addScaledVector(dir, 10); ocam.up.copy(up); ocam.lookAt(mid); ocam.updateMatrixWorld();
    const inv = ocam.matrixWorld.clone().invert(), lo = new T.Vector3(1e9, 1e9, 1e9), hi = new T.Vector3(-1e9, -1e9, -1e9);
    for (let i = 0; i < 8; i++) { p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(inv); lo.min(p); hi.max(p); }
    Object.assign(ocam, { left: lo.x - margin, right: hi.x + margin, bottom: lo.y - margin, top: hi.y + margin, near: -hi.z - .05, far: -lo.z + .05 + reach }); ocam.updateProjectionMatrix();
    return [ocam.right - ocam.left, ocam.top - ocam.bottom, ocam.far - ocam.near];
  }
  function walls(i, x, y, reach) {                   // the nearest wall edges, for stopping shadows at them
    const near = [];
    for (const w of cur.meta.walls || []) for (let k = 0; k < w.length; k++) { const a = w[k], b = w[(k + 1) % w.length], d = toSegment(x, y, [a, b]); if (d < reach && Math.hypot(a[0] - b[0], a[1] - b[1]) > .05) near.push([d, a, b]); }
    near.sort((a, b) => a[0] - b[0]);
    for (let k = 0; k < DSW; k++) { const q = near[k]; q ? U.dsW.value[i * DSW + k].set(...q[1], ...q[2]) : U.dsW.value[i * DSW + k].set(0, 0, 0, 0); }
  }
  function update(turn) {
    U.dsTurn.value = turn * .618034 % 1;
    let list = casters();
    if (list.length > DSN) { const at = S.mode === 'walk' ? eye : view, far = c => { boundsOf(c).getCenter(p); return Math.hypot(p.x - at.x, -p.z - at.y); }; list = list.map(c => [far(c), c]).sort((a, b) => a[0] - b[0]).slice(0, DSN).map(q => q[1]); }
    const now = (cur ? cur.key + cur.outside : '') + sunOf().toArray() + list.map(c => c.name + c.k.toFixed(3) + c.meshes.map(m => { m.updateWorldMatrix(true, false); return m.matrixWorld.elements.map(v => v.toFixed(3)).join(); }).join(';')).join('|');
    if (now === sig) return; sig = now; draws++;
    for (const m of marked) m.material.uniforms.dsSelf.value = 0; marked = []; info = [];
    U.dsN.value = list.length; if (!list.length) return;
    const keep = [gl.getRenderTarget(), gl.autoClear, gl.getClearColor(new T.Color()), gl.getClearAlpha()];
    gl.setRenderTarget(rt); rt.scissorTest = false; rt.viewport.set(0, 0, rt.width, rt.height); gl.setRenderTarget(rt); gl.clear(); gl.autoClear = false;
    list.forEach((c, i) => {
      if (c.self) for (const m of c.meshes) if (m.material.uniforms?.dsSelf) { m.material.uniforms.dsSelf.value = i + 1; marked.push(m); }
      scenes.clear(); for (const m of c.meshes) { const q = new T.Mesh(m.geometry, flat_); q.matrixAutoUpdate = q.matrixWorldAutoUpdate = false; q.matrixWorld.copy(m.matrixWorld); q.frustumCulled = false; scenes.add(q); }
      const b = boundsOf(c).clone(), mid = b.getCenter(new T.Vector3()), x = mid.x, y = -mid.z, l = lightAt(x, y), margin = clamp(l.tan * l.reach * .7, .06, .45);
      const pass = (tile, dir, up, m, reach, mats) => { const size = aim_(b, dir, up, m, reach), X = tile % 4 * DSTILE, Y = (tile / 4 | 0) * DSTILE; rt.viewport.set(X, Y, DSTILE, DSTILE); rt.scissor.set(X, Y, DSTILE, DSTILE); rt.scissorTest = true; gl.setRenderTarget(rt); gl.render(scenes, ocam);
        mats.value[i].copy(bias).multiply(ocam.projectionMatrix).multiply(ocam.matrixWorldInverse.copy(ocam.matrixWorld).invert()).multiply(toWorld); return size; };
      const [w, h, d] = pass(i * 2, W(l.dir.x, l.dir.y, l.dir.z), Math.abs(l.dir.z) > .98 ? new T.Vector3(1, 0, 0) : new T.Vector3(0, 1, 0), margin, l.reach, U.dsM);
      const [uw, uh, ud] = pass(i * 2 + 1, new T.Vector3(0, -1, 0), new T.Vector3(0, 0, -1), .25, 0, U.dsU);
      U.dsA.value[i].set(w, h, d, l.tan); U.dsB.value[i].set(l.share, l.reach, l.out, margin); U.dsL.value[i].set(l.dir.x, l.dir.y, l.dir.z, c.k);
      U.dsC.value[i].set(x, y, ud, b.min.y - .05); U.dsD.value[i].set(uw, uh, l.level, b.max.y); walls(i, x, y, 3.2);
      info.push({ name: c.name, dir: l.dir.toArray().map(v => +v.toFixed(2)), share: +l.share.toFixed(2), tan: +l.tan.toFixed(2) });
    });
    rt.scissorTest = false; gl.setRenderTarget(keep[0]); gl.autoClear = keep[1]; gl.setClearColor(keep[2], keep[3]);
  }
  return { update, get casters() { return info; }, get draws() { return draws; }, grid: k => grids.get(k) };
})();

// ---------------------------------------------------------------- frame loop
function ground_() {                                 // page colour behind the floors, a soft gradient behind the house
  const bg = getComputedStyle(document.body).backgroundColor, [r, g, b] = bg.match(/[\d.]+/g).map(x => x / 255); gl.setClearColor(bg, 1);
  const dark = r + g + b < 1.5; skyMat.uniforms.bgLow.value.set(r, g, b); skyMat.uniforms.bgTop.value.set(...(dark ? [r * .9 + .030, g * .9 + .055, b * .9 + .095] : [r * .86, g * .91, b * .975]));
}
function size() { gl.setSize(innerWidth, innerHeight, false); cam.aspect = innerWidth / innerHeight; if (cur && !settled && flat()) aim(home(), true); redraw(); }
function setRatio(r) { if (r !== ratio) { ratio = r; gl.setPixelRatio(r); gl.setSize(innerWidth, innerHeight, false); } }
let look = null;                                     // brightness and white balance, following the room you stand in as eyes do
function roomLook() {
  if (S.mode !== 'walk' || cur.outside) return cur.meta; let best = cur.meta, least = 1e9;
  for (const r of cur.meta.heights) if (r.ev && inside(r.poly, eye.x, eye.y)) { r.area ??= Math.abs(r.poly.reduce((s, p, i) => { const q = r.poly[(i + 1) % r.poly.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0)); if (r.area < least) { least = r.area; best = r; } }
  return best;
}
function adapt(dt) {
  const to = roomLook(), ev = to.ev || 1, wb = to.wb || [.975, 1, 1.042], k = !look || look.st !== cur || look.mode !== S.mode || still || dt == null ? 1 : 1 - Math.exp(-dt * 3.2);
  if (k === 1) { look = { st: cur, mode: S.mode, ev, wb: [...wb] }; return; }
  if (Math.abs(look.ev - ev) < .004) return; look.ev += (ev - look.ev) * k; look.wb = look.wb.map((v, i) => v + (wb[i] - v) * k); dirty = true;
}
function render() {
  if (!cur) return;
  const walk = S.mode === 'walk', out = cur.outside; if (sweep) placeTags();
  if (walk) { const h = eyeHeight(); cam.fov = innerWidth < innerHeight ? 80 : 66; cam.near = out ? .08 : .04; cam.far = out ? 300 : 80; cam.position.copy(W(eye.x, eye.y, h)); cam.rotation.set(eye.pitch, eye.yaw - Math.PI / 2, 0, 'YXZ'); cam.updateProjectionMatrix(); cam.updateMatrixWorld(); } else put(cam, view);
  if (!look || look.st !== cur || look.mode !== S.mode) adapt();
  U.exposure.value = out ? (walk ? .80 : .76) : (walk ? 1.3 : 1.17) * look.ev; U.wb.value.set(...(out ? [1, 1, 1] : look.wb));
  U.groundZ.value = site.grade + HEIGHT[site.floor] - HEIGHT[S.floor]; U.bright.value = out ? 0 : .16; U.envKind.value = out ? 2 : PR.st ? 1 : 0;
  relight();
  if (sweep) cam.far += RISE*2, cam.updateProjectionMatrix();
  sky.visible = !scanOn() || walk; skyMat.uniforms.backdrop.value = walk ? 0 : out ? 1 : 2;

  grassUpdate();
  if (DS) DS.update(post.on ? post.n : 0);
  if (post.on) compose(); else { if (walk && !scanOn() && !out) drawMirrors(); drawView(); }
  placeTags(); mapOptions();
}
let last = 0, moved = false, sharpT = 0; const times = [];
function frame(t) {
  requestAnimationFrame(frame); const ms = t - last, dt = Math.min(.05, ms / 1000); last = t; if (!cur) return;
  const f = (keys.has('w') || keys.has('arrowup')) - (keys.has('s') || keys.has('arrowdown')), s = (keys.has('d') || keys.has('arrowright')) - (keys.has('a') || keys.has('arrowleft'));
  if (S.mode === 'walk') {
    let mx = 0, my = 0; if (f || s) { eye.to = null; if (keys.has('arrowleft') || keys.has('arrowright')) { eye.yaw -= s * 1.6 * dt; } const st = keys.has('a') || keys.has('d') ? s : 0, n = (cur.outside ? 2.2 : 1.5) * dt; mx = (Math.cos(eye.yaw) * f + Math.sin(eye.yaw) * st) * n; my = (Math.sin(eye.yaw) * f - Math.cos(eye.yaw) * st) * n; dirty = true; }
    else if (eye.to) { const dx = eye.to[0] - eye.x, dy = eye.to[1] - eye.y, d = Math.hypot(dx, dy), n = Math.min(d, (cur.outside ? 3 : 2.2) * dt); if (d < .02) eye.to = null; else { mx = dx / d * n; my = dy / d * n; } dirty = true; }
    if (mx || my) { const x = eye.x + mx, y = eye.y + my; if (canStand(x, y)) { eye.x = x; eye.y = y; } else if (mx && canStand(x, eye.y)) eye.x = x; else if (my && canStand(eye.x, y)) eye.y = y; else eye.to = null; }
    const z = groundAt(eye.x, eye.y); if (Math.abs(z - eye.z) > .002) { eye.z += (z - eye.z) * Math.min(1, dt * 12); dirty = true; } else eye.z = z;   // steps feel like steps
  } else if (sweep) {
    if (f || s) stopSweep(); else stepSweep(performance.now());
  } else {
    if (f || s) { if (S.mode === 'plan') pan(-s * 500 * dt, f * 500 * dt); else { goal.th += s * 1.4 * dt; goal.ph = clamp(goal.ph - f * 1.1 * dt, .12, maxTilt()); settled = true; } dirty = true; }
    const k = still ? 1 : 1 - Math.exp(-dt * 11); for (const q of KEYS) { const d = goal[q] - view[q]; if (Math.abs(d) > 1e-4) { view[q] += d * k; dirty = true; } else if (view[q] !== goal[q]) { view[q] = goal[q]; dirty = true; } }   // the landing frame counts as still: markers and sharpening start
  }
  adapt(dt); const doorMoved = stepDoors(performance.now());
  if (doorMoved) dirty = true; else if (PR.queue.length) stepProbe();
  if (grassWind(t, dt)) dirty = true;
  stepHover(t, doorMoved);                            // hover: at most once per animation frame
  if (dirty) {
    dirty = false; post.n = 0; const moving = drag && drag.moved > 3 || keys.size || eye.to && S.mode === 'walk' || KEYS.some(q => view[q] !== goal[q]) && flat();
    if (moving && moved && ms < 200) { times.push(ms); if (times.length >= 40) { const m = times.sort((a, b) => a - b)[20]; if (m > 23) moveRatio = Math.max(Math.min(1, DPR), moveRatio - .25); else if (m < 17.5) moveRatio = Math.min(DPR, moveRatio + .25); times.length = 0; } }
    moved = !!moving; setRatio(moving ? moveRatio : DPR); render(); clearTimeout(sharpT); if (ratio < DPR) sharpT = setTimeout(redraw, 250);
  } else if (post.on && post.n && post.n < STILL) render();   // nothing moved: sharpen
  else if (overlayDirty) { if (post.on && post.n) { gl.autoClear = false; draw(showMat, null); if (lines.children.length) { gl.clearDepth(); gl.render(lines, cam); } gl.autoClear = true; placeTags(); } else render(); }   // only the measuring preview changed: no new frame of the house
  overlayDirty = false;
}
addEventListener('resize', size); new MutationObserver(() => { ground_(); redraw(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] }); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { ground_(); redraw(); });
ground_(); size(); requestAnimationFrame(frame);
if (config.figures) config.figureHeights.forEach(addFigure);
initHeight(); show(true);
if (location.hash === '#test') window.TEST = { DS, post, S, T, W, view, goal, eye, people, pick, doorAt, toggleDoor, doorF, stepDoors, show, setMode, aim, whereIs, placePeople, canStand, headroom, press, groundAt, gl, render, redraw, PR, U, scene,
  get cam() { return cam; }, get cur() { return cur; }, get tape() { return tape; }, get ghost() { return ghost; }, get start() { return start; }, get meas() { return meas; }, measureClick, preview, choose, unmeasure, get ratio() { return ratio; }, get picks() { return picks; }, panel, shafts, get sweep() { return sweep; }, ready, stack, HEIGHT, arrange, clearTape, grass: GR };
