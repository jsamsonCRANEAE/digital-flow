import * as THREE from 'three';

/** One frame of stick input for a camera that circles a point. Radians, shares of the view, and a power of the distance. */
export interface Steer { turn: number; tilt: number; slideX: number; slideY: number; near: number }
interface Orbit { target: THREE.Vector3; minDistance: number; maxDistance: number; minPolarAngle: number; maxPolarAngle: number }
const S = new THREE.Spherical(), A = new THREE.Vector3(), B = new THREE.Vector3();
/** Moves the camera the way dragging with a mouse would, within the same limits. */
export function steer(cam: THREE.PerspectiveCamera, c: Orbit, s: Steer) {
  A.copy(cam.position).sub(c.target); S.setFromVector3(A); S.theta -= s.turn; S.phi = Math.max(c.minPolarAngle + 1e-4, Math.min(c.maxPolarAngle - 1e-4, S.phi - s.tilt)); S.radius = Math.max(c.minDistance, Math.min(c.maxDistance, S.radius * Math.exp(-s.near))); S.makeSafe();
  if (s.slideX || s.slideY) { const h = 2 * S.radius * Math.tan((cam.fov * Math.PI) / 360); cam.updateMatrixWorld(); c.target.addScaledVector(A.setFromMatrixColumn(cam.matrixWorld, 0), s.slideX * h).addScaledVector(B.setFromMatrixColumn(cam.matrixWorld, 1), -s.slideY * h); }
  cam.position.setFromSpherical(S).add(c.target); cam.lookAt(c.target);
}
/** Something in a 3D view that can be picked, and where it is on the page. */
export interface Mark { id: string; x: number; y: number }
export interface Stage { readonly canvas: HTMLElement; steer(s: Steer): void; spots(): Mark[]; /** What a press at this place would pick. */ under?(x: number, y: number): string | null }
const P = new THREE.Vector3();
/** Where a point in the room is on the page, or null when it is out of view. */
export function onPage(p: THREE.Vector3, cam: THREE.Camera, b: DOMRect, id: string): Mark | null { P.copy(p).project(cam); return P.z < 1 && Math.abs(P.x) < 1 && Math.abs(P.y) < 1 ? { id, x: b.left + ((P.x + 1) / 2) * b.width, y: b.top + ((1 - P.y) / 2) * b.height } : null; }
