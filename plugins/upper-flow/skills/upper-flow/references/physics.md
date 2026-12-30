# Motion governed by a simulation

Use the engine the user requests. Identify exactly which degrees of freedom it controls, the input that starts the action and the visible consequence. Separate driven animation from simulated motion. For a simple illustration use the lightest method that fits the brief. Name the method honestly.

For a demonstration ask a concrete question a viewer must answer mid-action. Try answering it from a paused, phone-sized frame with sound off. Give a changing quantity a stable visual reference in the scene. Show direction, progress and the boundary of the change. Compare the setup, transition and aftermath before choosing the representative still. Keep the requested real timing and let the audience see the cause.

## Blender rigid bodies

Collision shapes can work while the visible object sinks or floats. In Blender Python, run `loose.py model.blend "Foot,Wheel" 1,15,30 --on "Floor,Plank"` with your mesh or parent prefixes and real support frames. Include the visible surface layers. Check a planted interval, a turn and the last pose. Separate a steady offset from a changing error. Repair the mount and linked geometry together, then recheck grip, clearance and motion.

Lay out the actual scale, pivot, support, clearance and collision meshes. Work in metres when possible. Build a rough, working interaction and run it **before** adding detail. A moving hand or platform can drive a collider. A dynamic object must be free to respond. Keep the visible mesh and its collider aligned. Use a centred primitive for a simple shape, separate fixed pieces for a channel or opening. Check a side view with the proxies visible. Very small bodies can fall through a thin surface.

In a fresh builder with the upper-flow scripts folder on the path, set scene fps and frame range first. For existing independent meshes, scale applied, origins at their centres:

```python
from dynamics import body, bake
body(support, 'BOX', fixed=True, friction=.6, bounce=.6)
rb = body(mover, 'SPHERE', mass=.2, bounce=.7)
# Finish drivers, colliders and timing. Set a margin appropriate to the scale.
bake(substeps=16, iterations=20)
# Now save the .blend, including the rigid world and its in-memory cache.
```

Use `fixed=True, animated=True` for a keyed obstacle. Use `animated=True` on an active body only while it is held. Key `rb.kinematic` true up to release and false from release. Move the parentless body in world space. Keep subsequent motion under simulation control. Rebuild a fresh world after changing inputs. Reopen and scrub the saved scene **out of order**. A sequential preview can work while the exported still, sparse strip or resumed film fails.

If a collision should drive another body, run Blender Python on `S/impact.py file.blend "Driver" "Responder"` with exact rigid-body names (S is the upper-flow scripts folder). It compares saved motion, a fresh solve and that pair disabled. Resolve replay drift before interpreting changes. Inspect the visible surfaces around the first response. A path difference alone cannot establish a convincing impact.

For keyframed rolling without slip, integrate the change around the world axis given by the contact normal crossed with the displacement. Compose it with the starting orientation. Tilting a local rotation axis also adds sideways slip.

## Interactive systems and code

Use the specified model, units, simultaneity rule and integrator. Keep quantities in world coordinates. Decouple drawing, browser events and zoom from simulation time. For a fixed step, carry the remainder across draws and deliberately handle pause, restart and long gaps. When speed can skip an obstacle, find first contact along the motion, respond and account for the rest of the interval. Check initial overlap, tangent and separating motion independently. Avoid counting a resting contact on every update.

For event-driven code, define which state is observable at an event and how continuation from that state behaves. Keep input values faithful to the contract. A shortest decimal rendering of a float can move a boundary. Avoid cancellation in the smaller root or a short time interval. Compute shared event quantities once. Compare an uninterrupted run with a split run just before, exactly at and just after a collision. Perturb the inputs and change the scale. Use an independent calculation for close cases.

## Test causality

Measure a simple case against an independent prediction, including units. Change one real input in a copy, rerun from the same initial state, and compare at the same elapsed time. Try removing support or changing gravity. Verify first contact, the direction and delay of the response, then the resting state. Watch for visible gaps, tunnelling, energy added without a source, and drift. Try another update rate. For a film check the actual frames at playback size. Pose and cut around measured events without forcing the free object's path.
