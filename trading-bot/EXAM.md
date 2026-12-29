# The exam: 2024-01-01 to 2026-12-28

Written and committed before any upgrade was scored on these years. The pass mark was set by the reviewer who audits backtests, not by the one who proposed the upgrades.

- **Starting point:** the current rules, with the defects found in review repaired.
- **One candidate, one sitting.** No retuning and no second try.
- **Score:** the candidate's daily log return, scaled to the starting point's 2018-2023 volatility, minus the starting point's own, in 36 blocks of 30 days.
- **Pass, all of these:**
  1. at least 5 points a year ahead, with a block t of at least 1.69;
  2. deepest dip no more than 2 points deeper;
  3. still ahead when every order is a day late;
  4. still ahead when costs are 1.5 times higher.
- **A worthless idea passes the first condition about 6% of the time.** A really good one (+10 points a year) passes about 61% of the time.
- **Fail:** the current rules stay. The next test needs at least 12 months of new prices.
- **Known weakness:** yearly results of the current rules for 2024 and 2025 were already public in the README, so this exam is second-hand. A pass earns a practice trial, not real money.

## The candidate, fixed before the exam

All three recommendations of the strategy and risk reviewers, together: `{ maxRoom: 0.08, confirmDays: 50, maxPositions: 10, riskSlots: 5 }`.

- On 2018-2023 it leads by 6.0 points a year at equal risk (block t 1.27), by 5.6 a day late and by 5.6 at 1.5 times the costs.
- **It misses the auditor's entry bar.** The two reviewers tried about 380 settings, and luck alone would give the best of 50 worthless ones a lead of about 7.5 points. It sits the exam all the same, because the pass mark above holds however the candidate was found. This was written down before the exam was opened.

## The result, 2026-12-29: failed

| | Pass mark | Result |
|---|---|---|
| Lead at equal risk | +5 points a year | -2.3 |
| Block t | 1.69 | -0.97 |
| Deepest dip | 20.6% + 2 | 22.1% |
| Lead, a day late | above 0 | -0.6 |
| Lead, costs x1.5 | above 0 | +2.5 |

The current rules stay. The candidate now trades beside them as the challenger, on prices nobody has seen.
