# How 0.42.0 was selected

[한국어](README.ko.md) · [Install Upper Flow](../../README.md) · 30 December 2026

We compared the previous public plugin [0.34.0](https://github.com/AnamKwon/upper-flow/tree/3aa2625) and 0.42.0 on Sonnet 5.6. **0.42.0 scored 0.231 points higher across three blind tasks and cost about 40% less across four builds.** The 0.34.0 web entry scored higher. This selection covers two candidates and one production run per condition.

## Same tasks in Claude Code

| Configuration | Web | Fiction | 3D | Mean / 10 | Code | Tool calls | Messages with calls | Build USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Sonnet 5.6 | 6.921 | 8.156 | 6.619 | 7.232 | 16/16 | 49 | 31 | 1.6084 |
| Sonnet + 0.34.0 | 8.258 | 8.094 | 7.569 | 7.974 | 16/16 | 138 | 84 | 3.4381 |
| **Sonnet + 0.42.0** | 7.854 | 9.141 | 7.619 | **8.205** | 16/16 | 68 | 46 | **2.0580** |
| Opus 5.6 | 8.438 | 9.188 | 8.188 | 8.604 | 16/16 | 61 | 26 | 3.9561 |

Claude Code 2.1.358 at high effort had 15 minutes for code, eight for fiction and 20 each for web and 3D. Plugin runs loaded the complete directory and asked to use it. Personal settings, memory, MCP and additional agents were disabled. Run times and machine load varied. The plugin request and its execution overhead are included in the measurements.

**Selection.** Some usage, cost and code results were already known when we set the rule, before judging the creative entries. Require evidence of use, delivery and working core behavior. Compare the three equally weighted task means. If the judges disagreed on direction or the gap was at most 0.1, report uncertainty and prefer the cheaper candidate. Both favored 0.42.0. Astra scored the two versions 8.410 and 8.736. Opus scored them 7.538 and 7.673. The web regression and small 3D difference remain visible.

**Blind review.** Astra 6.3 and Opus 5.6 saw four anonymous entries with no production history or cost. Each judged four orderings per task with each entry appearing once per position. Inputs were phone, desktop and full-page views, staged and neutral 3D views, or story text. We averaged 1–10 marks within each task before averaging tasks. The [24 ballots](ballots.csv) include every axis and rank. Repeated ratings of the same work cannot measure generation variance. One judge also appears as a producer. There was no human panel. The [review cost](review-costs.csv) of $4.0422 is separate from production.

## Do extra calls reverse the price advantage?

- In eight [matched runs](claude.csv), four plain and four with 0.42.0, Sonnet made more calls in three and cost more in zero. Totals were 117 calls for Sonnet and 132 for Opus. The cost-only Opus + 0.42.0 arm had 71 calls and cost $4.8626.
- Against plain Opus, Sonnet + 0.42.0 made more calls in three of four tasks and cost less in all four, with a 48.0% lower total. The [previous plugin](incumbent.csv) made more calls than plain Opus on all four tasks. It cost more on one. Its code task took 31 calls and $0.6994 while plain Opus took six and $0.4647.
- Compared with plain Sonnet, 0.42.0 increased estimated cost by 28.0%. Of the extra $0.4496, cache creation contributed $0.2108, output $0.1558, cache reads $0.0829 and fresh input $0.00008. One message can contain several calls. We count unique tool_use IDs, including errors. Token volumes determine the estimate. The association alone cannot establish causation.

## Behavior and problem difficulty

The [web probes](web.csv) covered seven observations at four widths. Both plugin versions passed 28/28. Plain Sonnet had nine passes, six failures and 13 unavailable observations. Some actions required opening another panel. A separate interaction through the app's navigation confirmed adding, marking and clearing items. Opus had 27 passes and one unavailable observation that worked on retry. We kept the original counts.

For [code](code.csv), we separated correctness of the reservation gate from tests written by each candidate. Only tests passing on both known-good implementations were eligible to detect seeded defects. In table order, 15/16, 15/17, 12/13 and 18/20 were eligible. Both plugin versions had control timeouts. Every eligible suite detected all 13 defects. On [13 earlier code problems](ceiling.csv), Sol, the plugin arm and Astra all scored full marks on 12. Across 759 checks the counts were 759, 758 and 759. The miss concerned virtual scrolling in 0.41.0. Blank versions were unverified in early records. This set has little power to distinguish implementation quality.

## Separate Codex comparison

The [Codex data](codex.csv) cover six first submissions per condition for 0.42.0. Sol 6.2 high, Sol with the plugin and Astra 6.3 persistent cost $3.545, $5.478 and $25.308 with 247, 367 and 376 calls respectively. The five blind task means were 7.207, 7.327 and 8.687. All three passed 16/16 on code. The applied arm trailed Astra by 1.36 points. The 0.41.0 cohort used 11 different tasks. We keep task sets, effort settings and tool accounting distinct. Codex counts top-level calls with nested commands and image views in separate columns.

## What changed on repeated tasks

[First runs](sol-first.csv) cover 50 tasks across versions 0.38–0.42. One round 65 animation lacked final usage. The task mix varied by version, so differences in cohort means cannot isolate a release effect. [Revisions](sol-retakes.csv) hold the prompt, plain Sol and Astra outputs fixed. In 16 of 76 attempts on 28 visual and writing tasks, the revision scored higher and cost less than the initial plugin attempt. The judges also rescored the controls. These observations include grading noise.

In [six 0.42 tasks](sol-trace.csv) the plugin added 120 Sol calls and $1.9328 in estimated cost. Extra cache reads accounted for $1.0781, output $0.5346 and fresh input $0.3201. Three failed Swift commands on the poster returned about 208,000 characters before a switch to Python. Across that run the shell logged 257,460 characters, while the session recorded 82,136 text characters from all tool results, including non-shell calls and excluding images. Neither count gives the billable tokens. On the web task, 0.42 cost $0.4004 more and scored 0.61 lower than plain Sol. A secondary review with scrolled views of the same artifacts reversed that ordering, with 7.71 for plain Sol and 8.16 with the plugin.

A [Sonnet web retest](web-repeat.csv) reused the first 0.34 and 0.42 builds, then added a fresh 0.42 build and a development variant called v98 with explicit image-fit checks. [Eight blind ballots](web-repeat-ballots.csv) put them at 8.471, 7.804, 7.117 and 7.700 respectively. The two new builds used 38 and 31 calls at $0.854 and $0.736. [Judging](web-repeat-reviews.csv) cost another $1.5184. The development variant retained the 0.42 manifest version. It is separate from the public payload. Generation variability and the effect of the guide remain confounded.

On a [long editing-history problem](code-history.csv), all seven implementations passed 16 hidden checks. Tests that also passed the control implementations detected 16 of 17 seeded defects for plain Sonnet, 11 for Sonnet + 0.34 and 17 for both Sonnet + 0.42 and plain Opus. This is a different problem from the reservation gate and stays separate.

## Limitations found in follow-up checks

The 48 release files match the tested snapshot. Two later checks failed on it. When the shared temporary directory is unwritable, the finish hook can lose the task clock. The character inspector lacks a measurement for the gap between the deformed sole and the ground. In a restricted workspace check elapsed time separately. Inspect rendered contact frames for floating feet.

## Shorter web guidance and cost

[Four builds of a meal planner](web-compact.csv) compare 0.42 with v100, an experimental 0.43.0 package. The entry and web guide together shrank from 12,041 to 6,821 bytes. Astra and Opus each reviewed anonymous screenshots twice. Across the [four ballots](web-compact-ballots.csv), each submission appeared in each position once. [Review cost](web-compact-reviews.csv) was $0.7078, separate from production.

| Author | Same-panel score | Tool requests | Estimated production |
| --- | ---: | ---: | ---: |
| Sonnet 5.6 + 0.42 | 7.708 | 27 | $0.6795 |
| Sonnet 5.6 + v100 | 8.658 | 24 | $0.5739 |
| Sol 6.2 + 0.42 | 7.850 | 54 | $0.9337 |
| Sol 6.2 + v100, timed out | 7.733 | 18 | unavailable |

Sonnet gained 0.950 points at 15.5% lower cost. Cached input fell from 690,881 to 420,370 tokens and one-hour cache writes fell from 63,667 to 50,049. Sol v100 logged two provider capacity errors and hit the 20-minute limit. Its 18 recorded responses priced at $0.3582 give a partial sum only. Both new artifacts handled adding a meal, deduplication, manual entry, marking, clearing and reloading at widths of 360, 390, 412 and 1280 pixels. A fixed link on mobile covered some of the menu text in the Sonnet submission. These are single builds on a familiar task, with run-to-run variation still in play.

The [cache read breakdown](cache.csv) treats cached input as response count times average cached input per response. For each task, multiply each factor’s change by the other factor’s mean across conditions. In the six Sol tasks, these terms accounted for $0.4868 and $0.5913 of the $1.0781 increase. The equivalent figures on four Sonnet tasks were $0.0504 and $0.0325. This accounting identity cannot establish a causal effect.

## Async render pool and portability of regression tests

All [six implementations](render-pool.csv) passed 32 hidden behavior checks. Calibration distinguished the control and all 26 seeded defects. The public checks alone detected three. A submitted test suite had to pass against both its own implementation and a correct control to qualify for the primary defect count.

| Author | Calls | Production | Passed on control | Detected / 26 | Secondary / 26 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sol | 11 | $0.2337 | 10/10 | 25 | 25 |
| Sol + 0.42 | 16 | $0.3952 | 16/16 | 25 | 25 |
| Astra | 57 | $3.8616 | 20/20 | 26 | 26 |
| Sonnet | 12 | $0.3971 | 11/15 | excluded | 20 |
| Sonnet + 0.42 | 18 | $0.5580 | 15/24 | excluded | 24 |
| Opus | 10 | $1.1086 | 35/36 | excluded | 25 |

All 36 combinations of six test suites with six submissions passed. The 14 failures against the control involved unhandled Promise rejections. In a secondary check the control observed rejections internally and returned the original Promise. All 14 then passed, allowing the secondary defect count. The primary exclusions stand.

A follow-up probe found that all six differed from the control in the same 35 of 96 scenarios when a new request coincided with a completion. The differences disappeared both when wrapping the control’s Promise and when separating the actions. The contract allowed this timing variation. The implementation scores still provide little discrimination.

## When to use the plugin on Sol

In the first 33 [matched tasks](sol-first.csv) from 0.38–0.40, web (6/7) and fiction (5/6) were the domains with a strict majority of improvements. We applied this selection to the [17 later tasks](codex.csv) from 0.41–0.42. The blind mean covers 14 non-code tasks. Costs cover all 17. Code counts follow tasks 74, 75 and 77.

| Choice | Plugin uses | Blind mean | Code checks | Cost |
| --- | ---: | ---: | ---: | ---: |
| Sol | 0 | 7.123 | 76 · 91 · 16 | $9.0609 |
| Web and fiction | 6 | 7.237 | 76 · 91 · 16 | $10.0109 |
| Except code | 14 | 7.350 | 76 · 91 · 16 | $12.5890 |
| All tasks | 17 | 7.350 | 76 · 90 · 16 | $12.9121 |
| Astra | 0 | 8.689 | 76 · 91 · 16 | $66.6678 |

Limiting use to web and fiction saved 22.5% against always using the plugin and lost 0.11 points. Skipping code preserved the same 14 non-code submissions and saved 2.5%. This retrospective reuses existing submissions. All results were accessible before analysis and these code tasks tell us little about harder problems.

## Do the models need separate instructions?

**This web task gives little support for splitting the default skills by model.** Both models used both guides on the same brief. The detailed v100 guide uses a shared finish procedure. The shorter v101 groups key actions and screen checks in one document. The combined entry and web guide shrank from 6,821 to 5,617 bytes. Content changed along with length.

| Model | Guide | Blind mean | Calls | Estimated final cost | End |
| --- | --- | ---: | ---: | ---: | --- |
| Sol 6.2 | v100 | 7.800 | 33 | unknown | 20 min limit |
| Sol 6.2 | v101 | 5.275 | 9 | unknown | 20 min limit |
| Sonnet 5.6 | v100 | 8.708 | 24 | $0.5739 | completed |
| Sonnet 5.6 | v101 | 8.467 | 28 | $0.7075 | completed |

Astra and Opus reviewed anonymous outputs twice each. Each submission appeared once in each position across the [four ballots](routing-ballots.csv). The earlier compact panel shared the Sonnet v100 artifact, with different peers. Compare within each panel. On Sonnet, v100 cost 18.9% less than v101. The difference in scores was +0.50 for the Astra judge and about −0.02 for Opus.

### Shared and separate choices

Assume equal use of both models. For each pair of guides, we averaged the Sol and Sonnet scores with equal weight. Each column shows the result for the indicated ballots.

| Sol | Sonnet | All 4 | Astra 2 | Opus 2 |
| --- | --- | ---: | ---: | ---: |
| Detailed | Detailed | 8.254 | 8.583 | 7.925 |
| Detailed | Compact | 8.133 | 8.333 | 7.933 |
| Compact | Detailed | 6.992 | 7.417 | 6.567 |
| Compact | Compact | 6.871 | 7.167 | 6.575 |

The detailed guide for both models had the highest pooled score. On the Opus ballots alone, switching Sonnet to compact gained 0.008 points. All four combinations reuse the same submissions. Two guides on one task give little evidence about specialized skills in other settings. Both Sol runs timed out, so total cost rankings are unknown.

[Production records](routing.csv) show two provider capacity errors on the Sol v100 retry and three on Sol v101. The $0.5733 and $0.1493 recorded before cutoff are partial amounts. The saved files were scored for diagnosis. Neither supplies a completed cost comparison. Recorded responses from three new builds priced at $1.4300 plus [separate review](routing-reviews.csv) of $0.7172. Reusing Sonnet v100 incurred no new production.

Of [16 interaction replays](routing-observations.csv), 15 completed the shopping flow on the first attempt. At 1280px a Sonnet v101 notice covered the next button through a 4.5 second click timeout. Retrying after it cleared succeeded. Sol v101 lacked `art.js` and had seven transparent menu canvases at all four widths. Sol v100 painted all seven. Pixel presence and visual quality were assessed separately.

The [image audit](sol-inspection.csv) found one repeated byte sequence among 60 image payloads on four Sol 0.42 tasks. In the web task, 33 shell commands mentioned `./shot` for Sol with the plugin and 13 for Astra. They viewed 25 and 44 images respectively. A single command may capture multiple states. The counts alone cannot explain quality or cost.

### What the 0.44.1 preview addresses

Sol v100 started its 20-minute clock about 397 seconds late. Replaying this timeline at 994.7 seconds changed the display from 10 minutes left to 3. The actual remainder was 205.3 seconds. An explicit request records only a temporary file timestamp. Both CLIs created it before contacting a local test endpoint.

The preview prioritizes a visible subject in the first working draft and checks relative scripts and stylesheets for standalone pages. In 66 archived submissions the check caught the missing file above and accepted the other 65. It also caught 146 deliberate file removals in separate copies. No new generation or blind score was obtained for this preview. The default installation remains the multi-domain 0.42.0 baseline.

## Recalculate

Run from the repository root with Python 3.10+ and its standard library.

```sh
python3 docs/benchmarks/recalculate.py
```

The script checks exported rows, ballot balance, token counts and costs. Private transcripts and local paths are omitted. Hashes identify records. Independent verification of the extraction would require the originals. Estimates sum the token categories below at the historical experiment rates in USD per million tokens. Claude totals were checked against the CLI's total_cost_usd. Subscription charges and actual invoices may differ.

| Model | Fresh input | Cache read | Output | 5m write | 1h write |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sonnet 5.6 | 2 | 0.1 | 10 | 2.5 | 4 |
| Opus 5.6 | 4 | 0.2 | 20 | 5 | 8 |
| Sol 6.2 | 2 | 0.1 | 10 | — | — |
| Astra 6.3 | 8 | 0.4 | 40 | — | — |
