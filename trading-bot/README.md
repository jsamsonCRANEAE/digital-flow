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

Three bots run side by side, each with its own $1,000 of practice money, its own goal and its own questions:

| Bot | Risk on one trade | Stops and asks after losing | Takes a break after | Meme coins |
|---|---|---|---|---|
| Careful | 0.75% | 8% | 2 losses or a 4% day, for 10 days | None |
| Balanced | 1.5% | 12% | 3 losses or a 4% day, for 5 days | Up to 16% |
| Bold | 2.5% | 20% | 4 losses or a 7% day, for 5 days | Up to 16% |

All three are measured against a plain mix: 25% bitcoin and 75% cash, evened out monthly, paying the same fee. The styles were fixed before they were scored. Over long unbroken runs (`node server/lab.js --fleet`):

| | 2018 to 2023, a year | Deepest dip | Since 2024, a year | Deepest dip |
|---|---|---|---|---|
| Careful | 8.7% | 9.1% | -0.8% | 20.0% |
| Balanced | 20.9% | 17.5% | 2.6% | 20.6% |
| Bold | 30.4% | 29.7% | 2.0% | 31.3% |
| 25% bitcoin, 75% cash | 9.9% | 29.5% | 3.5% | 20.6% |
| All bitcoin | 20.6% | 81.2% | 5.1% | 65.4% |

Since 2024 none of the three beat the plain mix. Risk rules change how bumpy the ride is; they do not create an edge. After 90 days one bot will be ahead, and that will mostly be luck and bet size, not skill.

**The scout** (`engine/scout.js`) searches for new coins once a day. It checks every dollar coin on Kraken, then studies about 25 beyond the busiest: new listings first, then sudden surges, then whichever was studied longest ago, so every coin with some trading gets a turn within about a week. A coin joins the list by one rule, the same as in the tests: being among the 30 that traded the most dollars over the last month. How many coins to allow was checked, not guessed:

| Coins on the list | 2018 to 2023, a year | Since 2024, a year |
|---|---|---|
| 20 | 17.1% | 2.5% |
| **30** | **20.9%** | **2.6%** |
| 45 | 23.7% | 2.1% |
| 60 | 22.3% | -6.3% |
| 100 | 19.5% | -3.8% |

You can veto a coin with `block SOL` and lift it with `unblock SOL`. `profile SOL "..."` stores what it is and any red flags; a profile informs you and never steers the bots.

**Stocks are not included.** Kraken's tokenized stocks were checked as a price source and turned down: at most 500 days of history, many days with fewer than five trades, and false dips that would trip the stops.

It learns in three ways, and none of them can change a rule alone:

1. **A challenger.** One other version, the review team's upgrade, trades its own practice money beside the Balanced bot.
2. **Graded verdicts.** Every "buy" or "rejected" is written down and graded 14 days later against bitcoin.
3. **Trade reviews.** Every finished trade gets a note: winner, false start, or gave it back.

The challenger is judged once, after a full year. It must be 5 points ahead, ahead in both halves, with 15 trades and no deeper dips. Then the bot waits for a yes: `node server/practice.js adopt team`. Other commands: `answer approve 100 bold`, `answer continue bold`, `answer research bold`, `goal 25 bold`, `halt bold`, `resume bold`, `note "Title" "Text"`. Without a name, `halt` and `resume` cover all three. Each one first catches up to the current minute.

Ninety days cannot show which rule is better: an audit put that at 3 to 17 years for a 10-point edge. They can show whether live trades match the tests.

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
| 2018 | 6 | 6 | 0 | 21.5% | 19.7% |
| 2019 | 11 | 1 | 0 | 27.1% | 52.1% |
| 2020 | 12 | 0 | 0 | 26.1% | 302.8% |
| 2021 | 6 | 6 | 0 | 14.0% | -38.9% |
| 2022 | 0 | 12 | 0 | -4.1% | 5.5% |
| 2023 | 10 | 1 | 1 | 25.6% | 135.6% |
| 2024 | 2 | 5 | 5 | -5.4% | 63.3% |
| 2025 | 0 | 12 | 0 | 0.3% | -27.0% |

- **The edge has faded.** Only 2 of the last 24 starting months reached the goal. One account run straight through from 2024 grew 2.6% a year, with a deepest dip of 20.6%.
- **Bitcoin alone touched +25% more often**, in 71 of 96. What Coolhead does better is lose less: its worst year was -12.6%, against -73.0% for bitcoin.
- **It is sensitive to costs and to stop fills.** If stops fill a quarter of the way to the day's low, the result since 2024 is a small loss.
- **It is right on about 3 to 4 trades in 10.** A few big winners pay for many small losses.
- The runs overlap, so they are far fewer than 96 independent tests.

The buying and selling rules were committed before any real price was downloaded and have not been changed since.

## The expert review, December 2026

Four reviewers worked separately: a strategist, a risk manager, an engineer and an auditor.

- **Repaired:** 14 bugs, a coin-size list that used hindsight, dollar coins in the test data, and a live coin list that differed from the tested one.
- **Tried:** about 380 rule changes on 2018 to 2023. The best three became one candidate, 6 points a year ahead.
- **Exam:** on 2024 to 2026 the candidate finished 2.3 points a year *behind*. It was not installed. The terms, fixed in advance, are in [EXAM.md](EXAM.md).
- **Fair to say:** no peeking at the future was found, dips were far shallower than bitcoin's, and in 2018 to 2023 it beat random coin picks.
- **Not fair to say:** that it is accurate, that it beats bitcoin, that its 0 to 100 score finds the best coins, or that it gets smarter in 90 days.

## Why these rules

- Trend following, because time-series momentum is one of the few effects documented in crypto returns: Liu and Tsyvinski, [Risks and Returns of Cryptocurrency](https://www.nber.org/papers/w24877), Review of Financial Studies, 2021.
- Few trades and small bets, because most people who trade a lot lose: of those who day-traded Brazilian futures for 300 days or more, 97% lost money. Chague, De-Losso and Giovannetti, [Day Trading for a Living?](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3423101)
- A 0.8% fee per order, which is Kraken Pro's [entry-level taker rate](https://blog.kraken.com/product/pro/new-kraken-pro-fee-tiers) since July 2026.

## Before using real money

Not built, on purpose. Reasonable conditions first: three months or more of live practice, results close to the backtest, an exchange key that can trade but **not withdraw**, and only money you can afford to lose. Every sale is also a taxable event in many countries.

## Where things are

- `engine/` the brain: no network, no clock, no randomness. The live bot, the backtest and the web page all run these same files.
- `server/` live prices, the local web server, history download and backtest.
- `web/` the console. `machine.js` draws the bot as a pixel-art machine; it only acts out real journal lines and real research, and its tubes are tested to match the account.
- `data/` `candles.csv` (watchlist prices from Binance's public archive) and `results.json` (the backtest).

This is an experiment, not financial advice.
