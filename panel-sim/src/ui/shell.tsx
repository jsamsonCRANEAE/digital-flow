import { useEffect, useRef, type ReactNode } from 'react';

export const darkNow = () => { const t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches; };

export function Menu({ label, children }: { label: ReactNode; children: ReactNode }) { const r = useRef<HTMLDetailsElement>(null); useEffect(() => { const h = (e: PointerEvent) => { if (!r.current?.contains(e.target as Node)) r.current?.removeAttribute('open'); }; addEventListener('pointerdown', h, true); return () => removeEventListener('pointerdown', h, true); }, []); return <details className="menu" ref={r} onKeyDown={e => e.key === 'Escape' && r.current?.removeAttribute('open')}><summary>{label}</summary><div onClick={() => r.current?.removeAttribute('open')}>{children}</div></details>; }
