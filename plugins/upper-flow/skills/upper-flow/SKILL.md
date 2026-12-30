---
name: upper-flow
description: Plan, build, inspect and refine demanding original work. Use for Blender models and animation, physics simulations, web apps and visual design, posters, interactive explainers, creative writing or code with interacting rules. Also use when asked for upper-flow, 상위 모델처럼, astra처럼, opus 5.6처럼, 완성도 높게, 퀄리티 올려줘, 한 번 더 다듬어줘 or when the result looks 조잡하다. Skip routine fixes with clear local tests.
---

# Upper flow

Work from the requested outcome. Probe the highest-risk assumption early. Open only the relevant guide. Use the commands as written. Read helper source only to diagnose a failure. Batch independent checks, keep output short and isolate errors before retrying.

- Code alone → [code](references/code.md). Prose and creative concepts → [writing](references/writing.md). Stop there. No timer or planning files.
- Browser work centered on a human face → [interactive portrait](references/portrait.md) only. It includes framing, interaction, inspection and delivery.
- Web product or site → [web](references/web.md). Poster or illustration → [poster](references/poster.md). Use the compact path below. Each guide includes inspection. Open the longer specialist skills only for an unresolved problem.
- Models, animation or other visual work → the 3D and visual path below. If the task involves a physics engine, read the relevant part of [physics](references/physics.md).

## Compact visual path

S is the scripts directory next to this file. Run helpers from the working directory. Use a private work folder if inspection notes already exist. Run `python3 S/done.py start MINUTES` with your first tool checks (omit MINUTES if unlimited). Use the original limit. Respect the earlier of the host deadline and the tool clock. Make the decisive working proof in the final medium. Inspect the result at audience size. Repair the main problem, reopen the same state and keep the better version. Reuse evidence for unchanged states. Repeat only for a specific remaining risk.

Keep findings in `defects.md`. Mark actual checks and repairs `- [x]` with observed results, unresolved work `- [ ]`, minor accepted tradeoffs `- [~]` with reasons. Finish with `python3 S/done.py check FILE... --src SOURCE...` using the actual delivery (omit --src for a standalone page). Report verified behavior and any limitations. Stop here.

## 3D and other visual work

Resolve helpers from this file. Use the working directory and read stages as needed. Keep user files intact.

1. Start `python3 scripts/done.py start MINUTES` (omit MINUTES without a limit). Probe available tools, assets, fonts and versions together. For existing work open the result first and go to step 3. For a Blender short with actors, camera alternatives or an event that needs a change of scale, follow [director](../upper-director/SKILL.md) now. It covers planning, the shot tests and the handoff to inspection and finish. Use other reference sections only for a specific construction problem. For a standalone Blender character or rig load [upper-character](../upper-character/SKILL.md) before planning.
2. Plan in the medium. Use [plan](../upper-plan/SKILL.md) and the relevant guide below. Make a small working version of the hardest part first. Look at it immediately. Decide what to keep, change one consequential choice and reopen the same state. Expand the design once the main effect works.
3. [Inspect and repair](../upper-inspect/SKILL.md). Look for a way the main experience fails. Reopen that exact state after a repair. Keep the original if the new version loses something more important.
4. [Finish](../upper-finish/SKILL.md). Recheck the delivered revision, including any late edits. Report verified outcomes and real limitations.

- Models, renders, animation → [3D](references/3d.md). If Clay is available and Blender was not requested, use [Clay](references/clay.md).
- A place as subject → [scene](references/scene.md) takes precedence for space and setting, then 3D for lighting and rendering.
