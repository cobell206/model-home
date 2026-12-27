import * as T from 'three';
const unpack = (s, Type) => { if (s instanceof ArrayBuffer) return new Type(s); const a = atob(s), u = new Uint8Array(a.length); for (let i = 0; i < a.length; i++) u[i] = a.charCodeAt(i); return new Type(u.buffer); };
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

async function bytes(name) {
  const response = await fetch('data/'+name);
  if (!response.ok) throw Error(name);
  return response;
}
function geometry(r) {
    const Normals = Int16Array;
    const b = new T.BufferGeometry(), at = (n, Type, s, a, norm) => b.setAttribute(n, new T.BufferAttribute(unpack(a, Type), s, norm));
    at('position', Int16Array, 3, r.p); at('normal', Normals, 3, r.nr, true); at('uv', Float32Array, 2, r.uv); at('luv', Uint16Array, 2, r.t, true); at('tint', Uint8Array, 4, r.c, true); at('vlit', Uint8Array, 4, r.l, true);
    b.setIndex(new T.BufferAttribute(unpack(r.f, Uint32Array), 1));
    return b;
}

const maps = new Map();
function texture(file) {
  if (!maps.has(file)) maps.set(file, new T.TextureLoader().loadAsync('data/'+file+'.webp').then(t => {
    t.flipY = false;
    if (file.startsWith('tex-')) {
      t.wrapS = t.wrapT = T.RepeatWrapping;
      t.anisotropy = 4;
    } else {
      t.generateMipmaps = false;
      t.minFilter = T.LinearFilter;
    }
    return t;
  }));
  return maps.get(file);
}

async function surface(r, meta, light, direction, sun) {
  if (r.layer === 'glass') return new T.MeshBasicMaterial({
    color: 0x97b9c3, transparent: true, opacity: .15, depthWrite: false
  });
  const [albedo, detail] = r.tex ? await Promise.all([texture('tex-'+r.tex), texture('tex-'+r.tex+'-n')]) : [];
  return new T.ShaderMaterial({
    uniforms: {
      light: { value: light }, direction: { value: direction }, scale: { value: meta.scale },
      albedo: { value: albedo }, detail: { value: detail }, sun: { value: new T.Vector3(...sun) },
      balance: { value: new T.Vector3(...meta.wb).multiplyScalar(meta.ev) },
      hover: { value: 0 }
    },
    defines: { TEXTURED: r.tex ? 1 : 0, CUT_FACE: r.layer === 'cap' ? 1 : 0 },
    vertexShader: `
      attribute vec4 tint, vlit;
      attribute vec2 luv;
      varying vec2 vUv, vLight;
      varying vec4 color, baked;
      varying vec3 n;
      void main() {
        color=tint; vUv=uv; vLight=luv; baked=vlit; n=normal;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader: `
      uniform sampler2D light, direction, albedo, detail;
      uniform float scale, hover;
      uniform vec3 balance, sun;
      varying vec2 vUv, vLight;
      varying vec4 color, baked;
      varying vec3 n;
      void main() {
        vec3 base=color.rgb;
        vec3 irradiance=mix(texture2D(light,vLight).rgb,baked.rgb,baked.a);
        float grain=1.;
        #if TEXTURED
          base *= texture2D(albedo,vUv).rgb;
          vec3 relief=texture2D(detail,vUv).rgb;
          vec3 d=mix(texture2D(direction,vLight).rgb*2.-1.,sun,baked.a);
          vec3 u=abs(n.z)>.9?vec3(1.,0.,0.):normalize(cross(vec3(0.,0.,1.),n));
          grain+=dot(relief.xy-.5,vec2(dot(u,d),dot(cross(n,u),d)))*.52;
        #endif
        vec3 c=pow(base,vec3(2.2))*max(vec3(.068),irradiance*irradiance*scale*balance)*grain;
        c=pow(c*1.65/(.78+c*1.45),vec3(.4545));
        #if CUT_FACE
          c=base;
        #endif
        gl_FragColor=vec4(mix(c,vec3(.98,.73,.28),hover),1.);
      }`
  });
}

export async function loadState(key, floor, config) {
  const [rows, light, direction] = await Promise.all([
    floorRows(key), texture(key+'-light'), texture(key+'-dir')
  ]);
  const [meta, ...recs] = rows, g = new T.Group(), doors = {};
  meta.floorName = floor.id;
  g.rotation.x = -Math.PI / 2;
  g.position.y = floor.elevation;
  const meshes = await Promise.all(recs.filter(r => r.layer !== 'roof').map(async r => {
    const m = new T.Mesh(geometry(r), await surface(r,meta,light,direction,config.sun));
    m.scale.setScalar(meta.q);
    m.userData = { layer:r.layer, opt:r.opt, door:r.door };
    if (r.door) (doors[r.door] ??= []).push(m);
    return m;
  }));
  g.add(...meshes);
  // The plan outline stops at the walls. Include yards and decks in framing,
  // leaving the distant Walk backdrop on the top layer out of the calculation.
  const extent = new T.Box3();
  for (const m of meshes) if (m.userData.layer==='base' && !m.userData.door) {
    m.geometry.computeBoundingBox();
    extent.union(m.geometry.boundingBox);
  }
  const {min,max}=extent;
  const bounds=extent.isEmpty()?meta.bounds:[min.x,min.y,max.x,max.y].map(v=>v*meta.q);
  return { key, meta, g, doors, meshes, bounds, elevation:floor.elevation };
}

// Neutral scale references. Each pair uses the selected project's eye levels.
export function markers(heights) {
  const group = new T.Group();
  for (const [i,h] of heights.slice(0,2).entries()) {
    const figure = new T.Group();
    const mat = new T.MeshStandardMaterial({color: i ? 0xcfb07e : 0x56756f, roughness: .85});
    function part(x,y,rx,ry,rz) {
      const m = new T.Mesh(new T.SphereGeometry(1,16,12),mat);
      m.scale.set(rx,ry,rz);
      m.position.set(x,y,0);
      figure.add(m);
    }
    part(0,1,.061,.073,.066);
    part(0,.729,.122,.218,.077);
    for (const s of [-1,1]) {
      part(s*.057,.285,.048,.285,.055);
      part(s*.132,.717,.032,.199,.039);
    }
    figure.scale.setScalar(h);
    figure.position.x = i*.58;
    group.add(figure);
  }
  return group;
}
