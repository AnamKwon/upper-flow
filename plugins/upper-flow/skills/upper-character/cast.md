# People in a scene

Use [director](../upper-director/SKILL.md) for blocking, lighting and shots. Here concentrate on the performers.

**Build the extremes of the performance before detailing the costumes.** Test the closest encounter and longest stride from the chosen cameras. Vary head shape, proportions, posture and gait. Give faces readable profiles, eye direction and eyebrows. Let one person anticipate something the other notices late. Show the different reactions through timing, hands and weight transfer.

- Represent each foot plant as a fixed point on the actual supporting surface during stance. Find the hip path that lets both legs reach their targets. On uneven terrain clear each edge in swing. Measure both posed soles against the visible surface. A height function or collision plane can be offset from the paving. Check a planted interval and mid-stride. A steady gap suggests a shoe or target offset. A changing one can mean reach, slipping or uneven ground. Repair the source, preserve grips and remeasure other frames. Cover joints from the reverse view as well.
- At a grip, derive the wrist from the surface and the palm thickness. Respect the elbow's reach and keep each hand on its own side. Follow the held object until release. Resume from its actual resting transform. Check approach, grip, release and the next few in-betweens in profile.

- Group repeated geometry by what must move together. Reuse materials and static assets. Reserve modeling and render time for expression, hands, the important moving objects and distinctive set pieces.

## Optional armature for stylised people

Resolve C to [this skill’s scripts](scripts) and add C to sys.path. Keep the work folder current. Each call creates one real editable armature without a mesh. Use your own shapes, proportions and costumes. Front is −Y, up Z, local +X is .L. Make any custom proportion changes before binding. For the walk keep leg dimensions as supplied.

```python
from actors import actor, walk
from rigkit import bind
rig = actor('Performer', height=1.65)
b = rig.data.bones['forearm.L']
# Construct the performer at the origin, in rest pose. Position a sleeve using
# b.head_local and b.tail_local, then update transforms before each bind.
bpy.context.view_layer.update()
bind(sleeve, rig, ['upper_arm.L','forearm.L'])
# Finish all binding before placement. Local sole Z = 0. Head centre near .86 height.
rig.location = start_point
rig.rotation_euler.z = heading_radians
walk(rig, first=1, last=61, distance=1.5, steps=5)
```

Each bone chain starts at hips. Use spine, chest, neck, head, then shoulder, upper_arm, forearm, hand and thigh, shin, foot with .L or .R for paired bones. Restrict weights to the bones that actually carry the part. Cover bends with continuous skin or a designed joint. Check the face and hands at film size. Bind the eyes, hair and hat to head. For a held prop use the hand. Animate upper body and arms yourself, with opposite arm swing and a purposeful settle.

`walk` keys the rig location and two leg chains on level ground, starting and finishing with the feet together. Use positive step lengths up to 0.265 × height. Start with roughly 10–14 frames per step and allow one extra step to close. The root moves along its local −Y. Do not apply another root translation or rotate the pelvis over these keys without recomputing the contacts. For turns, slopes or nonstandard proportions use world-space foot targets and your own IK.

Run `PY C/rigkit.py model.blend rigtest` with Blender Python. In a cast scene this lists changing joints and probes which linked meshes respond when bones are turned. Check `rigtest/result.json` per performer. For mesh shoes weighted to or parented to foot.L/R, read `shoe_support` at the sampled frames. Check surface names, scene units and stance. Rays skip active rigid bodies, so inspect those contacts separately. Missing hits are unknown. For other rigs or ambiguous surfaces, use `loose.py model.blend "Sole" 1,12,24 --on "Path,Step"` in upper-flow/scripts with your actual mesh prefixes and stance frames. With named head bones, the shots section samples the bone ends and kinematic mesh bounds at the start, middle and end of each shot. `actor_overlap` flags actor mesh rays that reach samples inside a kinematic object's evaluated bound box first. It supports perspective and orthographic cameras and checks meshes carried by each rig. Treat the flag as a review lead: the sampled box may be a hidden proxy and does not prove that the object renders there; intentional blocking may also be valid. Sparse samples can miss thin or brief occlusions. The check restores the current frame and camera. The shot section also compares the same pose from outgoing and incoming cameras at a cut. An intentional insert can crop a head. Constraints and switches may need a separate control test. A positive count only proves that some geometry responded. Verify every critical part in motion and in another pose.

## Gripping a solid object

With this skill's scripts on sys.path, use the posed meshes after setting the frame. Use one closed convex prop body. Plan a palm centre with `palm_target(prop, side, pad)` where side is a local outward direction and pad is the palm radius in world units. Fit existing poses like this:

```python
from contact import inspect_grip, seat_hand
side = (1,0,0)  # chosen face, in the prop's axes
# For an unconstrained upper arm, forearm and hand. Use held=False during release.
bones = seat_hand(rig, 'hand.L', prop, meshes, side, group='hand.L', held=True)
print(inspect_grip(prop, meshes, side, group='hand.L'))
```

Negative signed_gap means penetration. Omit group for separate palm meshes. The tool tries a support plane, can slide within reach and tests the resulting grip. A sideways miss, a curved surface or blended weights can still leave a gap or overlap. Check both hands and the forearms. Adjust the body or move an existing IK target if unreachable. Key the returned bones' rotations only after a good pose. Recheck the animation. Sampled vertices cannot rule out every intersection.
