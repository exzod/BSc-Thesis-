#set document(title: "On the Trails of Dragon Kings, version 2.0", author: ("Anton Mies", "Claude (Anthropic)"), date: datetime(year: 2026, month: 12, day: 30))
#set text(font: "Libertinus Serif", size: 10.8pt, lang: "en", region: "GB")
#set par(justify: true, leading: 0.72em, spacing: 1.1em)
#set heading(numbering: "1.1")
#show heading.where(level: 1): it => block(above: 2em, below: 1em, text(size: 16pt, weight: "semibold", it))
#show heading.where(level: 2): it => block(above: 1.5em, below: .8em, text(size: 12pt, weight: "semibold", it))
#show figure.caption: it => block(width: 100%, align(left, text(size: 9.3pt)[*#it.supplement #context it.counter.display(it.numbering).* #it.body]))
#show figure.where(kind: table): set figure.caption(position: top)
#show figure.where(kind: table): set block(breakable: false)
#show table: set text(size: 9pt)
#show table: set par(justify: false)
#set table(stroke: none, inset: (x: 5pt, y: 4pt))
#show link: set text(fill: rgb("#1a5fb4"))
#set math.equation(numbering: "(1)")

#let f2(x) = { let v = calc.round(float(x), digits: 2); let s = str(calc.abs(v)); if not s.contains(".") { s += "." }; while s.split(".").at(1).len() < 2 { s += "0" }; if v < 0 { "−" + s } else { s } }
#let rows(name) = csv("../results/" + name + ".csv", row-type: dictionary)
#let tab(cols, head, body, al: auto) = table(
  columns: cols, align: if al == auto { (x, _) => if x == 0 { left } else { right } } else { al },
  table.hline(stroke: .8pt), table.header(..head.map(h => text(weight: "semibold", h))), table.hline(stroke: .4pt),
  ..body.flatten(), table.hline(stroke: .8pt))
#let fig(name, cap, w: 100%) = figure(image("../figures/" + name + ".svg", width: w), caption: cap, placement: auto)
#let ref-item(body) = block(above: .75em, par(hanging-indent: 1.6em, justify: false, text(size: 9.6pt, body)))

// ---------- title page
#set page(paper: "a4", margin: (x: 27mm, y: 27mm))
#v(3.2cm)
#text(size: 27pt, weight: "semibold")[On the Trails of Dragon Kings]
#v(-.3cm)
#text(size: 17pt)[Predicting the Highly Improbable]
#v(.5cm)
#text(size: 12.5pt, style: "italic")[The Yield Curve as Recession Indicator in the Framework of Machine Learning]
#v(1.6cm)
#text(size: 12pt)[*Version 2.0* · revised and extended edition \ 30 December 2026]
#v(1cm)
#text(size: 12pt)[*Anton Mies* \ *Claude* (Anthropic), AI co-author]
#v(1fr)
#block(width: 100%, stroke: (top: .5pt), inset: (top: 10pt))[
  #set text(size: 9.5pt)
  Version 1.0 was submitted by Anton Mies on 25 January 2018 as a bachelor thesis in International Business (Finance) at Maastricht University. It remains unchanged in the repository. Version 2.0 is an independent revision made after the degree. It was not submitted to, examined by or endorsed by the university or the original supervisor.

  Code, data and interactive explorer: #link("https://github.com/exzod/BSc-Thesis-")[github.com/exzod/BSc-Thesis-], branch `BSc-Thesis-2.0`
]
#pagebreak()

#set page(numbering: "1", header: context { if counter(page).get().first() > 2 [#set text(size: 9pt, fill: luma(100)); On the Trails of Dragon Kings #h(1fr) Version 2.0] })
#heading(numbering: none, outlined: false)[Abstract]
Version 1.0 of this thesis reported that a support vector machine (SVM) fed with the German term spread identified euro-area recessions with an F1-score of 0.85. This edition reruns that model, repairs it and tests it on the nine years that followed.

The 0.85 reproduces, but it does not measure forecasting. The model also received GDP growth from the same month it was classifying. GDP growth on its own scores 0.91; the yield curve on its own scores 0.71, against 0.61 for never predicting a recession.

Rebuilt as a genuine forecast, the German spread did rank recession risk well twelve months ahead before 1999 (AUC 0.91). Since 1999 the figure is 0.61, which cannot be told apart from chance. The SVM gives no improvement over a standard probit: the two issue identical warnings. A model frozen in January 2018 would have issued 25 monthly warnings up to June 2026. None fell in a euro-area recession, and it missed the pandemic.

The clearest single test came after version 1.0. The German curve stayed inverted for 26 months from January 2023, and no euro-area recession has been dated. Yet the warning was not baseless. The German Council of Economic Experts now dates a German recession from the autumn of 2022. Between none and 14 of the 26 disputed warning months fall inside it, depending on an end date that has not been set and that data revisions have already moved. For the euro area the false alarm stands; for Germany the warning was late and is disputed.

The recession dates are therefore part of the finding. German and euro-area recessions largely coincided before 1999 and rarely have since, so a German curve is now a doubtful guide to the whole area. With only three euro-area recessions since 1999, the evidence that the signal has weakened is consistent but not conclusive.

#v(.4cm)
#heading(numbering: none, outlined: false)[Who did what]
Anton Mies conceived the study, wrote version 1.0, assembled the original dataset and commissioned this revision. He also raised the objection that led to @second: official recession dates can be wrong. Claude, an AI system made by Anthropic, audited version 1.0, wrote the version 2.0 code, ran the analysis and drafted this text. Claude cannot take legal or academic responsibility for a publication, and most journals do not accept AI systems as authors. Anyone building on this work should treat it as an AI-drafted manuscript that needs human review. References marked † were consulted through abstracts, publisher pages or search excerpts, or cited from background knowledge, not read in full.

#pagebreak()
#outline(title: "Contents", depth: 2, indent: 1.2em)
#pagebreak()

= Introduction
In December 2023 an investor in Frankfurt could earn 3.9% by lending for three months and only 2.1% by lending for ten years. Such an inverted yield curve is the best-known recession warning in economics. A model of the kind studied here put the probability of a euro-area recession twelve months later at 56%, its highest reading in 36 years of simulated forecasts. No euro-area recession has been dated since. Germany's own council of experts, however, now says that Germany was in one.

This thesis asks what to make of that warning. Version 1.0, written in January 2018, set out to replicate the SVM study of Gogas et al. (2015) for the euro area. It concluded that the German term spread was the best predictor, that two false alarms after 2013 were caused by artificially low interest rates, and that "once the yield curve is free of large interventions the model can be used in conjunction with other tools as recession indicator". That last sentence is a forecast, and there is now evidence to judge it.

The title borrows from two views of extreme events. Taleb (2010) regards crises as black swans that cannot be predicted. Sornette (2009) argues that many are "dragon kings": outliers produced by a system's own dynamics, which can be diagnosed in advance. If recessions are dragon kings, a market price that aggregates expectations ought to be one of the better places to look for their tracks.

This edition makes five contributions:

+ It audits version 1.0 (Mies, 2018) line by line and shows where its headline number came from (@audit).
+ It rebuilds the data without invented values and extends them from 2017 to 2026 (@data).
+ It evaluates every model only on information available at the time, against a simple rule that needs no model (@results).
+ It questions the recession dates themselves and asks which false alarms were really false (@second).
+ It asks whether acting on the warning would have been worthwhile, which accuracy scores do not answer (@value).

= Why the curve might predict recessions
The yield on a long bond can be split into the average short rate expected over its life and a term premium, the extra return investors demand for locking money away. Combined with the Fisher equation, the spread between an $n$-period and a one-period yield is

$ R(n,t) - R(1,t) = underbrace(E_t [r(n,t) - r(1,t)], "expected real rates") + underbrace(E_t [pi(n,t) - pi(1,t)], "expected inflation") + underbrace(theta(n,t), "term premium") $ <fisher>

where $r$ is the real interest rate and $pi$ inflation (Berk, 2000). Version 1.0 left out the last term, and that omission matters below.

Two mechanisms link @fisher to recessions. The first is monetary policy. When a central bank raises short rates to slow the economy and markets expect it to reverse course later, short yields rise above long ones. The second is consumption smoothing: investors who expect hard times buy long bonds to carry income into them, which lowers long yields (Harvey, 1988).

Both work through expected short rates. The term premium works differently. If a central bank buys bonds on a large scale, $theta$ falls and the curve flattens although nobody expects a recession. A given spread therefore need not mean the same thing in 1980 and in 2023. This is the main reason to doubt that one fixed model fits five decades.

= What the literature says
== Foundations
Estrella and Hardouvelis (1991) showed that the slope of the US curve predicts recessions in a probit model, and Estrella and Mishkin (1998) that it outperforms most other indicators beyond one quarter. Estrella and Mishkin (1997) extended the evidence to France, Germany, Italy and the United Kingdom. Rudebusch and Williams (2009)† found that the simple curve model beat professional forecasters at longer horizons.

For the euro area, Moneta (2005) built aggregate series back to 1970 and found that the ten-year minus three-month spread predicts recessions four quarters ahead. He also found that the German spread alone does well for the whole area. Others were more cautious: Berk (2000) saw limited practical use, and Chinn and Kucko (2015) and Schrimpf and Wang (2010) reported that predictive power had weakened over time. Wheelock and Wohar (2009) survey the field.

== Machine learning
Gogas et al. (2015) replaced the probit with an SVM for the United States and reported 100% accuracy on recessions and 66.7% overall. The study inspired version 1.0. Its "recessions" are periods of output below trend, a point that becomes important in @labels.

Later work puts such gains in doubt. Puglia and Tucker (2020)† compare probit with random forests, boosting, neural networks and SVMs. Under standard $k$-fold cross-validation, which mixes past and future, the machine-learning methods look better. Under a scheme that respects time, the ranking reverses in favour of the probit.

== Since version 1.0
Research since 2018 concentrates on what the slope measures.

- Engstrom and Sharpe (2019)† argue that a near-term forward spread, which captures expected policy over the next six quarters, contains the predictive information, and that the ten-year yield adds noise.
- Sabes and Sahuc (2023)† use monthly data for 1970–2022 and find that inversions generally predict euro-area recessions, but that credit risk blurs the signal in the periphery.
- The ECB (2023) reported in autumn 2023 that slope-based probit models gave a probability of about 50% of a euro-area recession within the next year. Correcting the slope for asset purchases lowered this to about 35%, close to the 36% implied by a flat curve.
- The Banque de France (2024)† concluded that the inverted slope tended to overstate recession risk, partly because the term premium was compressed.
- Vaccaro-Grange (2025)† finds that ECB asset purchases worked mainly through the term premium.

These papers were written during the inversion or just before its outcome was known. This thesis can add the outcome.

= Re-examining version 1.0 <audit>
== The headline number
Version 1.0's best model, "Germany Adj.", was tested on 139 months from January 2006 to July 2017. Its confusion matrix reproduces exactly on current software, with one correction: the kernel width was the software default, equal to 0.5, not the printed 0.01. At the printed value the score drops from 0.85 to 0.71.

#fig("fig2_ladder", [Weighted F1-score of version 1.0's best model and of variants that change one element at a time. Test window 2006–2017, OECD label as used in version 1.0.]) <ladder>

@ladder takes the number apart. Four problems emerge.

*GDP growth was an input.* The thesis describes models that use "only" the term spread. In the code, every model also received GDP growth. Without the yield curve the model scores 0.91, higher than with it. Without GDP growth it scores 0.71. This is not one lucky setting: across all 110 combinations that version 1.0 searched, the median score is 0.88 with GDP growth alone, 0.77 with both inputs and 0.63 with the spread alone. Because the recession label is itself derived from the path of output, the model was largely recognising a recession from the same data that define it.

*It was not a forecast.* Inputs and label came from the same month. In addition, quarterly GDP had been interpolated to months, so each month contained part of the following quarter's result.

*The setting was not chosen by the search.* The grid search selected $C = 0.3$ and $gamma = 0.1$, which score 0.73. How the reported $C = 9$ was chosen is not documented. If a setting is picked by its score in the test period, that period no longer tests anything.

*The score flatters.* The F1 reported is an average over both classes, weighted by frequency, so it mostly rewards recognising expansions. For recessions alone the same model scores 0.72. Never predicting a recession scores 0.61 on the reported measure.

== The data
Version 1.0 stated that missing observations were interpolated. @fills shows what that involved. In 8 of the 14 yield series the source file has no early data. A value for January 1970 had been entered by hand, without a source, and joined to the first real observation by a straight line. For the Italian ten-year yield that line runs for 21 years. Altogether 982 of 8,036 monthly yields, 12%, are of this kind. The German series, the basis of the headline model, is complete.

#fig("fig6_data_fills", [Yield data in version 1.0. Orange sections are straight lines from a hand-entered January 1970 value.], w: 88%) <fills>

== What holds up
Several of version 1.0's judgements survive. It chose the German spread over the aggregate, and that remains the better predictor. It reported its false alarms openly and concluded that practical usefulness was limited, a more cautious reading than its own headline number suggested. It named the ECB as a likely cause, which later research supports. The idea of testing the curve in the euro area with modern classifiers was sound. Smaller corrections are listed in Appendix A.

= Data <data>
*Interest rates.* Monthly three-month interbank rates and ten-year government bond yields for Germany, Spain, France, Ireland, Italy and the Netherlands come from the OECD through FRED, downloaded in December 2026. German data run without gaps from January 1970 to November 2026, 683 months. The two rates give the term spread.

*Euro-area aggregate.* A country enters only when both its yields are observed. Weights are the previous year's nominal GDP, rescaled over the countries present, and held at their 2017 values from 2018 onwards because the version 1.0 GDP file ends there. The United Kingdom, part of version 1.0's aggregate, is excluded. The aggregate therefore consists of Germany and France until 1980, when Spain enters. The Netherlands follow in 1982, Ireland in 1984 and Italy in 1991.

*Recessions.* The main definition is the chronology of the CEPR–EABCN Euro Area Business Cycle Dating Committee, which identifies declines in the level of activity. A recession runs from the quarter after the peak to the trough quarter. The committee has dated six since 1970, covering 14% of months. Its September 2026 statement, based on data to the second quarter of 2026, reports continued growth and dates no new peak, so months up to June 2026 count as expansion. Such dates are judgements, not measurements. @second tests how much depends on them, using the German Council of Economic Experts' dates for Germany and a rule based on output, industry and unemployment.

The second is the OECD-based indicator used in version 1.0, which marks periods when growth falls below trend. It was discontinued in August 2022.

#fig("fig5_labels", [Three versions of "recession". The OECD series marked 40% of months in version 1.0's sample.]) <labelfig>

@labelfig shows how different they are. The OECD series marks 40% of months in version 1.0's sample, hardly "the highly improbable" of the title. It is also revised: the 1985–87 recession on which version 1.0 trained no longer exists in the published series, and one beginning in December 2017 has been added.

*GDP growth*, used in one comparison only, is kept quarterly and treated as known two months after the quarter ends.

= Method <method>
== Models
All models forecast whether month $t + 12$ will be a recession month, using the spread in month $t$. The twelve-month horizon follows Moneta (2005). It was not chosen for its results, and all horizons from 0 to 24 months are reported.

/ SVM: finds the boundary that separates recession from expansion months with the widest margin, allowing for curved boundaries (James et al., 2013) through a radial kernel $K(x, x') = exp(-gamma (x - x')^2)$. The parameters $C$ and $gamma$ are selected on contiguous blocks of the training data.
/ Logit and probit: model the recession probability as an S-shaped function of the spread. The logit uses the logistic function and the probit the normal distribution.
/ Inversion rule: warns when the spread is below zero. It has no parameters.

With a single input there is a limit to what a complex model can add. Logit, probit and the inversion rule all say "the lower the spread, the higher the risk", so within a given training sample they rank months identically and differ only in where they place the alarm. An SVM can do better only if the relationship changes direction somewhere.

== Testing without hindsight
Each January from the start of the test period the models are re-estimated on past data and then issue twelve monthly forecasts. An outcome enters the training data only twelve months after it occurs, because recessions are dated with delay. The level at which a warning is issued is likewise learned from the training data. The test covers January 1990 to June 2026, 438 months with four recessions.

One element of hindsight remains: yields are hardly revised, but the recession dates are today's.

== Measures
The main measure is the area under the ROC curve (AUC): the probability that a randomly chosen recession month received a higher risk score than a randomly chosen expansion month (Berge and Jordà, 2011†). A value of 0.5 is a coin flip and 1 is perfect. It does not depend on the alarm level or on how frequent recessions are.

Neighbouring months are nearly copies of each other, so standard errors that treat them as independent are far too small. Intervals here come from a bootstrap that resamples 36-month blocks. The $p$‑values come from shifting the recession series in time against the spread and counting how often the shifted series fits at least as well.

= Results <results>
== The signal by era and horizon
#fig("fig3_horizons", [How well the German spread ranks recession risk, by months ahead.]) <horizons>

#let inf = rows("inference").filter(r => r.spread == "S_DEU" or r.spread == "S_EA").filter(r => r.period in ("1970-2026", "1970-1998", "1999-2026"))
#figure(tab((1.2fr, 1.3fr, 1.2fr, auto, auto, auto),
  ([Recessions], [Spread], [Period], [AUC], [95% interval], [_p_]),
  inf.map(r => (r.target, if r.spread == "S_DEU" [German] else [Euro area], r.period.replace("-", "–"), f2(r.auc), [#f2(r.lo)–#f2(r.hi)], if float(r.p_shift) < 0.005 [\<0.01] else [#f2(r.p_shift)])),
  al: (x, _) => if x < 3 { left } else { right }),
  caption: [Ranking ability twelve months ahead.]) <inference>

Over the whole sample the German spread ranks CEPR recessions well, with an AUC of 0.80 (@inference). This agrees with Sabes and Sahuc (2023). The average, however, hides two very different periods. Until 1998 the AUC is 0.91. Since the launch of the euro it is 0.61, with an interval from 0.34 to 0.89 and a $p$‑value of 0.28. @horizons shows that the drop is not specific to twelve months. At six months the later figure is higher, 0.70, but still well below its earlier level. The same spread has also come to mean less: a logit fitted to 1970–1998 turns the December 2023 value of −1.8 into a recession probability of 54%, while one fitted to 1999–2026 gives 23%.

The euro-area aggregate is weaker than the German spread in both periods, and since 1999 no better than a coin flip. Aggregation mixes recession expectations with sovereign credit risk: between March and December 2011, on the way into a recession, the German spread fell from 2.0 to 0.5 points while the Italian one rose from 3.7 to 5.4.

== Forecasts in simulated real time <walk>
#let wf = rows("walkforward").filter(r => r.target == "CEPR" and r.features == "S_DEU" and r.h == "12" and r.last == "")
#figure(tab((1.5fr, auto, auto, auto, auto, auto),
  ([Model], [AUC], [95% interval], [Precision], [Recall], [F1 (recessions)]),
  wf.map(r => (r.model, f2(r.auc), [#f2(r.auc_lo)–#f2(r.auc_hi)], f2(r.precision), f2(r.recall), f2(r.f1)))),
  caption: [German spread, CEPR recessions, twelve months ahead, January 1990 to June 2026.]) <wftable>

#fig("fig4_probability", [Probability of recession from the logit model, plotted in the month being forecast. Grey: CEPR recessions.]) <prob>

When the models may use only past data, the AUC falls to 0.68 (@wftable). SVM, logit and probit issue exactly the same warnings in all 438 months. The SVM's AUC differs from the logit's by less than 0.01, with an interval for the difference from −0.16 to 0.11. The inversion rule, which estimates nothing, ranks risk at least as well (0.72), although it raises more false alarms. Machine learning adds nothing here, as the argument in @method suggests and as Puglia and Tucker (2020) found for the United States.

@prob shows where the signal succeeded and failed. The models caught all 18 months of the 1992–93 recession and 11 of 15 in 2008–09. They caught none of the 18 months of the 2011–13 debt crisis and none of the six pandemic months. Since 1999 they have issued 45 monthly warnings. Eleven were right, all in 2008–09.

== The model of January 2018
The strictest test is to freeze the model at the time version 1.0 was finished and let it run. From January 2018 to June 2025 it receives new spreads and forecasts January 2019 to June 2026. No setting is changed.

#let fr = rows("frozen")
#figure(tab((1.5fr, auto, auto, auto, auto),
  ([Model frozen in January 2018], [Warnings], [Correct], [False], [Recession months missed]),
  fr.map(r => (r.model, r.warnings, r.hits, r.false_alarms, str(int(r.recession_months) - int(r.hits))))),
  caption: [Ninety monthly forecasts for January 2019 to June 2026.]) <frozentab>

Measured against euro-area recessions, every warning was false (@frozentab). The pandemic was missed at this horizon, which nobody should hold against a bond market. The 25 false alarms, 23 of them for 2024 and 2025, need a closer look, because the curve had not been as deeply inverted for three decades. @second takes that look.

== Seven inversions
#let ep = rows("episodes")
#figure(tab((auto, auto, auto, auto, auto, auto),
  ([First month], [Last month], [Months inverted], [Lowest], [Next recession], [Lead, months]),
  ep.map(r => (r.first, r.last, r.months_inverted, f2(r.deepest), r.next_recession, if r.lead_months == "" [–] else [#int(float(r.lead_months))]))),
  caption: [German inversions of at least three months. Episodes less than a year apart are merged. "Next recession" refers to the euro area and looks up to 36 months ahead.]) <episodes>

#fig("fig1_spread_timeline", [German term spread, January 1970 to November 2026. Orange: inverted.]) <timeline>

A forecasting record of 438 months sounds like a lot of evidence. In truth there are seven inversions and six recessions (@episodes, @timeline). Four inversions were followed by a recession within two years, one after almost three years, and two not at all, although the first of these was already under way when the data begin. One of the four preceded the pandemic by six months, which was surely coincidence. In the other direction, the recession of 2011–13 arrived without any inversion.

The inversion of 2023–25 is the third-longest continuous one in the sample, after 1990–94 and 1979–82, and deeper than that of 2007–08. Both longer ones came with euro-area recessions.

== The label decides the answer <labels>
On the OECD definition the spread was a weaker predictor before 1999 (AUC 0.72 instead of 0.91) and has been no better since (0.61). In simulated real time the AUC at twelve months is about 0.5 for every model. The spread anticipates falls in activity, not mere slowdowns. Studies that define recession as output below trend, including Gogas et al. (2015) and version 1.0, therefore ask a different and harder question than those using committee dates. Results from the two groups should not be compared.

== How robust is the decline? <robust>
#let rb = rows("robustness")
#figure(tab((1fr, auto, auto, auto, auto),
  ([Variant], [1970–1998], [1999–2026], [Decline], [95% interval]),
  rb.map(r => (r.case, f2(r.auc_before), f2(r.auc_since), f2(r.gap), [#f2(r.lo) to #f2(r.hi)]))),
  caption: [AUC before and since 1999. CEPR recessions unless stated.]) <robusttab>

The decline appears in all ten variants of @robusttab, including the one without the pandemic. Its size is uncertain. The interval excludes zero only in the baseline, and there only just. The variants share the same few recessions, so ten agreeing results are not ten independent confirmations. The honest summary is that the data point firmly in one direction and that three recessions per era are too few to prove it.

= Was the false alarm really false? <second>
So far this thesis has treated the committee's dates as the truth. They are judgements: made late, by people who weigh evidence differently, on data that are later revised. If two or three independent signals say that a downturn took place, a warning for that period should not be filed as a plain error. The same standard must then apply to silence. A downturn that the curve did not announce is a miss, even if the main committee never dated it.

== The referees disagree
@labelfig already showed that the OECD series dropped one recession and gained another. The euro-area committee was itself careful about the period in question. In June 2023 it wrote that calling a recession "would be premature" and that, should the slowdown broaden, the previous peak "may—or may not—be 2022Q3" (CEPR–EABCN, 2023). It later described stagnation and then modest growth, and has dated no peak.

For Germany, the Council of Economic Experts (GCEE) keeps a chronology built on similar principles. @verdicts shows how its view of the same months moved.

#figure(tab((auto, 1fr, auto, auto),
  ([Report], [View of Germany], [GDP 2023], [GDP 2024]),
  (([Nov 2022], [Expects a slight fall in output in 2023], [−0.2%], [–]),
   ([Nov 2024], ["The German economy is stagnating"], [−0.3%], [−0.1%]),
   ([Nov 2025], [Recession since the fourth quarter of 2022, peak in September 2022. Output fell in all but one quarter until mid-2024], [−0.9%], [−0.5%]),
   ([Nov 2026], [The recession of 2023 and 2024 is "less pronounced". Three falling quarters, until mid-2023, then stagnation], [−1.0%], [0.0%])),
  al: (x, _) => if x < 2 { left } else { right }),
  caption: [The German Council's annual reports on the same period. The 2023 figure in the first row and the 2024 figure in the second are forecasts.]) <verdicts>

The economy of 2023 did not change between these reports. The data did. The council recognised the recession three years after it began, and has not yet said when it ended.

== A rule set in advance
Picking whatever evidence favours the curve would prove nothing. The following rule was therefore written down and stored in the public repository before its results were computed (commit `fa09806`), and it is applied to every month, not only to the disputed ones. The council's peak date and the euro-area GDP figures were known at that point; the outcome of the rule was not.

A month counts as a downturn if at least two of three signals agree:
/ Output: it lies in a run of two or more quarters of falling real GDP.
/ Industry: industrial production, as a three-month average, is below its level a year earlier.
/ Work: the unemployment rate, as a three-month average, is at least 0.5 points above its low of the previous twelve months (Sahm, 2019†).

#let rc = rows("rule_check").filter(r => not r.rule.starts-with("Strict"))
#let pc(x) = [#calc.round(float(x) * 100)%]
Up to September 2022 the rule finds #pc(rc.at(0).recall) of the council's recession months in Germany and #pc(rc.at(1).recall) of the CEPR committee's in the euro area, where the signals start in 1996. About four in ten of the months it flags were not dated by the respective committee. It is a second opinion, not a better truth.

== What the signals say about 2023–25
#fig("fig8_second_opinion", [The disputed period, month by month. Hatched: the council speaks of a recession in 2023 and 2024 but has not dated its end. Warnings are placed in the month they were issued for, twelve months after the spread that caused them.]) <evidence>

*Germany* (@evidence). Output fell for three quarters from late 2022. Industrial production was lower than a year earlier in every month from June 2023 to June 2025, and by the end of 2024 stood about 8% below its September 2022 level. Unemployment rose from 3.0% to about 4%, but too slowly to trigger the third signal. The rule therefore sees a downturn at the start of the episode and again in 2025, but not in 2024.

*Euro area.* Output slipped for two quarters and industry was weak, but never at the same time, and unemployment stayed near its record low. Neither the committee nor the rule finds a downturn.

== The warnings judged again
#let wj = rows("warnings_judged")
#let wv(d, b, k) = wj.filter(r => r.definition == d and r.block == b).at(0).at(k)
#let wrow(d, n) = ([#n], ..("2008-09", "2020-21", "2023-25", "All since 1999").map(b => wv(d, b, "right")), [#wv(d, "All since 1999", "missed") of #wv(d, "All since 1999", "downturn_months")])
#figure(tab((1.7fr, auto, auto, auto, auto, auto),
  ([Warnings that were right according to], [2008–09], [2020–21], [2023–25], [All], [Downturn months missed]),
  (([_Warnings issued_], ..("2008-09", "2020-21", "2023-25", "All since 1999").map(b => [_#wv("CEPR", b, "warnings")_]), []),
   wrow("CEPR", "Euro area, CEPR committee"), wrow("Rule, euro area", "Euro area, two of three signals"),
   wrow("GCEE", "Germany, council (to December 2024)"), wrow("Rule, Germany", "Germany, two of three signals"))),
  caption: [Warnings of the real-time logit from @walk since 1999, judged by four definitions. The model is unchanged. German months after 2025 are not yet dated.]) <judged>

The answer depends on the referee (@judged). For the euro area the warnings of 2023–25 are false by both standards. For Germany the council's wording, taken as a recession that lasted to December 2024, makes 14 of 26 correct. In each of those 14 months at least one independent signal, industrial production, agrees.

That count is fragile, because the end of the recession is an assumption:

#let ge = rows("german_end_dates")
#figure(tab((auto, 1fr, auto, auto, auto, auto),
  ([End], [Reason], [Right, of 26], [AUC since 1999], [95% interval], [_p_]),
  ge.map(r => (r.end, r.reason, r.right, f2(r.auc_since), [#f2(r.lo)–#f2(r.hi)], f2(r.p_shift))),
  al: (x, _) => if x < 2 { left } else { right }),
  caption: [The same warnings under four end dates for the German recession that began in October 2022.]) <ends>

With the output data of 2025 the case for the warnings was fairly good. With those of 2026 it is weak (@ends). A verdict on the yield curve can thus turn on one routine revision of the national accounts.

The warnings were also late. The first was issued in November 2022, two months after the peak the council later identified. It did not announce the start of the downturn. It did point to trouble three years before the council called it a recession, though the council itself expected a slightly shrinking economy that same month.

== The same standard finds new misses
German dates do not only help the curve. They add the recession of 2001–03, 28 months for which the model gave no warning, although the spread had fallen to about zero by the end of 2000. On the council's dates the model missed 49 of 72 recession months since 1999. In the other direction, its silence before the debt crisis of 2011–13, an error for the euro area, was right for Germany, where no recession was dated.

== A German curve for a German economy
#let ov = rows("overlap")
This points to a problem that version 1.0 and the preceding chapters share: they judge a German curve by euro-area recessions. Before 1999 that made little difference. Of the months that were a recession in either area, #pc(ov.at(0).overlap) were a recession in both. Since 1999 the share is #pc(ov.at(1).overlap).

Judged by German recessions, the spread's AUC since 1999 is 0.69 with the council's wording and 0.61 with the end dates that the newest data suggest. Before 1999 it is 0.89. Diverging business cycles may explain part of the decline, but not all of it.

== Verdict
Of the 45 warnings since 1999, 11 are confirmed by the euro-area committee, 26 are disputed, meaning that the German council or the rule supports them, and 8 have no support. This lets the German recession run to December 2024 and is a generous count: with several referees, one of them will often agree by chance. The CEPR dates therefore remain the main yardstick, and the headline results stand.

The label "false alarm" for 2023–25 is nevertheless too simple. The curve was wrong about the euro area. About Germany it was late, and right for some of the period or none of it, depending on data that are still being revised.

= Is the warning worth acting on? <value>
A pension fund or a central bank does not maximise an F1-score. It weighs the cost of missing a recession against the cost of preparing for one that does not come. Let a missed recession month cost $k$ times as much as a false alarm. A forecast has value only if following it is cheaper than the better of two policies that need no forecast: always being prepared, and never being prepared. Value is scaled so that 1 is a perfect forecast and 0 is no better than those policies.

#let va = rows("value").filter(r => r.model == "Logit")
#let vrow(p) = ([#p.replace("-", "–")],) + va.filter(r => r.period == p).map(r => f2(r.value))
#figure(tab((1.4fr, auto, auto, auto, auto, auto),
  ([Cost of a miss relative to a false alarm, _k_], [1], [2], [5], [10], [20]),
  (vrow("1990-2026"), vrow("1999-2026"))),
  caption: [Economic value of the logit warning, twelve months ahead.]) <valuetab>

The warning pays only in a narrow band around $k = 5$ (@valuetab). If false alarms are nearly as costly as misses, it is better to ignore the curve. If misses are far more costly, it is better to be prepared at all times. Since 1999 the best value in the table is 0.11 out of 1. Judged by the council's German dates it would be 0.17, at $k = 2$. An alarm level tuned to each $k$ would do somewhat better at the extremes. The interactive explorer in the repository lets readers set their own costs, horizon and alarm level.

= Discussion
== Why the signal faded
The analysis establishes a change, not its cause. Four explanations are consistent with it.

*A compressed term premium.* From 2015 the ECB bought bonds on a large scale. According to Vaccaro-Grange (2025) this worked mainly through the term premium, the last part of @fisher. A lower premium makes inversion easier: a rise in short rates that once would have flattened the curve now turns it negative. The ECB's own adjustment, from 50% to 35%, points the same way.

*A different kind of tightening.* The 2023 inversion came from the short end. The German three-month rate went from −0.6% in December 2021 to 3.9% two years later, in response to an inflation surge driven largely by energy and supply. Markets expected rates to fall again because inflation would, not because output would collapse. An inversion caused by expected disinflation looks the same as one caused by an expected slump.

*Different recessions.* The three recessions since 1999 began in the banking system, in sovereign debt markets and with a virus. Only the first had the classic sequence of tightening, inversion and downturn, and it is the only one the models caught.

*Diverging economies.* The German curve reflects German prospects as well as euro-area policy. Since 1999 German and euro-area recessions have rarely coincided (@second), so a signal about one is often wrong about the other.

== Version 1.0's forecast, tested
Version 1.0 blamed its false alarms on interest rates held down by the ECB and expected the indicator to recover afterwards. Policy did normalise. Net purchases ended and rates rose from July 2022. For the euro area the curve then produced the longest false alarm since 1970. The original explanation is therefore incomplete at best. Two defences remain. The first is that Germany did suffer a downturn, which the signal accompanied but did not announce. The second is that the ECB still held a large bond portfolio, so the term premium had not fully returned. This second point can only be tested with an adjusted slope, which is the first item on the agenda below.

== Dragon kings or black swans?
Sornette's distinction fits the record better than the statistics do. The crisis of 2008, built up inside the financial system, left tracks in the curve. The pandemic came from outside and left none. The debt crisis of 2011 was internal too, but its tracks were in the spreads between countries, not in the German slope. A dragon king may be visible only to someone looking at the right part of the system. With three cases this is an interpretation, not a finding.

= Implications
*For policymakers.* The slope should not be read as a recession probability without adjusting for the term premium. A flat or inverted curve says that markets expect lower short rates; the reason has to come from elsewhere.

The choice of recession dates deserves the same care as the choice of model, and results should be shown for more than one.

*For investors.* A rule that moves to safety at each inversion would have been defensive for most of 2023 to early 2025 without a euro-area recession. Whether that is acceptable depends on the cost ratio in @value, which every institution can estimate for itself.

*For students of machine learning.* The gap between 0.85 and the results here arose from data handling, not from the algorithm. Three questions would have revealed it: Would this input have been known at the time? What does the score look like without the variable of interest? What does a rule with no parameters achieve?

*Where the curve stands now.* In November 2026 the German spread was +0.5 percentage points: flat by historical standards, not inverted.

= Limitations and next steps
- *Few events.* Six recessions cannot support fine distinctions. Pooling countries would add events, though they are correlated.
- *Uncertain labels.* The recession dates are today's, not those known at the time, and @second shows that they can still change. The end of the latest German recession is an assumption.
- *Many referees.* Judging the same warnings by several definitions raises the chance that one of them agrees. All are reported for that reason.
- *Break date.* 1999 was chosen because the euro began then. The method cannot say whether the change was sudden or gradual.
- *No adjusted slope.* Term-premium estimates and the near-term forward spread were not available for this edition.
- *One predictor.* The comparison does not show that machine learning is useless for recession forecasting, only that it cannot extract more from a single spread.
- *AI drafting.* Text and code were produced by an AI system. The code is tested and the tables are generated from its output, but the interpretation has not been peer reviewed.

The most useful next steps, in order, are to repeat the analysis with a slope adjusted for the term premium; to test the near-term forward spread for the euro area; to add credit spreads, which might have seen 2011; to use real-time data vintages; and to keep a public record of live forecasts. A first one is stored with this edition. Based on the November 2026 spread of +0.5, the logit gives a probability of 12% that November 2027 will be a euro-area recession month. This is below its warning level of 20%.

= Conclusion
Version 1.0 asked whether a support vector machine could predict euro-area recessions from the yield curve, and answered with a qualified yes. The corrected answer is that the curve once could, that the machine added nothing, and that since the euro began the curve has mostly stopped doing so.

The high score of version 1.0 came from GDP data that already contained the answer. Tested properly, the German spread was a strong guide to recessions before 1999 and has been a poor one since. It caught the financial crisis, missed two recessions and then stayed inverted for 26 months without a recession in the euro area. A sophisticated classifier matched the simplest rule at best.

The last of these is not a complete miss. Germany's council of experts did recognise a recession in the same period, three years late and with an end still open. The curve did not foresee it, but it was not reacting to nothing. Judging a warning needs a reliable account of what happened, and that account was revised twice in two years.

This does not make the yield curve worthless. It remains a clear summary of what markets expect of interest rates. The mistake is to treat that expectation as a recession forecast without asking what else is moving the curve. Version 1.0 ended with a warning that he who lives by the crystal ball soon learns to eat ground glass. Nine years of new data suggest the warning was the most accurate forecast in it.

#heading(numbering: none)[References]
#ref-item[Banque de France (2024). What does an inversion of the yield curve tell us? _Bulletin de la Banque de France_, 250/3. †]
#ref-item[Berge, T. J., & Jordà, Ò. (2011). Evaluating the classification of economic activity into recessions and expansions. _American Economic Journal: Macroeconomics_, 3(2), 246–277. †]
#ref-item[Berk, J. (2000). Is the yield curve a useful information variable for the Eurosystem? _ECB Working Paper_, 11.]
#ref-item[CEPR–EABCN (2023). _Not every downturn is a recession_. Findings of the Euro Area Business Cycle Dating Committee, 30 June 2023.]
#ref-item[CEPR–EABCN (2026). _Chronology of euro area business cycles_, and _The latest findings of the Euro Area Business Cycle Dating Committee_, September 2026. #link("https://eabcn.org/dbc/peaksandtroughs/chronology-euro-area-business-cycles")[eabcn.org]. †]
#ref-item[Chinn, M., & Kucko, K. (2015). The predictive power of the yield curve across countries and time. _International Finance_, 18(2), 129–156.]
#ref-item[ECB (2023). The inversion of the yield curve and its information content in the euro area and the United States. _ECB Economic Bulletin_, 7/2023, Box 2.]
#ref-item[Engstrom, E. C., & Sharpe, S. A. (2019). The near-term forward yield spread as a leading indicator: A less distorted mirror. _Financial Analysts Journal_, 75(4), 37–49. †]
#ref-item[Estrella, A., & Hardouvelis, G. A. (1991). The term structure as a predictor of real economic activity. _Journal of Finance_, 46(2), 555–576.]
#ref-item[Estrella, A., & Mishkin, F. S. (1997). The predictive power of the term structure of interest rates in Europe and the United States. _European Economic Review_, 41(7), 1375–1401.]
#ref-item[Estrella, A., & Mishkin, F. S. (1998). Predicting U.S. recessions: Financial variables as leading indicators. _Review of Economics and Statistics_, 80(1), 45–61.]
#ref-item[German Council of Economic Experts (2022, 2024, 2025, 2026). _Annual Report_, Chapter 1 of the editions 2022/23, 2024/25, 2025/26 (Boxes 4 and 5) and 2026/27 (Box 4). #link("https://www.sachverstaendigenrat-wirtschaft.de/en/")[sachverstaendigenrat-wirtschaft.de].]
#ref-item[German Council of Economic Experts. _Business cycle reference dates_, retrieved December 2026. #link("https://www.sachverstaendigenrat-wirtschaft.de/en/topics/business-cycles-and-growth/konjunkturzyklus-datierung.html")[Business cycles of the German economy].]
#ref-item[Gogas, P., Papadimitriou, T., Matthaiou, M., & Chrysanthidou, E. (2015). Yield curve and recession forecasting in a machine learning framework. _Computational Economics_, 45(4), 635–645.]
#ref-item[Harvey, C. R. (1988). The real term structure and consumption growth. _Journal of Financial Economics_, 22(2), 305–333.]
#ref-item[James, G., Witten, D., Hastie, T., & Tibshirani, R. (2013). _An Introduction to Statistical Learning_. Springer.]
#ref-item[Mies, A. (2018). _On the trails of Dragon Kings: Predicting the highly improbable_ (version 1.0). Bachelor thesis, Maastricht University.]
#ref-item[Moneta, F. (2005). Does the yield spread predict recessions in the euro area? _International Finance_, 8(2), 263–301.]
#ref-item[OECD. _Main Economic Indicators_: interest rates, unemployment, output and recession indicators, retrieved from FRED, Federal Reserve Bank of St. Louis, December 2026. #link("https://fred.stlouisfed.org")[fred.stlouisfed.org]. Industrial production from the OECD Data Explorer; euro-area unemployment from the ECB Data Portal.]
#ref-item[Puglia, M., & Tucker, A. (2020). Machine learning, the Treasury yield curve and recession forecasting. _Finance and Economics Discussion Series_, 2020-038. Federal Reserve Board. †]
#ref-item[Rudebusch, G. D., & Williams, J. C. (2009). Forecasting recessions: The puzzle of the enduring power of the yield curve. _Journal of Business & Economic Statistics_, 27(4), 492–503. †]
#ref-item[Sabes, D., & Sahuc, J.-G. (2023). Do yield curve inversions predict recessions in the euro area? _Finance Research Letters_, 52, 103416. †]
#ref-item[Sahm, C. (2019). Direct stimulus payments to individuals. In H. Boushey, R. Nunn & J. Shambaugh (Eds.), _Recession Ready_. Brookings Institution. †]
#ref-item[Schrimpf, A., & Wang, Q. (2010). A reappraisal of the leading indicator properties of the yield curve under structural instability. _International Journal of Forecasting_, 26(4), 836–857.]
#ref-item[Sornette, D. (2009). Dragon-kings, black swans and the prediction of crises. _International Journal of Terraspace Science and Engineering_, 2(1), 1–18.]
#ref-item[Taleb, N. N. (2010). _The Black Swan: The Impact of the Highly Improbable_ (2nd ed.). Random House.]
#ref-item[Vaccaro-Grange, E. (2025). Quantitative easing, tightening, and the term premium channel in the euro area. _Empirical Economics_, 69, 3089–3125. †]
#ref-item[Wheelock, D. C., & Wohar, M. E. (2009). Can the term spread predict output growth and recessions? A survey of the literature. _Federal Reserve Bank of St. Louis Review_, 91(5), 419–440.]

#pagebreak()
#counter(heading).update(0)
#set heading(numbering: "A.1", supplement: [Appendix])
= Corrections to version 1.0
#[
#set par(justify: false)
#show table.cell.where(y: 0): set text(weight: "semibold")
#table(columns: (1fr, 1.25fr), inset: (x: 5pt, y: 5pt), align: left,
  table.hline(stroke: .8pt), table.header([Version 1.0], [Correction]), table.hline(stroke: .4pt),
  [Models use only the term spread], [Every model also used same-month GDP growth of the countries concerned],
  [Models forecast recessions], [Inputs and outcome come from the same month],
  [Table 2: $gamma = 0.01$ for WAV, Germany Adj. and DEU, FRA], [These rows used the software default, one divided by the number of inputs: 0.5, 0.5 and 0.25],
  [Table 2: $C = 9$ "obtained via grid search"], [The search in the notebook selected $C = 0.3$, $gamma = 0.1$],
  [F1-score of 0.85], [Average over both classes, weighted by frequency. For recessions alone, 0.72],
  [Missing data were interpolated], [Eight series start from an undocumented, hand-entered value for January 1970],
  [Eurozone aggregate], [Included the United Kingdom, at an average weight of 19%],
  [Eleven recessions in the training period], [Nine in training, two in the test period],
  [The probit model is based on logistic regression], [Related but distinct: the probit uses the normal distribution, the logit the logistic function],
  [Kernel parameter called $lambda$], [It is $gamma$. In the SVM literature $lambda$ denotes the penalty],
  [Fisher decomposition of the spread], [The term premium was missing from the equation],
  [Anderson et al. (2003) for the seasonal adjustment of GDP], [That paper concerns the US monetary base],
  [Forecasting quotation by "John Kenneth"], [Usually credited to John Kenneth Galbraith, and probably due to Ezra Solomon],
  [Edgar R. Fiedler, "Italian economist"], [An American economist],
  [Estella, Estralla, Mishking], [Estrella, Estrella, Mishkin],
  table.hline(stroke: .8pt))
]

= Replication of version 1.0's six models
#let rp = rows("replication").filter(r => r.run != "as printed in v1.0")
#figure(tab((1.2fr, 1.4fr, auto, auto, auto, auto, auto, auto),
  ([Model], [Settings], [TN], [FP], [FN], [TP], [F1], [Matches print]),
  rp.map(r => (r.model, if r.run.starts-with("gamma") [default $gamma$] else [as printed], r.TN, r.FP, r.FN, r.TP, f2(r.f1_weighted), if r.matches == "True" [yes] else [no])),
  al: (x, _) => if x < 2 { left } else { right }),
  caption: [Confusion matrices on the version 1.0 data. All six printed matrices reproduce under one of the two settings.])

#set text(size: 10.2pt)
= All simulated real-time results
#let wa = rows("walkforward").filter(r => r.last == "")
#figure(tab((auto, auto, auto, 1fr, auto, auto, auto, auto, auto),
  ([Recessions], [Spread], [Months], [Model], [AUC], [95% interval], [Precision], [Recall], [F1]),
  wa.map(r => (r.target, if r.features == "S_DEU" [German] else [Euro area], r.h, r.model, f2(r.auc), [#f2(r.auc_lo)–#f2(r.auc_hi)], f2(r.precision), f2(r.recall), f2(r.f1))),
  al: (x, _) => if x < 4 { left } else { right }),
  caption: [Test period from January 1990 to June 2026 (CEPR) or August 2022 (OECD).])

= Reproducing this edition
From the folder `v2`, with Python 3.11 or later:
```
pip install -r requirements.txt
python -m yieldcurve.run        # main results, about one minute
python -m yieldcurve.signals    # second opinion on the recession dates
python -m yieldcurve.figures    # all figures
python -m yieldcurve.build      # this PDF and the interactive page
python -m pytest                # checks, including one for look-ahead
```
Tables are read from `v2/results` when the document is typeset. `tests/test_text.py` checks the numbers in the text against the same files.
