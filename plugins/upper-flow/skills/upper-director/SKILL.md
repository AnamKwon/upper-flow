---
name: upper-director
description: Direct a Blender short with acting, camera alternatives, cuts or a small event inside a larger scene. Stage the cause and response, test actual frames at the viewing size and export the selected edit. Use for animated storytelling and camera blocking.
---

# Direct a short film

Work in the project directory. Resolve S to [the shared scripts](../upper-flow/scripts) and PY to the Python with Blender. When starting here directly, run `python3 S/done.py start MINUTES` once, omitting MINUTES if unlimited. Use [performers](../upper-character/cast.md) for rigs and [simulation](../upper-flow/references/physics.md) for dynamics when relevant.

## First working scene

In a few lines in plan.md name the emotional turn, its visible cause and the final image. Which physical change could the audience miss on a silent first viewing? Make that moment your first test. Work in small runnable passes. Save a working version before risky changes.

1. Stage this action at scale with rough scenery in place. Test the actual contact, reveal or handoff and time one frame in the intended light. Open the result before detailing the set. Give the eye a clear route from the setting to the action. Use a landmark and overlapping planes. Make level changes visible in profile.
2. Give each performer a characteristic silhouette, a purpose and a rhythm. Lead with the gaze, shift weight before a reach, let the supporting foot settle. Check [grip](../upper-character/cast.md#gripping-a-solid-object) on posed hands. Rehearse the hardest action and its consequences with working rigs. Record the frames of approach, contact, changed state and response.

## Select the edit while it is cheap

Compare two different angles of the **same cause**, including the approach, the first changed state and the response. Use the measured frames in place of the example. Omit camera names to compare every saved camera. Bake physics first.

```sh
PY S/strip.py model.blend --compare 32,39,45,60 choices.png
PY S/framing.py model.blend --sweep 39,45,60 "Moving detail" --cameras @timeline "Alternative"
```

Open the sheet at playback size. Check for an obstruction between poses. The sweep samples the named mesh across cameras. Look at the cause and the reaction together. Each column is one instant. Which row makes the change obvious without an explanation? A tight insert needs the object and enough of the surface or obstacle to see what happened. Avoid a large, partially cut-off bystander. If every angle fails, move the camera or stage the action differently and recheck those same frames. Preserve alternatives when requested.

Use a wider shot for geography, a closer one for intent, then hold through the physical change and show a reaction that changes the relationship. Combine beats if one shot reads best. Respect a continuous-shot request. Run the [cast check](../upper-character/cast.md) on the rough edit. Inspect flagged head crops and left/right reversals across cuts. Preserve screen direction or re-establish it with a neutral angle or a visible move.

If an important action is small, test a genuinely tighter view. Keep context in the neighboring shots. For a moving mesh, after setting the final aspect ratio and baking the motion, add S to sys.path. Use measured frame numbers. Choose an oblique direction that reveals the contact surface and the change of height or depth.

```python
from shots import event_camera, arc_camera
detail = event_camera("Contact", moving_mesh, range(approach, settled+1),
                      side=(1, .35, .3), margin=.15)
# side points from the action towards the camera. margin is per frame edge.
# Bind only the chosen shots. Use one camera per cut and start at frame_start.
for frame, cam in chosen_shots:
    scene.timeline_markers.new(cam.name, frame=frame).camera = cam
```

A cut can break the connection between cause and response. Hold the view through a change of direction. If a fixed camera loses the action to the foreground, rehearse a single moving shot. In Blender Python, `arc_camera("Follow", (start, eye_a, aim_a), (end, eye_b, aim_b), lens=40)` eases between two world-space views around the changing aim, with a level horizon. Use XYZ triples. It returns a new camera and leaves cuts alone. Compare to the fixed shot at the same frames. Use the smallest move that clears the obstruction. Hold for the reaction. Watch at normal speed for distracting travel and a change of screen direction.

This fits sampled mesh bounds. Check occlusion and surrounding features in the render. Compare the selected edit with an alternative by appending `@timeline "Contact"` to the strip command.

## Finish

Inspect the actual edit with `PY S/strip.py model.blend @timeline 12 sequence.png`. Use [inspection](../upper-inspect/SKILL.md) for defects and [finish](../upper-finish/SKILL.md) for delivery. Use `--video @timeline` with final.py for cuts. A named camera locks the entire video to that camera. While frames render, reopen the saved project, test alternate poses and changed inputs in a copy, and verify a few rendered frames against the intended edit. If sound helps and time permits, tie original sound cues to measured events, then verify sync and playback. Confirm the delivered movie and source agree. Keep camera and timing choices reproducible without a private path.
