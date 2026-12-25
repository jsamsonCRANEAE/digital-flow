// Fine instruments and tea bowls in Japan are often given a name of their own, a mei. Two for each month, and some about sound for any time of year.
export const NAMES = [
  ['初空', 'Hatsuzora', 'the first sky of the year', 1], ['若水', 'Wakamizu', 'the first water drawn in the new year', 1], ['薄氷', 'Usurai', 'thin ice', 2], ['梅が香', 'Umegaka', 'the scent of plum blossom', 2],
  ['春雷', 'Shunrai', 'spring thunder', 3], ['朧月', 'Oborozuki', 'a hazy spring moon', 3], ['花筏', 'Hanaikada', 'petals drifting like a raft', 4], ['若草', 'Wakakusa', 'young grass', 4],
  ['青嵐', 'Aoarashi', 'wind through green leaves', 5], ['薫風', 'Kunpū', 'the fragrant breeze of early summer', 5], ['五月雨', 'Samidare', 'early summer rain', 6], ['蛍火', 'Hotarubi', 'the glow of a firefly', 6],
  ['夕立', 'Yūdachi', 'an evening shower', 7], ['風鈴', 'Fūrin', 'a wind chime', 7], ['蝉時雨', 'Semishigure', 'cicadas loud as rain', 8], ['夕凪', 'Yūnagi', 'the calm of evening on the sea', 8],
  ['虫の音', 'Mushinone', 'insects singing in the grass', 9], ['名月', 'Meigetsu', 'the harvest moon', 9], ['雁が音', 'Karigane', 'the call of wild geese', 10], ['秋風', 'Akikaze', 'autumn wind', 10],
  ['木枯', 'Kogarashi', 'the wind that strips the trees', 11], ['時雨', 'Shigure', 'passing rain in early winter', 11], ['初雪', 'Hatsuyuki', 'the first snow', 12], ['冬木立', 'Fuyukodachi', 'a stand of bare winter trees', 12],
  ['松風', 'Matsukaze', 'wind in the pines', 0], ['遠音', 'Tōne', 'a sound from far away', 0], ['残響', 'Zankyō', 'the ringing that stays', 0], ['木霊', 'Kodama', 'an echo, the spirit of the trees', 0], ['山彦', 'Yamabiko', 'a mountain echo', 0]];
export const plain = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
// A new guitar takes a name from its season that no other guitar on the shelf has
export function nameFor(taken, month = new Date().getMonth() + 1, after) { const free = NAMES.filter(n => !taken.some(t => t.startsWith(plain(n[1])))), pool = free.length ? free : NAMES; if (after) { const i = NAMES.findIndex(n => n[1] === after); for (let k = 1; k <= NAMES.length; k++) { const n = NAMES[(i + k) % NAMES.length]; if (pool.includes(n)) return n; } } return pool.find(n => n[3] === month) || pool.find(n => !n[3]) || pool[0]; }
