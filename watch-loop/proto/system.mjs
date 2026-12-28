// The system diagram: what sits inside the case, what stays outside, and what crosses.
const box = (x, y, w, h, t, s, hot) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="${hot ? 'var(--teal)' : 'var(--bg)'}" stroke="${hot ? 'none' : 'currentColor'}" stroke-width="1.2"/><text x="${x + w / 2}" y="${y + h / 2 + (s ? -3 : 5)}" text-anchor="middle"${hot ? ' style="fill:var(--bg)"' : ''}>${t}</text>${s ? `<text class="s" x="${x + w / 2}" y="${y + h / 2 + 14}" text-anchor="middle"${hot ? ' style="fill:var(--bg)"' : ''}>${s}</text>` : ''}`;
const arrow = (p, dash) => `<polyline points="${p}" fill="none" stroke="${dash ? 'var(--bad)' : 'currentColor'}" stroke-width="${dash ? 2 : 1.3}"${dash ? ' stroke-dasharray="5 4"' : ''} marker-end="url(#${dash ? 'ar' : 'ak'})"/>`;
const label = (x, y, t, a = 'middle', c = '') => `<text class="s" x="${x}" y="${y}" text-anchor="${a}"${c}>${t}</text>`;
export const SVG = `<svg id="sys" viewBox="0 0 1000 440" role="img" aria-label="Block diagram. The chip in the middle talks to the display, knob sensor, motion sensor, light sensor and motor driver. Only magnetism, light, movement and vibration cross the case wall.">
<defs><marker id="ak" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 0L8 4L0 8z" fill="currentColor"/></marker><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M0 0L8 4L0 8z" fill="var(--bad)"/></marker></defs>
<rect x="190" y="14" width="620" height="412" rx="14" fill="none" stroke="currentColor" stroke-width="5" opacity=".28"/><text class="s" x="500" y="414" text-anchor="middle">Sealed steel case</text>
${box(20, 60, 120, 52, 'Orange knob', 'with a magnet')}${box(20, 170, 120, 52, 'Your wrist')}${box(20, 290, 120, 52, 'Phone screen', 'flashing')}${box(860, 60, 120, 52, 'Your eyes')}${box(860, 230, 120, 52, 'Your wrist')}
${box(240, 60, 130, 52, 'Knob sensor')}${box(240, 170, 130, 52, 'Motion sensor')}${box(240, 290, 130, 52, 'Light sensor')}
${box(450, 120, 130, 150, 'Chip', 'asleep 99% of the time', 1)}
${box(660, 60, 120, 52, 'E-ink display')}${box(660, 230, 120, 52, 'Motor and driver')}${box(450, 330, 130, 52, 'Coin cell', 'CR2450')}
${arrow('140,86 238,86', 1)}${label(165, 76, 'field')}${arrow('140,196 238,196', 1)}${label(165, 186, 'lift')}${arrow('140,316 238,316', 1)}${label(165, 306, 'light')}
${arrow('780,86 858,86', 1)}${arrow('780,256 858,256', 1)}${label(832, 246, 'buzz')}
${arrow('370,86 410,86 410,150 448,150')}${label(376, 76, 'turn, press', 'start')}${arrow('370,196 448,196')}${label(409, 186, 'wake up')}${arrow('370,316 410,316 410,240 448,240')}${label(374, 334, 'time, alarms', 'start')}
${arrow('580,150 620,150 620,86 658,86')}${label(618, 76, 'picture')}${arrow('580,240 620,240 620,256 658,256')}${label(600, 232, 'pulse')}
${arrow('515,330 515,272')}${label(523, 306, 'always on', 'start')}${arrow('580,356 720,356 720,284')}${label(728, 312, 'on only', 'start')}${label(728, 326, 'to buzz', 'start')}${arrow('580,356 640,356 640,100 658,100')}${label(648, 176, 'on only', 'start')}${label(648, 190, 'to draw', 'start')}
</svg>`;
