# Findings and recommendations

Written by Claude for Anton Mies, 30 December 2026. The full argument is in [Final Thesis 2.0](../Final%20Thesis%202.0.pdf). This is the short, direct version.

## In brief

1. The 0.85 in version 1.0 is reproducible but is not a forecasting result. It came from GDP growth, not from the yield curve.
2. Your question was good, and the curve did forecast recessions well until about 1999. Since then it mostly has not.
3. Your closing prediction, that the signal would return once rates were free of ECB intervention, failed for the euro area in 2023–25. For Germany the verdict is open (see below).
4. The SVM was never the issue. With one input it cannot beat a probit, and it does not.
5. The most valuable next step is to adjust the slope for the term premium, not to try more algorithms.

## What I found in version 1.0

Ordered by how much each one matters.

| # | Finding | Effect | In 2.0 |
|---|---|---|---|
| 1 | All six models include same-month GDP growth, although the text says "only" the term spread | GDP alone scores 0.91, spread alone 0.71 | Spread only |
| 2 | Inputs and outcome are from the same month | It classifies the present, it does not forecast | 12 months ahead, all horizons shown |
| 3 | Quarterly GDP was interpolated to months | Each month contains part of the next quarter | Quarterly, with release delay |
| 4 | Eight yield series start from a hand-entered January 1970 value, joined by a straight line of up to 21 years | 12% of all yields are not data | Removed |
| 5 | C = 9 is not what the grid search selected (0.3), and the printed gamma of 0.01 was really 0.5 | The printed settings give 0.71, not 0.85 | Settings chosen on training data only |
| 6 | F1 is averaged over both classes | For recessions alone it is 0.72 | AUC, plus F1 for recessions |
| 7 | The OECD label marks slowdowns, 40% of months | Not recessions in the usual sense, and later revised: 1985–87 no longer exists | CEPR dates, OECD as a check |
| 8 | The "Eurozone" aggregate includes the UK | 19% average weight | Excluded |
| 9 | One test window with two recessions | Too little to separate skill from luck | 1990–2026, four recessions, intervals that allow for this |

Smaller points, such as two quotations and several misspelt names, are in Appendix A of the thesis.

**What you got right:** choosing Germany over the aggregate, reporting the false alarms openly, naming the ECB as a cause and concluding that practical use was limited.

## What the new data show

| Test | Result |
|---|---|
| Ranking accuracy 12 months ahead, 1970–1998 | 0.91 (95% interval 0.85–0.97) |
| The same, 1999–2026 | 0.61 (0.34–0.89), not distinguishable from chance |
| Highest recession probability in 36 years of simulated forecasts | 56%, for December 2024. No recession |
| Warnings since 1999 | 45 months, 11 correct, all in 2008–09 |
| Model frozen in January 2018 | 25 warnings, none in a euro-area recession, pandemic missed |
| When following the curve pays, since 1999 | Only if a missed recession month costs roughly five times a false alarm, and then barely |

**How sure am I?** The decline appears in all ten variants I tried. The interval excludes zero in only one of them, because there are three recessions on each side. I would say "consistent indication" in public, not "proven". *Why* it declined is not tested here.

## Was the false alarm really false?

You objected that official recession dates can be wrong, and that a warning is no complete miss if two or three signals say otherwise. You were right that my first draft was too strict. I fixed a rule and committed it before computing its result, then applied it to every month since 1971.

| Question | Answer |
|---|---|
| Euro area, 2023–25 | False alarm stands. Neither the committee nor the data show a downturn |
| Germany, official council | Recession from October 2022. It recognised this only in November 2025, after a data revision |
| How many of the 26 disputed warnings fall inside it? | 0, 2, 8 or 14, depending on the end date. The council has not set one, and the 2026 revision weakened the case |
| Germany, my rule (two of three signals) | Supports 5 of 26. Industry was weak throughout, but output stagnated and unemployment rose slowly |
| Was the warning early? | No. It first came in November 2022, two months after the peak. That was still three years before the council's call |
| Does the same standard hurt the curve anywhere? | Yes. It adds the German recession of 2001–03, which the curve missed |

**The more important result:** German and euro-area recessions overlapped by 73% before 1999 and by 16% since. Version 1.0, and my first draft, judged a German curve by the euro area's recessions. Judged by Germany's own, the accuracy since 1999 is between 0.61 and 0.69.

**What I would say in public:** "The warning was wrong for the euro area. For Germany it was late, and it is disputed." I would not say that the model was right.

## What research since 2018 adds

I have now read the ECB box and the relevant passages of the German Council's reports in the original. The other summaries rest on abstracts and search excerpts, so read those papers before citing them.

| Source | Finding | Meaning for this thesis |
|---|---|---|
| [Sabes & Sahuc (2023)](https://www.sciencedirect.com/science/article/abs/pii/S1544612322005931) | Inversions predict euro-area recessions in 1970–2022. Credit risk blurs the periphery | Agrees with my pooled result (0.80). They stop before the inversion failed |
| [ECB Economic Bulletin 7/2023](https://www.ecb.europa.eu/press/economic-bulletin/focus/2023/html/ecb.ebbox202307_02~78906aa989.en.html) | About 50% recession probability, 35% after adjusting for asset purchases | The adjustment pointed in the right direction |
| [Banque de France (2024)](https://www.banque-france.fr/en/publications-and-statistics/publications/what-does-inversion-yield-curve-tell-us) | The inverted slope overstates recession risk | Borne out so far |
| [Vaccaro-Grange (2025)](https://link.springer.com/article/10.1007/s00181-025-02816-y) | ECB purchases worked mainly through the term premium | Supports your ECB explanation, in a sharper form |
| [Engstrom & Sharpe (2019)](https://www.federalreserve.gov/econres/feds/the-near-term-forward-yield-spread-as-a-leading-indicator-a-less-distorted-mirror.htm) | A near-term forward spread beats the long slope in the US | Best candidate for a better predictor |
| [Puglia & Tucker (2020)](https://ideas.repec.org/p/fip/fedgfe/2020-38.html) | Machine learning's edge disappears when validation respects time | Same result here for the euro area |
| German Council of Economic Experts, [2025/26](https://www.sachverstaendigenrat-wirtschaft.de/fileadmin/dateiablage/gutachten/jg202526/JG202526_Chapter_1.pdf) and [2026/27](https://www.sachverstaendigenrat-wirtschaft.de/fileadmin/dateiablage/gutachten/jg202627/JG202627_Chapter_1.pdf) | Dates a peak in September 2022. Later calls the recession "less pronounced" | The warning was not baseless for Germany |
| [CEPR–EABCN, September 2026](https://cepr.org/about/news/latest-findings-cepr-eabcn-euro-area-business-cycle-dating-committee-eabcdc-september-0) | Steady growth, no new recession dated | Confirms the false alarm for the euro area |

## What I suggest you do

**Before you share 2.0**
1. Read it critically. It carries your name, and I drafted it.
2. Decide how to describe my role. You asked for co-authorship and I have stated it openly. Most journals and universities do not accept AI authors, so for formal use move me to the acknowledgements or a methods note.
3. Check two things only you can know: where the January 1970 values came from, and how C = 9 was chosen. If there is a source, I will correct the text.
4. Open the papers in the table above and confirm my summaries.
5. Watch for the German Council's end date of the 2022 recession. It will settle how many warnings were right.

**To make it a real contribution**
1. **Adjust the slope for the term premium.** This directly tests whether your ECB explanation holds.
2. **Try the near-term forward spread** for the euro area.
3. **Add sovereign and bank credit spreads.** The German curve could not see 2011. Italian spreads might have.
4. **Use one model per country with shared information.** More recessions, though correlated ones.
5. **Use data as they were published at the time**, to remove the last piece of hindsight.

## What I would add with my abilities

- **A forecast record.** The first entry is in [`results/live.json`](results/live.json): a 12% probability that November 2027 is a recession month, with no warning. I can update this monthly on a schedule, so that version 3.0 has an honest track record.
- **A literature check.** Give me access to the papers and I will compare every claim in the text with its source.
- **A model comparison done once and fairly.** Fix the candidate list and the scoring in writing first, then run it.
- **A 10-slide deck or a journal-length article**, if you want to present or submit this.

The first and the term-premium work are the two I would do. More algorithms on the same single spread would not be worth your time.
