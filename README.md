# On the Trails of Dragon Kings

**Can the yield curve predict euro-area recessions?** A bachelor thesis from 2018, audited, rebuilt and tested on the nine years that followed.

| | |
|---|---|
| 📄 **[Final Thesis 2.0.pdf](Final%20Thesis%202.0.pdf)** | The revised thesis (30 December 2026) |
| 🔎 **[Findings and recommendations](v2/FINDINGS.md)** | What was wrong, what is new, what to do next |
| 🎛️ **[Interactive explorer](v2/interactive/index.html)** | Set your own warning level and costs, and choose whose recession dates to trust. Download the file and open it in a browser |
| 📜 **[Final Thesis 1.0.pdf](Final%20Thesis%201.0.pdf)** | The original of January 2018, unchanged |

![German term spread since 1970 with euro-area recessions](v2/figures/fig1_spread_timeline.png)

## Main results

- **It used to work.** Before 1999 the German spread ranked recession risk twelve months ahead with an AUC of 0.91, where 0.50 is a coin flip.
- **It mostly stopped.** Since 1999 the AUC is 0.61, which cannot be told apart from chance. With three recessions in each period this is a consistent indication, not proof.
- **The big test: wrong for the euro area, disputed for Germany.** The curve was inverted for 26 months from January 2023. No euro-area recession has been dated. The German Council of Economic Experts does date a German recession from autumn 2022. Between 0 and 14 of the 26 warning months fall inside it, depending on an end date that is still open.
- **A German curve now says little about the euro area.** Before 1999, 73% of the months that were a recession in either were a recession in both. Since then it is 16%.
- **Machine learning added nothing.** The support vector machine and a standard probit issue identical warnings.
- **The 0.85 of version 1.0 was not a forecast score.** Its models also received GDP growth from the month they were classifying. GDP alone scores 0.91, the yield curve alone 0.71.

## Repository

| Folder | Contents |
|---|---|
| `v2/yieldcurve` | Code for version 2.0: data, models, replication of 1.0, figures |
| `v2/data`, `v2/results`, `v2/figures` | Downloaded series, dataset, every result as CSV, figures as PNG and SVG |
| `v2/thesis`, `v2/interactive` | Sources of the PDF and of the explorer |
| `Extraction`, `Develop`, `Deliver`, `Graphs` | Version 1.0, as submitted ([original README](README%201.0.md)) |

```
cd v2
pip install -r requirements.txt
python -m yieldcurve.run        # main results, about one minute
python -m yieldcurve.signals    # second opinion on the recession dates
python -m yieldcurve.figures
python -m yieldcurve.build      # PDF and explorer
python -m pytest
```

## Authors and status

Version 1.0: Anton Mies, B.Sc. International Business (Finance), Maastricht University, 2018.
Version 2.0: Anton Mies and Claude (Anthropic), AI co-author. Claude did the audit, code, analysis and draft. Version 2.0 is not an examined thesis, and neither the university nor the original supervisor has reviewed it.

Data: OECD, partly via [FRED](https://fred.stlouisfed.org), and ECB. Recession dates: [CEPR–EABCN](https://eabcn.org/dbc/peaksandtroughs/chronology-euro-area-business-cycles) for the euro area, [German Council of Economic Experts](https://www.sachverstaendigenrat-wirtschaft.de/en/topics/business-cycles-and-growth/konjunkturzyklus-datierung.html) for Germany.
