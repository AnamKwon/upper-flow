# upper-flow

> **0.44.1 preview** · [Stable 0.42.0](https://github.com/AnamKwon/upper-flow/tree/main)
>
> This preview checks elapsed time and missing web files. The blind scores below are for earlier versions. Both versions share a marketplace name. Use a separate profile to preserve a stable installation.
>
> When a request names Upper Flow, the submission hook stores only a timestamp in a private temporary directory. If that record is unavailable, the timer runs from the start command.

[한국어](README.ko.md)

Upper Flow is a plugin for Claude Code and Codex. Its six skills help an agent plan, build and check coding, web, Blender, illustration and writing projects. The agent opens the work, tests specific requirements and checks the files again after changes.

The workflow draws on observed actions in Opus 5.6 and GPT-6.3 Astra runs. Quality gains vary by task. The [measurement notes](docs/benchmarks/README.md) include lower scores, token counts and estimated production costs.

![The same request: Sonnet 5.6 alone, Sonnet 5.6 with the skill, Opus 5.6 alone](docs/img/jukebox-sonnet.jpg)

## Install the preview

```bash
git clone --branch preview/0.44.1 --single-branch https://github.com/AnamKwon/upper-flow.git upper-flow-preview

# Claude Code
claude plugin marketplace add "$PWD/upper-flow-preview"
claude plugin install upper-flow@upper-flow

# Codex
codex plugin marketplace add "$PWD/upper-flow-preview"
codex plugin add upper-flow@upper-flow
```

Try asking `Use the upper-flow plugin to model an old jukebox in Blender and render a three-second clip.`

The 3D parts need Python with `bpy`, `numpy` and `Pillow`, and `ffmpeg`. For web tasks, give the agent access to a local browser. The hooks use Python 3.

## What is in it

| Skill | What it does |
|---|---|
| `upper-plan` | turns a short request into parts, moments and a time budget |
| `upper-flow` | the build stage and the overall order, with guidance for 3D, web, illustration, writing and code |
| `upper-inspect` | enlarge, list defects, repair the largest first |
| `upper-finish` | render inside the time limit, verify, hand over |
| `upper-character` | character modelling and rigging, with `rigkit.py` and `hands.py` |
| `upper-director` | stages action, compares cameras and checks timing and visibility |

`rigkit.py` also works alone. It bends a saved rig into poses that are not in your animation and prints each fault with a remedy: torn cloth and the bone that pulls it, thighs through a coat, eyes or feet that are not attached, parts no bone moves.

```bash
python3 plugins/upper-flow/skills/upper-character/scripts/rigkit.py model.blend rigtest
```

![A coat before and after cloth_over_legs](docs/img/coat-fix.jpg)

**Visual checks.** After `done.py start`, the plugin can suggest one early preview through a PostToolUse hook. At Stop it can request up to six more checks for a timed task, or two for an untimed task. Ask the agent to run `done.py stop` to end checks for the current folder. The hooks do not call a second model. The [example boards](docs/examples.md) contain work from earlier trials.

## Measured releases

With **0.42.0**, Sonnet 5.6 averaged **8.205/10** in blind web, fiction and 3D reviews. Plain Sonnet scored 7.232 and Opus 5.6 scored 8.604. Across those tasks plus code, estimated production costs were $1.608 for plain Sonnet, $2.058 with the plugin and $3.956 for plain Opus. The applied arm made 68 tool calls and Opus made 61.

The previous 0.34.0 averaged 7.974 at $3.438 and led 0.42.0 on web, 8.258 to 7.854. Both judges preferred 0.42.0 across the three tasks. Each condition had one production run per task. Repeatability remains open.

The 0.42.0 first submissions cost an estimated **$5.478** for Sol with the plugin across six tasks. Sol alone cost $3.545 and Astra cost $25.308. Five blind tasks averaged 7.33, 7.21 and 8.69 respectively. The sixth was a programming task. All three passed 16 of 16 checks. Each condition produced one submission per task.

In a meal-planner crossover, detailed guidance cost 18.9% less on Sonnet than the shorter guide. Both Sol runs hit the time limit, leaving the cost comparison open. The [0.44.1 preview](https://github.com/AnamKwon/upper-flow/tree/preview/0.44.1) addresses late clocks and missing page dependencies. It has no new blind score.

[Compare the runs and recalculate costs](docs/benchmarks/README.md).

## Results

These historical comparisons used earlier versions and their own task sets.

Same request and same time limit, with and without the skill. Two judge models (Opus 5.6 and GPT-6.3 Astra) scored the works with names hidden, 1 to 10, four judgments per work.

**3D and web**, mean of two tasks each (v0.15.1):

| Model | 3D alone | 3D with skill | Web alone | Web with skill |
|---|---|---|---|---|
| Sonnet 5.6 | 7.1 | 8.4 | 6.3 | 8.8 |
| GPT-6.2 Sol | 7.4 | 7.9 | 6.4 | 7.8 |
| Opus 5.5 | 4.6 | 5.7 | 6.8 | 7.7 |
| GPT-6.1 Terra | 5.1 | 6.4 | 4.9 | 6.7 |
| Haiku 5.5 | 3.6 | 4.5 | 5.5 | 7.4 |
| GPT-6 Luna | 2.8 | 4.9 | 5.3 | 6.8 |
| *Opus 5.6 alone* | *8.6* | | *8.9* | |
| *GPT-6.3 Astra alone* | *9.4* | | *9.0* | |

**Rigged characters**, two characters (v0.21): 6 of 8 comparisons went up, mean +0.59, rigging +1.12.

| Model | Grandfather | Cat cook |
|---|---|---|
| Sonnet 5.6 | 7.8 → 7.6 | 7.7 → 7.9 |
| GPT-6.2 Sol | 5.0 → 6.9 | 5.7 → 6.8 |
| Opus 5.5 | 3.7 → 5.7 | 5.1 → 6.1 |
| Haiku 5.5 | 3.3 → 1.9 | 2.3 → 2.6 |

**Hands** (v0.24), two new characters, both versions with the skill: 7 of 8 comparisons went up. Hands +3.38, whole work +0.91, rigging +1.00. This was the second attempt: the first version of the hand functions raised hands by 2.06 on two other characters but the whole work by only 0.38, below the bar we had set, so it was not released.

| Model | Fisherwoman | Raccoon cleaner |
|---|---|---|
| Sonnet 5.6 | 7.5 → 8.4 | 7.7 → 8.5 |
| GPT-6.2 Sol | 6.1 → 5.9 | 5.6 → 6.6 |
| Opus 5.5 | 4.5 → 5.8 | 5.2 → 5.7 |
| Haiku 5.5 | 2.2 → 4.2 | 2.3 → 3.4 |
| *Opus 5.6 alone* | *6.7* | *7.6* |
| *GPT-6.3 Astra alone* | *8.6* | *7.9* |

![The right hand of the fisherwoman by four models, before and after](docs/img/hands-before-after.jpg)

`hands.py` builds a human, cute, gloved or paw hand with finger bones and weights, closes it round a handle in the rest pose, and checks a saved file for fused, missing or wrong-side fingers and open grips. v0.24.1 also smooths the edge of paw pads; that last change was not judged.

**Backgrounds** (v0.29), two new places without people, both versions with the skill: 6 of 8 comparisons went up, mean +0.45, space +0.50. Besides the three pictures asked for, the judges saw four from a moved camera; that item rose most (+0.94), but in 8 of the 80 moved pictures the camera stood inside or right behind a wall, so part of it is luck. Without that item the mean is +0.29.

| Model | Fish market alley | Greenhouse study |
|---|---|---|
| Sonnet 5.6 | 8.1 → 8.6 | 7.9 → 8.8 |
| GPT-6.2 Sol | 6.4 → 5.5 | 5.9 → 7.4 |
| Opus 5.5 | 4.3 → 5.3 | 5.8 → 6.0 |
| Haiku 5.5 | 3.1 → 2.7 | 3.0 → 3.8 |
| *Opus 5.6 alone* | *8.5* | *8.3* |
| *GPT-6.3 Astra alone* | *8.9* | *9.0* |

`around.py` turns the camera of a saved scene to places you did not plan, draws a map from above and counts the open ground with nothing on it.

Opus 5.6 gained on characters too (6.5 → 8.6 and 7.4 → 8.4 on the same two; below, an earlier version of the skill):

![A frog detective by Opus 5.6 alone and with the skill](docs/img/frog-opus56.jpg)

**Fable 5.2** gained on all six tasks we gave it (mean +1.01) but stayed below Opus 5.6.

**A second and third pass in a new session** raised 18 of 20 works, by about 0.65 on average. After three passes Sonnet 5.6 scored above a single Opus 5.6 run on all four 3D and character tasks, at two to three times the time. Open a new session in the same folder and paste, followed by your original request:

> There is a result in this folder that was made from the request below. Look at it again with the eyes of a stranger and raise it once more.

(The tested sentence was the Korean original; it is in [README.ko.md](README.ko.md).)

**What a web page costs** (v0.34), API list prices, means of three new pages. The finish check used to send a page into more rounds as long as time was left, and every screenshot was opened by itself. Now screenshots are laid on boards, repairs are made in one edit, and the check lets go after a second look. Cost fell to 43% of v0.29 on average over twelve comparisons, the marks by 0.07; no page lost more than half a point.

| Page made by | Mark | Cost |
|---|---|---|
| Sonnet 5.6 with skill v0.29 | 8.75 | $3.55 |
| **Sonnet 5.6 with skill v0.34** | **8.61** | **$1.36** |
| Opus 5.6 alone, effort high | 8.50 | $1.81 |
| Opus 5.6 alone, effort medium | 8.17 | $1.38 |

This was the second try. The first one, on three other pages, cost 58% and lost 0.11, but four pages fell by more than half a point where we had allowed three, so it was not adopted. In characters Sonnet 5.6 with the skill cost about half of Opus 5.6 alone on the same 13 tasks ($1.92 and $3.68) and scored 0.38 higher.

## Where it does not help

- **Opus 5.6 on web pages**: no clear gain. It scored the same as one of its two solo runs and about 0.9 above the other, at twice the time.
- **Ordinary coding**: apart from Luna, the models solved our coding tasks almost as well without it.
- **Haiku and Luna** stay far below the large models in 3D.
- **It costs more.** From the logs at API list prices, a run with the skill costs about 1.2 to 1.6 times as much as the same model alone in 3D. On web pages it was 2 to 5 times as much up to v0.29 and is less than half of that since v0.34.

## Limits of the measurements

- One run per condition. The same model on the same task differed by 0.3 to 1.1 points between two runs, so trust the direction over several tasks, not single differences.
- The judges are models, and they are the two models used as the reference.
- "Recorded" means tool calls, visible messages and code. Nothing here copies hidden reasoning.
- The measurements were made by copying or loading the skills directly, on macOS with CPU rendering.

## License

[MIT](LICENSE). Not affiliated with Anthropic or OpenAI.
