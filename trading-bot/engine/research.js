import { atr, change, clamp, highestClose, median, sma, volatility } from './math.js';

// Fixed, conventional trend-following settings. See README "Why these rules".
export const RULES = {
  minBars: 60,            // days of history before a coin can be judged
  minDailyDollars: 1e6,   // median dollars traded a day
  nearHigh: 0.97,         // price must be within 3% of its 20-day high
  roomDays: 50,           // optional: skip bounces inside a bigger fall,
  maxRoom: 0,             // ...by asking for a price within this share of the 50-day high (0 = off)
  large: 10,              // this many of the busiest coins count as large
  maxStretch: 4,          // no buying more than 4 normal days above the 20-day average
  moodDays: 100,          // bitcoin above its 100-day average = friendly market
  confirmDays: 0,         // optional: buy only while bitcoin is also above this shorter average (0 = off)
};

/** Is the whole market friendly? Coins mostly rise and fall with bitcoin, so bitcoin decides. */
export function marketMood(btc, rules = RULES) {
  const avg = btc && sma(btc, rules.moodDays);
  if (!avg) return { ok: false, buy: false, known: false, gap: 0, avg: null, price: btc?.at(-1)?.c ?? null };
  const gap = btc.at(-1).c / avg - 1;
  return { ok: gap > 0, buy: gap > 0 && (!rules.confirmDays || btc.at(-1).c > sma(btc, rules.confirmDays)), known: true, gap, avg, price: btc.at(-1).c };
}

/** Pegged to a currency: a month within 3% of one dollar, or days that barely move. Catches new dollar coins before anyone lists them by name. */
function pegged(bars) {
  const month = bars.slice(-30);
  return month.every(b => Math.abs(b.c - 1) < 0.03) || median(month.map(b => (b.h - b.l) / b.c)) < 0.005;
}

/** Score one coin 0-100 and say, in one plain line, what it would need to be bought. */
export function evaluate(sym, cat, bars, rules = RULES) {
  const price = bars.at(-1)?.c ?? null;
  const out = { sym, cat, price, score: 0, ok: false, code: '', why: '', month: change(bars, 30), dayMove: null,
    spark: bars.slice(-40).map(b => b.c) };
  if (bars.length < rules.minBars) {
    out.code = 'new'; out.why = `Too new: ${bars.length} of ${rules.minBars} days of history`;
    return out;
  }
  const s20 = sma(bars, 20), s50 = sma(bars, 50), range = atr(bars), vol = volatility(bars);
  const dollars = median(bars.slice(-30).map(b => b.c * b.v));
  out.dollars = dollars;
  const high = highestClose(bars, 20), month = out.month, quarter = change(bars, Math.min(90, bars.length - 1));
  const stretch = range ? (price - s20) / range : 0;
  out.atr = range; out.sma50 = s50; out.dayMove = range / price;

  // Momentum is measured in units of the coin's own noise, so a wild meme coin gets no head start.
  const noise = Math.max(vol, 0.005);
  const pace = clamp((month / (noise * Math.sqrt(30)) + quarter / (noise * Math.sqrt(90))) / 2, -2, 2);
  const parts = {
    momentum: 40 * (pace + 2) / 4,
    trend: 15 * (price > s50) + 15 * (s20 > s50),
    strength: 20 * clamp((price / high - 0.8) / 0.2, 0, 1),
    liquidity: 10 * clamp(Math.log10(Math.max(dollars, 1) / 1e5) / 3, 0, 1),
  };
  out.parts = parts;
  out.score = Math.round(clamp(parts.momentum + parts.trend + parts.strength + parts.liquidity - 6 * Math.max(0, stretch - 3), 0, 100));

  const say = (code, why) => { out.code = code; out.why = why; };
  if (pegged(bars)) say('peg', 'Tracks a currency, so there is no trend to follow');
  else if (dollars < rules.minDailyDollars) say('thin', 'Too thinly traded to get out safely');
  else if (price <= s50) say('trend', 'Below its 50-day average, so no uptrend');
  else if (month <= 0) say('month', 'Down over the last month');
  else if (price < high * rules.nearHigh) say('high', `${((1 - price / high) * 100).toFixed(0)}% under its recent high; waiting for strength`);
  else if (rules.maxRoom && price < highestClose(bars, rules.roomDays) * (1 - rules.maxRoom)) say('high', `${((1 - price / highestClose(bars, rules.roomDays)) * 100).toFixed(0)}% under its ${rules.roomDays}-day high; still climbing out of a fall`);
  else if (stretch > rules.maxStretch) say('stretch', 'Rising too fast to buy without chasing');
  else { out.ok = true; say('pass', 'Rising steadily and near its high'); }
  return out;
}

export function rank(hist, categoryOf, rules = RULES) {
  const list = Object.entries(hist).filter(([, b]) => b.length)
    .map(([sym, bars]) => evaluate(sym, categoryOf(sym), bars, rules));
  for (const r of [...list].sort((a, b) => (b.dollars ?? 0) - (a.dollars ?? 0)).slice(0, rules.large)) if (r.cat === 'other' && r.dollars) r.cat = 'major';
  return list
    .sort((a, b) => b.ok - a.ok || b.score - a.score || (a.sym < b.sym ? -1 : 1));
}

/** The coins that traded the most dollars over the last 30 days. Bitcoin always counts, because it sets the mood. */
export function busiest(hist, count = 30) {
  const rows = Object.entries(hist).filter(([, b]) => b.length >= 30).map(([sym, b]) => [sym, median(b.slice(-30).map(x => x.c * x.v))]);
  return [...new Set(['BTC', ...rows.sort((a, b) => b[1] - a[1]).slice(0, count).map(r => r[0])])];
}
