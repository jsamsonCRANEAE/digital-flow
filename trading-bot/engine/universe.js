// What the bot may look at. The live scanner adds any other liquid coin it finds as "other".
export const CATEGORIES = {
  bitcoin: { label: 'Bitcoin', maxEach: 0.40, maxGroup: 0.40, slip: 0.0005 },
  major:   { label: 'Large coin', maxEach: 0.25, maxGroup: 0.60, slip: 0.0010 },
  ai:      { label: 'AI coin', maxEach: 0.15, maxGroup: 0.30, slip: 0.0020 },
  meme:    { label: 'Meme coin', maxEach: 0.08, maxGroup: 0.16, slip: 0.0040 },
  other:   { label: 'Smaller coin', maxEach: 0.12, maxGroup: 0.36, slip: 0.0030 },
};

const groups = {
  bitcoin: 'BTC',
  major: 'ETH SOL XRP BNB ADA AVAX LINK LTC DOT TRX BCH ETC XLM UNI ATOM SUI TON HBAR',
  ai: 'FET RENDER RNDR TAO NEAR AGIX OCEAN GRT WLD ARKM VIRTUAL AIXBT KAITO IO AKT',
  meme: 'DOGE SHIB PEPE WIF BONK FLOKI TRUMP PENGU FARTCOIN POPCAT MOG BRETT TURBO NEIRO MEME BOME PNUT MOODENG',
};
const CATEGORY = new Map(Object.entries(groups).flatMap(([c, l]) => l.split(' ').map(s => [s, c])));

export const categoryOf = sym => CATEGORY.get(sym) ?? 'other';

/** The hand-picked watchlist, always researched. */
export const WATCHLIST = 'BTC ETH SOL XRP ADA AVAX LINK FET RENDER TAO NEAR GRT DOGE SHIB PEPE WIF BONK FLOKI'.split(' ');

/** Never candidates: they track a currency, a metal or another coin, so there is no trend to follow. */
export const NOT_CANDIDATES = new Set(('USDT USDC DAI TUSD BUSD FDUSD USDP PYUSD USDG USDS USDE USD1 RLUSD USDD USDQ USDR GUSD LUSD FRAX UST USTC EURT EURC EURQ EURR EURI AEUR ' +
  'PAX SUSD USDSB USAT SOFID FIDD USDSUI AUSD USDGO USDPT USDSM USTABLES OUSD APXUSD FRNT EURCV EUROP AUDX TGBP ' +
  'EUR GBP AUD CAD CHF JPY USD TRY BRL UAH RUB NGN BIDR IDRT ZAR PLN RON ARS MXN COP CZK PAXG XAUT WBTC CBBTC TBTC LBTC WBETH STETH WSTETH CBETH LSETH MSOL JITOSOL BNSOL').split(' '));
