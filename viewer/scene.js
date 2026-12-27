import * as T from 'three';

// Neutral scale mannequins. One mesh each for picking, shadow maps and reflections.
// All centres and radii are fractions of standing height, in local Z-up space.
export function mannequin(h, index) {
  const positions = [], normals = [], colors = [], indices = [];
  const body = index % 2 ? [204, 143, 86] : [72, 128, 123], joint = body.map(c => Math.round(c * .74));
  function part(x,y,z,rx,ry,rz,color=body,tilt=0) {
    const shape = new T.SphereGeometry(1,18,12);
    shape.scale(rx*h,ry*h,rz*h).rotateY(tilt).translate(x*h,y*h,z*h);
    const offset = positions.length / 3, {position,normal} = shape.attributes;
    positions.push(...position.array); normals.push(...normal.array);
    for (let i = 0; i < position.count; i++) colors.push(...color, Math.round(222+28*normal.getZ(i)));
    for (const i of shape.index.array) indices.push(offset+i);
    shape.dispose();
  }
  part(0,0,.934,.049,.056,.066);
  part(0,0,.863,.029,.03,.045,joint);
  part(0,0,.741,.112,.071,.135);
  part(0,0,.622,.084,.058,.094);
  part(0,0,.542,.096,.067,.067);
  for (const s of [-1,1]) {
    part(.055*s,0,.4,.049,.055,.144);
    part(.058*s,0,.273,.034,.034,.037,joint);
    part(.06*s,0,.159,.035,.039,.119);
    part(.06*s,.032,.028,.034,.073,.028);
    part(.111*s,0,.735,.034,.038,.104,body,-.15*s);
    part(.126*s,0,.636,.025,.026,.027,joint);
    part(.131*s,.01,.555,.026,.031,.088,body,-.06*s);
    part(.137*s,.022,.448,.018,.029,.048);
  }
  const b = new T.BufferGeometry();
  b.setAttribute('position',new T.Float32BufferAttribute(positions,3));
  b.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
  b.setAttribute('tint',new T.Uint8BufferAttribute(colors,4,true));
  b.setIndex(indices); b.computeBoundingBox();
  return b;
}

// Split only the special faces within a batch. Keep vertex buffers shared.
export function surfaces(b, row, roles) {
  if (!['base','top'].includes(row.layer) || row.door) return [['', b]];
  const use = Object.entries(roles).filter(([k,r]) => r.tex === row.tex && (!row.opt || k === 'glow'));
  if (!use.length) return [['', b]];
  const tint = b.attributes.tint.array, f = b.index.array, byRole = new Map();
  for (let i = 0; i < f.length; i += 3) {
    const k = 4*f[i];
    let role = '';
    for (const [key,{tint:c}] of use) if (c[0]===tint[k] && c[1]===tint[k+1] && c[2]===tint[k+2] && c[3]===tint[k+3]) {
      role = key; break;
    }
    if (!byRole.has(role)) byRole.set(role, []);
    byRole.get(role).push(f[i], f[i+1], f[i+2]);
  }
  return [...byRole].map(([role, indices]) => {
    if (indices.length === f.length) return [role,b];
    const part = new T.BufferGeometry();
    for (const [name,attr] of Object.entries(b.attributes)) part.setAttribute(name,attr);
    part.setIndex(indices); part.boundingSphere = b.boundingSphere;
    return [role,part];
  });
}
