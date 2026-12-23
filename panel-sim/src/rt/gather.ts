import * as THREE from 'three';
import { MeshBVH, MeshBVHUniformStruct, SAH } from 'three-mesh-bvh';

/** Turns whatever is on show in a three.js scene into flat tables a shader can read. */
export const WIDE = 4096, PAGE = 2048, MAT_TEXELS = 8;
/** Things drawn on top of the picture, such as the selection box and name tags. Never traced. */
export const OVERLAY = 1;
type Mat = THREE.MeshStandardMaterial;
export interface Source { m: Mat; tint?: THREE.Color; key: string; /** Out of the eye's way, but still stopping and returning light: a ceiling or wall lifted off to look inside. */ hide?: boolean }
/** A lamp with its measured light: share of its light by direction (181 angles up from straight down, by 37 round it), and which way it lies. */
export interface Beam { table: Float32Array; cs: number; sn: number }
export interface Solid { o: THREE.Mesh; s: number; at: THREE.Matrix4 }
export interface Geo { tris: number; pos: Float32Array; nuv: Float32Array; nodes: Float32Array; depth: number; mat: Uint16Array; area: Float32Array }

const shown = (o: THREE.Object3D): o is THREE.Mesh => { const m = o as THREE.Mesh, s = m.material as THREE.Material; return !!m.isMesh && !o.layers.isEnabled(OVERLAY) && !!s && !Array.isArray(s) && s.visible && s.depthTest && !!m.geometry?.attributes.position; };
/** Every visible solid with the material it wears. Instances are listed one by one. */
export function survey(root: THREE.Object3D) {
  const solids: Solid[] = [], src: Source[] = [], ids = new Map<string, number>(), c = new THREE.Color(), one = new THREE.Matrix4();
  const id = (m: Mat, tint?: THREE.Color, hide = false) => { const key = m.uuid + (tint ? tint.getHexString() : '') + (hide ? '/hid' : ''); let n = ids.get(key); if (n === undefined) { ids.set(key, (n = src.length)); src.push({ m, tint: tint?.clone(), key, hide }); } return n; };
  root.updateMatrixWorld(); root.traverseVisible(o => {
    if (!shown(o)) return; const m = o.material as Mat, q = o as THREE.InstancedMesh; if (!q.isInstancedMesh) { solids.push({ o, s: id(m), at: o.matrixWorld }); return; }
    for (let i = 0; i < q.count; i++) { q.getMatrixAt(i, one); if (Math.abs(one.determinant()) < 1e-12) continue; if (q.instanceColor) q.getColorAt(i, c); solids.push({ o, s: id(m, q.instanceColor ? c : undefined), at: one.clone().premultiply(q.matrixWorld) }); }
  });
  if (root.userData.shut) root.traverse(o => { if (!o.userData.shell || !shown(o)) return; let seen = true; for (let q: THREE.Object3D | null = o; q; q = q.parent) seen &&= q.visible; if (!seen) solids.push({ o, s: id(o.material as Mat, undefined, true), at: o.matrixWorld }); });
  return { solids, src };
}

/** Octahedral packing: a unit vector in two numbers. */
export function oct(x: number, y: number, z: number): [number, number] { const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; let a = x / s, b = y / s; if (z < 0) { const t = a; a = (1 - Math.abs(b)) * (t < 0 ? -1 : 1); b = (1 - Math.abs(t)) * (b < 0 ? -1 : 1); } return [a, b]; }

/** One world-space triangle soup, in the order of its bounding-box tree. */
export function build(solids: Solid[]): Geo {
  const count = (g: THREE.BufferGeometry) => Math.floor((g.index ? g.index.count : g.attributes.position.count) / 3); let n = 0; for (const s of solids) n += count(s.o.geometry);
  const P = new Float32Array(n * 9), N = new Float32Array(n * 12), T = new Uint16Array(n), v = new THREE.Vector3(), nm = new THREE.Matrix3(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(); let t = 0;
  for (const { o, s, at } of solids) {
    const g = o.geometry, p = g.attributes.position, nr = g.attributes.normal, uv = g.attributes.uv, ix = g.index, k = count(g), flip = at.determinant() < 0; nm.getNormalMatrix(at);
    for (let i = 0; i < k; i++, t++) {
      T[t] = s; for (let j = 0; j < 3; j++) { const q = flip && j ? 3 - j : j, e = ix ? ix.getX(i * 3 + q) : i * 3 + q; v.fromBufferAttribute(p, e).applyMatrix4(at).toArray(P, t * 9 + j * 3); if (nr) { v.fromBufferAttribute(nr, e).applyMatrix3(nm).normalize(); const w = oct(v.x, v.y, v.z); N[t * 12 + j * 4] = w[0]; N[t * 12 + j * 4 + 1] = w[1]; } if (uv) { N[t * 12 + j * 4 + 2] = uv.getX(e); N[t * 12 + j * 4 + 3] = uv.getY(e); } }
      if (!nr) { a.fromArray(P, t * 9); b.fromArray(P, t * 9 + 3).sub(a); c.fromArray(P, t * 9 + 6).sub(a); b.cross(c).normalize(); const w = oct(b.x, b.y, b.z); for (let j = 0; j < 3; j++) { N[t * 12 + j * 4] = w[0]; N[t * 12 + j * 4 + 1] = w[1]; } }
    }
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); const ix = new Uint32Array(n * 3); for (let i = 0; i < ix.length; i++) ix[i] = i; g.setIndex(new THREE.BufferAttribute(ix, 1));
  const bvh = new MeshBVH(g, { strategy: SAH, maxLeafSize: 4, maxDepth: 40 } as object), u = new MeshBVHUniformStruct() as unknown as { updateFrom(b: MeshBVH): void; dispose(): void; bvhBounds: THREE.DataTexture; bvhContents: THREE.DataTexture }; u.updateFrom(bvh);
  const bounds = u.bvhBounds.image.data as unknown as Float32Array, info = u.bvhContents.image.data as unknown as Uint32Array; let live = 0, depth = 0;
  // Walk once to count the nodes and the deepest branch, which sets the shader's stack.
  const st: [number, number][] = [[0, 1]]; while (st.length) { const [i, d] = st.pop()!; live = Math.max(live, i + 1); depth = Math.max(depth, d); if (!(info[i * 2] & 0xffff0000)) st.push([i + 1, d + 1], [i + info[i * 2 + 1], d + 1]); }
  const row = WIDE * 4, pad = (texels: number) => new Float32Array(Math.max(1, Math.ceil(texels / WIDE)) * row), nodes = pad(live * 2), pos = pad(n * 3), nuv = pad(n * 3), mat = new Uint16Array(n), area = new Float32Array(n);
  for (let i = 0; i < live; i++) { const leaf = !!(info[i * 2] & 0xffff0000); for (let j = 0; j < 3; j++) { nodes[i * 8 + j] = bounds[i * 8 + j]; nodes[i * 8 + 4 + j] = bounds[i * 8 + 4 + j]; } nodes[i * 8 + 3] = leaf ? -(info[i * 2] & 0xffff) : info[i * 2]; nodes[i * 8 + 7] = info[i * 2 + 1]; }
  const order = g.index!.array; for (let i = 0; i < n; i++) { const q = order[i * 3] / 3 | 0; mat[i] = T[q]; for (let j = 0; j < 3; j++) { const e = order[i * 3 + j]; for (let k = 0; k < 3; k++) pos[i * 12 + j * 4 + k] = P[e * 3 + k]; for (let k = 0; k < 4; k++) nuv[i * 12 + j * 4 + k] = N[e * 4 + k]; } pos[i * 12 + 3] = T[q]; a.fromArray(P, q * 9); b.fromArray(P, q * 9 + 3).sub(a); c.fromArray(P, q * 9 + 6).sub(a); area[i] = b.cross(c).length() / 2; }
  g.dispose(); u.dispose(); return { tris: n, pos, nuv, nodes, depth, mat, area };
}

/* ----------------------------------------------------------------- pictures */
export interface Spot { x: number; y: number; w: number; h: number; page: number }
/** Shelf packing with a one-pixel margin. Sizes over a page are the caller's to shrink first. */
export function pack(sizes: [number, number][], page = PAGE): { spots: Spot[]; pages: number } {
  const spots: Spot[] = new Array(sizes.length), order = sizes.map((_, i) => i).sort((a, b) => sizes[b][1] - sizes[a][1]); let x = 0, y = 0, tall = 0, p = 0;
  for (const i of order) { const [w, h] = sizes[i]; if (x + w + 2 > page) { x = 0; y += tall; tall = 0; } if (y + h + 2 > page) { p++; x = y = tall = 0; } spots[i] = { x: x + 1, y: y + 1, w, h, page: p }; x += w + 2; tall = Math.max(tall, h + 2); }
  return { spots, pages: sizes.length ? p + 1 : 1 };
}
const ready = (t: THREE.Texture | null | undefined): t is THREE.Texture => !!t && !!(t.image as { width?: number })?.width;
export const pictures = (src: Source[]) => { const s = new Set<THREE.Texture>(); for (const { m } of src) for (const t of [m.map, m.normalMap]) if (ready(t)) s.add(t); return [...s]; };
export function atlas(ts: THREE.Texture[]) {
  const size = ts.map(t => { const i = t.image as { width: number; height: number }, k = Math.min(1, (PAGE - 2) / Math.max(i.width, i.height)); return [Math.max(1, Math.floor(i.width * k)), Math.max(1, Math.floor(i.height * k))] as [number, number]; }), { spots, pages } = pack(size), data = new Uint8Array(PAGE * PAGE * 4 * pages);
  const cv = document.createElement('canvas'); cv.width = cv.height = PAGE; const c = cv.getContext('2d', { willReadFrequently: true })!;
  for (let p = 0; p < pages; p++) { c.clearRect(0, 0, PAGE, PAGE); ts.forEach((t, i) => { const s = spots[i]; if (s.page === p) c.drawImage(t.image as CanvasImageSource, s.x, s.y, s.w, s.h); }); data.set(c.getImageData(0, 0, PAGE, PAGE).data, p * PAGE * PAGE * 4); }
  return { data, pages, at: new Map(ts.map((t, i) => [t, spots[i]])) };
}

/* ---------------------------------------------------------------- materials */
/** Eight texels a material: colour and roughness; glow and metalness; coat, coat roughness, opacity, kind; bump, specular; then the two pictures. */
export function table(src: Source[], at: Map<THREE.Texture, Spot>) {
  const d = new Float32Array(Math.max(1, src.length) * MAT_TEXELS * 4), lum = new Float32Array(src.length), c = new THREE.Color(), beams: Float32Array[] = [];
  src.forEach(({ m, tint, hide }, i) => {
    const o = i * MAT_TEXELS * 4, x = m as THREE.MeshPhysicalMaterial, basic = !!(m as unknown as THREE.MeshBasicMaterial).isMeshBasicMaterial; c.copy(m.color ?? c.set('#888')); if (tint) c.multiply(tint);
    // A plain-coloured material is ink on a surface, unless it says it is lit from inside.
    const lit = m.userData.lit as number | undefined, e = m.emissive ? m.emissive.clone().multiplyScalar(m.emissiveIntensity) : new THREE.Color(0, 0, 0); if (lit) e.copy(c).multiplyScalar(lit); const map = ready(m.map) ? at.get(m.map) : undefined, bump = ready(m.normalMap) ? at.get(m.normalMap) : undefined;
    const glass = m.transparent && !m.map && m.opacity < 1 && (m.roughness ?? 1) < 0.25; d.set([c.r, c.g, c.b, basic ? 0.6 : m.roughness ?? 0.6, e.r, e.g, e.b, m.metalness ?? 0, x.clearcoat ?? 0, x.clearcoatRoughness ?? 0, m.transparent ? m.opacity : 1, hide ? 3 : glass ? 2 : m.transparent ? 1 : 0, m.normalScale?.x ?? 1, x.specularIntensity ?? 1, lit && map ? 1 : 0, 0], o);
    const pic = (s: Spot | undefined, t: THREE.Texture | null | undefined, k: number) => { d.set(s && t ? [s.x, s.y, s.w, s.h, t.repeat.x, t.repeat.y, t.offset.x, t.offset.y] : [0, 0, 0, 0, 1, 1, 0, 0], o + 16 + k * 8); }; pic(map, m.map, 0); pic(bump, m.normalMap, 1); d[o + 15] = (map ? map.page + 1 : 0) + 256 * (bump ? bump.page + 1 : 0);
    const beam = m.userData.beam as Beam | undefined; if (beam) { let k = beams.indexOf(beam.table); if (k < 0) k = beams.push(beam.table) - 1; d[o + 14] = 2 + k; d[o + 24] = beam.cs; d[o + 25] = beam.sn; }
    lum[i] = 0.2126 * e.r + 0.7152 * e.g + 0.0722 * e.b;
  });
  return { data: d, lum, beams };
}
/** The triangles that give off light, with a running total of their power to pick from. */
export function lamps(g: Geo, lum: Float32Array) {
  const id: number[] = [], sum: number[] = []; let total = 0; for (let i = 0; i < g.tris; i++) { const e = lum[g.mat[i]]; if (e > 1e-4 && g.area[i] > 0) { total += e * g.area[i]; id.push(i); sum.push(total); } }
  const d = new Float32Array(Math.max(1, Math.ceil(id.length / WIDE)) * WIDE * 4); id.forEach((t, i) => { d[i * 4] = t; d[i * 4 + 1] = sum[i] / total; }); return { data: d, count: id.length, total };
}
