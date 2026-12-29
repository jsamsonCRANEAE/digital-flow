// Small, dependency-free indicators. Every function looks only backwards from the last bar.
export const DAY = 864e5;

export const mean = a => a.reduce((x, y) => x + y, 0) / a.length;

export function stdev(a) {
  const m = mean(a);
  return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / Math.max(1, a.length - 1));
}

export function median(a) {
  const b = [...a].sort((x, y) => x - y), n = b.length;
  return n % 2 ? b[(n - 1) / 2] : (b[n / 2 - 1] + b[n / 2]) / 2;
}

/** Simple moving average of the last n closes, or null when there is not enough history. */
export function sma(bars, n) {
  if (bars.length < n) return null;
  let s = 0;
  for (let i = bars.length - n; i < bars.length; i++) s += bars[i].c;
  return s / n;
}

/** Average true range over n bars: the size of a normal daily move, in price units. */
export function atr(bars, n = 14) {
  if (bars.length < n + 1) return null;
  let s = 0;
  for (let i = bars.length - n; i < bars.length; i++) {
    const b = bars[i], p = bars[i - 1].c;
    s += Math.max(b.h - b.l, Math.abs(b.h - p), Math.abs(b.l - p));
  }
  return s / n;
}

export function highestClose(bars, n) {
  let m = -Infinity;
  for (let i = Math.max(0, bars.length - n); i < bars.length; i++) m = Math.max(m, bars[i].c);
  return m;
}

/** Return over the last n bars, or null. */
export function change(bars, n) {
  if (bars.length <= n) return null;
  return bars.at(-1).c / bars.at(-1 - n).c - 1;
}

/** Standard deviation of daily log returns over n bars. */
export function volatility(bars, n = 30) {
  if (bars.length <= n) return null;
  const r = [];
  for (let i = bars.length - n; i < bars.length; i++) r.push(Math.log(bars[i].c / bars[i - 1].c));
  return stdev(r);
}

export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
