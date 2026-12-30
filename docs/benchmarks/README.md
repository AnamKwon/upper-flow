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

## Limitations found in follow-up checks

The 48 release files match the tested snapshot. Two later checks failed on it. When the shared temporary directory is unwritable, the finish hook can lose the task clock. The character inspector lacks a measurement for the gap between the deformed sole and the ground. In a restricted workspace check elapsed time separately. Inspect rendered contact frames for floating feet.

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
