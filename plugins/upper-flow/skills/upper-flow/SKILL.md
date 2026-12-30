---
name: upper-flow
description: Plan, build, inspect and refine demanding original work. Use for Blender models and animation, physics simulations, web apps and visual design, posters, interactive explainers, creative writing or code with interacting rules. Also use when asked for upper-flow, 상위 모델처럼, astra처럼, opus 5.6처럼, 완성도 높게, 퀄리티 올려줘, 한 번 더 다듬어줘 or when the result looks 조잡하다. Skip routine fixes with clear local tests.
---

# Upper flow

Start with the user's deliverable and constraints. Identify the decision that would be expensive to reverse. Get evidence for it early, then commit to a complete version. A plan is useful when it changes what you make or test. Keep the work itself in focus.

For physics engines or simulated motion also read [physics](references/physics.md) for the relevant medium.

**Choose one path.** Code only → [code](references/code.md). Prose, scripts for performance, campaign ideas or creative concepts → [writing](references/writing.md). Both paths stop there. No visual timer, hook or extra planning files. For an interactive product follow the visual path and apply the code checks to complex logic.

## Visual work

Resolve scripts and linked skills from this file. Run commands with the work folder as the current directory. Use a private work folder for new visual work if the project already contains inspection notes. Read each stage when needed. Run documented helpers directly, inspect their source only if a detail is missing or something fails.

1. Start `python3 scripts/done.py start MINUTES` (omit MINUTES without a limit). Probe available tools, assets, fonts and versions together. For existing work open the result first and go to step 3. For a Blender short with actors, camera alternatives or an event that needs a change of scale, follow [director](../upper-director/SKILL.md) now. It covers planning, the shot tests and the handoff to inspection and finish. Use other reference sections only for a specific construction problem. For a standalone Blender character or rig load [upper-character](../upper-character/SKILL.md) before planning.
2. Plan in the medium. For a poster or illustration, begin with [two small compositions](references/poster.md). For a website, begin with the [working screen](references/web.md). For other visual work use [plan](../upper-plan/SKILL.md) and the relevant guide below. Make a small working version of the hardest part first. Look at it immediately. Decide what to keep, change one consequential choice and reopen the same state. Expand the design once the main effect works.
3. [Inspect and repair](../upper-inspect/SKILL.md). Look for a way the main experience fails. Reopen that exact state after a repair. Keep the original if the new version loses something more important.
4. [Finish](../upper-finish/SKILL.md). Recheck the delivered revision, including any late edits. Report verified outcomes and real limitations.

- Models, renders, animation → [3D](references/3d.md). If Clay is available and Blender was not requested, use [Clay](references/clay.md).
- A place as subject → [scene](references/scene.md) takes precedence for space and setting, then 3D for lighting and rendering.
- For original illustration embedded in a web page → [pictures](references/pictures.md).
