export function strip(b: Uint8Array): Uint8Array;
export function unexport(b: Uint8Array, keep: RegExp): Uint8Array;
export function file(root: string, which: 'engine' | 'waves'): Uint8Array;
export function parts(root: string): Map<string, Uint8Array>;
export function physAssets(): any;
