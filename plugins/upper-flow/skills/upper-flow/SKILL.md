---
name: upper-flow
description: Work the way stronger models were recorded to work, so that a smaller or older model gets closer to their result. Use for making something that is judged by how good it is - Blender/3D modelling, renders and animation, web pages, posters and visual design, interactive explainers - and for code whose correctness has many tricky rules. Also use when the user says "상위 모델처럼", "opus 5.6처럼", "astra처럼", "완성도 높게", "퀄리티 올려줘", or complains that a result looks crude or 조잡하다, or asks to raise an existing result ("한 번 더", "더 다듬어줘"). Skip it for small, well-specified edits.
---

# Upper flow

Four stages, each with its own skill. Load the next one when you reach it; if skills cannot be loaded, read the file (`../upper-plan/SKILL.md` and so on, next to this folder).

| Stage | Skill | You leave it with |
|---|---|---|
| 1 Plan | `upper-plan` | `plan.md`: the subject's own idea, the parts or contents, the moments or rules |
| 2 Build | this one, with the reference below | a complete, dense first version |
| 3 Find defects | `upper-inspect` | `defects.md`, worked off, largest first |
| 4 Finish | `upper-finish` | delivered files, checked, all of one version |

Start with `python3 scripts/done.py start MINUTES` (path relative to this skill, run from the work folder, leave MINUTES out if there is no limit) and one command that probes the environment: versions, fonts, tools, core count. To raise work that already exists, go straight to stage 3.

**A character, person, animal or creature that moves: load the skill `upper-character` before planning.** It replaces the shape and weight rules; planning, inspection and finish stay as here.

References for stage 2, read the one that fits before writing:

- 3D, render, animation: [references/3d.md](references/3d.md)
- **the place itself is the subject** (background, environment, yard, street, room, landscape, no main figure): [references/scene.md](references/scene.md) first, it overrides what 3d.md and `upper-plan` say about the share of the setting; then 3d.md for materials, light and render
- web page, UI, poster, interactive explainer: [references/web.md](references/web.md), and for its pictures [references/pictures.md](references/pictures.md)
- code, parsers, rules, algorithms: [references/code.md](references/code.md) (plan and inspect as that file says; the other stages are for visual work)

## Stage 2: what the recordings show

- **The first version decides most of the score.** The stronger runs wrote it in one go or in four or five zones, in 250 to 450 seconds, with 46 helper functions on average; the weakest group had 21. The words went into the thing the request is about and into the medium of its action (the bird, the water around the wheel, the flame, the booking), not into scenery. Write that first, look at it alone and enlarged, and only then the surroundings.
- **Build inspection in**: switches for view, frame, size and quality, so that any state can be looked at within seconds.
- **Nothing waits.** While something renders, write or inspect the next part. A `sleep` longer than 30 seconds without other work is lost time; the weaker group spent 40% of its time that way.
- **Ready-made helpers are for what nobody looks at**, and for hands. Whatever a viewer looks at first is designed for this subject. The same sky, wall or figure in every work is what makes it look like a template.
