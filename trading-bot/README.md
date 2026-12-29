# Coolhead

A crypto trading bot that keeps its cool. It researches bitcoin, large coins, AI coins and meme coins, trades **practice money at real prices**, and stops to ask before it uses more cash.

It cannot place a real order. There is no exchange login anywhere in this code.

## Run it

Needs Node 20 or newer. Nothing to install.

```
cd trading-bot
npm start          # live Kraken prices, practice money: http://localhost:8787
npm run demo       # replay real past prices
npm test           # engine, live feed, server and backtest checks
npm run backtest   # download history and rebuild the evidence
npm run practice   # wake the three-month practice account and catch it up to this minute
```

The bot runs only while `npm start` is running. If it was off for a few days, it catches up on stops it would have hit, but never pretends to have bought anything while it was off. Your practice account is saved in `data/state.json`.

Behind a company proxy, start it with `NODE_USE_ENV_PROXY=1` (Node 22.21 or newer).

## The three-month practice account

`npm run practice` wakes a separate account that also learns. It reads every five-minute price Kraken recorded since it last looked and lives through them in order, so waking it once a day gives exactly the account you would get by watching all day (a test proves this). Everything is saved in `data/live/`: `account.json`, `live.json` for the web page, and `NOTEBOOK.md` for people.

It learns in three ways, and none of them can change a rule alone:

1. **Students.** Seven versions, six of them one rule apart from the current rules, trade their own practice money on the same prices.
2. **Graded verdicts.** Every "buy" or "rejected" is written down and graded 14 days later against bitcoin.
3. **Trade reviews.** Every finished trade gets a note: winner, false start, or gave it back.

A rule is proposed only after 60 days and 15 trades, if it is 3 points ahead, ahead in both halves, no riskier, and no worse from 2018 to 2025. Then it waits for a yes: `node server/practice.js adopt patient`. Other commands: `answer approve 100`, `answer continue`, `answer research`, `goal 25`, `halt`, `resume`, `note "Title" "Text"`.

Three months may bring too few trades to prove anything. Then the right lesson is "not yet", and the hurdles should not be lowered.

## What it does

| Situation | What it does |
|---|---|
| Bitcoin under its 100-day average | Buys nothing, tightens its stops, keeps researching |
| A coin is above its 50-day average, up over the month and near its 20-day high | Buys a small amount, sized so a bad trade costs about 1.5% of the account |
| The price falls three normal days' movement from its high, or the uptrend ends | Sells |
| Three losses in a row, or down 4% in a day | Stops buying for five days |
| Down 6% from its high | Halves its bets |
| Down 12% from what it was given | Sells everything and **asks you**: add cash, carry on with what is left, or only research |
| You said no | Researches, and asks again after two weeks at the earliest, only if the market is friendly and two coins pass |
| Up 25% | Sells everything, banks it and waits for a new goal |

It can never add cash by itself or go past the ceiling you set. These numbers are for the Balanced setting; Careful and Bold stop at 8% and 20%.

## Does it make money?

Sometimes, and less lately. Tested from 96 starting months (January 2018 to December 2025), up to a year each, always choosing from the 30 busiest coins at that moment, including coins that later died:

| Started in | Reached +25% | Neither | Hit the loss limit | Typical result | Bitcoin, full year |
|---|---|---|---|---|---|
| 2018 | 6 | 6 | 0 | 20.5% | 19.7% |
| 2019 | 10 | 2 | 0 | 25.4% | 52.1% |
| 2020 | 12 | 0 | 0 | 27.6% | 302.8% |
| 2021 | 6 | 6 | 0 | 14.0% | -38.9% |
| 2022 | 1 | 11 | 0 | -3.3% | 5.5% |
| 2023 | 10 | 1 | 1 | 26.1% | 135.6% |
| 2024 | 4 | 4 | 4 | -3.2% | 63.3% |
| 2025 | 0 | 12 | 0 | -0.2% | -27.0% |

- **The edge has faded.** Only 4 of the last 24 starting months reached the goal.
- **Bitcoin alone touched +25% more often**, in 71 of 96. What Coolhead does better is lose less: its worst year was -13%, against -73% for bitcoin.
- **It is sensitive to costs.** If fees and slippage doubled, the typical result falls from +24% to +1%.
- The runs overlap, so they are far fewer than 96 independent tests.

The rules were committed before any real price was downloaded and have not been adjusted since. Please keep it that way: tuning rules until the past looks good is the usual way a trading bot fools its owner.

## Why these rules

- Trend following, because time-series momentum is one of the few effects documented in crypto returns: Liu and Tsyvinski, [Risks and Returns of Cryptocurrency](https://www.nber.org/papers/w24877), Review of Financial Studies, 2021.
- Few trades and small bets, because most people who trade a lot lose: of those who day-traded Brazilian futures for 300 days or more, 97% lost money. Chague, De-Losso and Giovannetti, [Day Trading for a Living?](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101)
- A 0.8% fee per order, which is Kraken Pro's [entry-level taker rate](https://blog.kraken.com/product/pro/new-kraken-pro-fee-tiers) since July 2026.

## Before using real money

Not built, on purpose. Reasonable conditions first: three months or more of live practice, results close to the backtest, an exchange key that can trade but **not withdraw**, and only money you can afford to lose. Every sale is also a taxable event in many countries.

## Where things are

- `engine/` the brain: no network, no clock, no randomness. The live bot, the backtest and the web page all run these same files.
- `server/` live prices, the local web server, history download and backtest.
- `web/` the console.
- `data/` `candles.csv` (watchlist prices from Binance's public archive) and `results.json` (the backtest).

This is an experiment, not financial advice.
