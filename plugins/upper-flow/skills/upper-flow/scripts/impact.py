"""Test a rigid-body interaction on a saved Blender file without saving edits.

Blender Python: impact.py file.blend "Driving body" "Responding body"
Use exact rigid-body names. A difference is evidence to inspect, not a contact timestamp.
"""
from math import degrees, dist
from pathlib import Path
import sys

import bpy


def separate(objects, driver, receiver):
    """Copy each shared layer without the receiver, moving only the driver to that copy."""
    layers = {o.name: o.rigid_body.collision_collections for o in objects}
    moving, target = layers[driver], layers[receiver]
    shared = [i for i in range(len(moving)) if moving[i] and target[i]]
    spare = [i for i in range(len(moving)) if not any(bits[i] for bits in layers.values())]
    if not shared:
        raise ValueError('The bodies have no common collision layer.')
    if len(spare) < len(shared):
        raise ValueError('Need a spare layer for each shared collision layer.')
    for old, new in zip(shared, spare):
        for name, bits in layers.items():
            if name != receiver and bits[old]:
                bits[new] = True
        moving[old] = False


def replay(path, driver, receiver, mode):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    scene = bpy.context.scene
    world = scene.rigidbody_world
    if not world or not world.enabled or not world.collection:
        raise ValueError('No enabled rigid world.')
    bodies = [o for o in world.collection.all_objects if o.rigid_body]
    if driver == receiver or not {driver, receiver} <= {o.name for o in bodies}:
        raise ValueError('Choose two different rigid bodies in this world.')
    cache = world.point_cache
    if cache.use_external or cache.use_disk_cache:
        raise ValueError('Use a local scene with an internal cache.')
    if cache.frame_start > scene.frame_start or cache.frame_end < scene.frame_end:
        raise ValueError('The solver cache must cover the shot.')
    if mode != 'saved':
        if cache.is_baked:
            with bpy.context.temp_override(point_cache=cache):
                if 'FINISHED' not in bpy.ops.ptcache.free_bake() or cache.is_baked:
                    raise RuntimeError('Cannot clear the internal bake in memory.')
        if mode == 'separated':
            separate(bodies, driver, receiver)
        end = cache.frame_end
        cache.frame_end = end + 1 if end < cache.bl_rna.properties['frame_end'].hard_max else end - 1
        cache.frame_end = end
    masks = [tuple(o.rigid_body.collision_collections) for o in bodies]
    result = {}
    item = scene.objects[receiver]
    for f in range(cache.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        if any(tuple(o.rigid_body.collision_collections) != m for o, m in zip(bodies, masks)):
            raise ValueError('Animated collision layers require a custom isolation test.')
        if f < scene.frame_start:
            continue
        matrix = item.matrix_world
        r = item.rigid_body
        free = r.type == 'ACTIVE' and r.enabled and not r.kinematic
        result[f] = matrix.translation.copy(), matrix.to_quaternion(), free
    return result


def delta(base, other):
    first = None
    shift = turn = 0.
    for f, (a, q, _) in base.items():
        b, r, _ = other[f]
        moved = dist(a, b)
        relative = q.rotation_difference(r)
        rotated = degrees(relative.angle)
        rotated = min(rotated, abs(360. - rotated))
        if first is None and (moved > .0001 or rotated > .1):
            first = f
        shift, turn = max(shift, moved), max(turn, rotated)
    return dict(first=first, distance=shift, degrees=turn)


def probe(path, driver, receiver):
    tracks = {mode: replay(Path(path).resolve(), driver, receiver, mode)
              for mode in ('saved', 'fresh', 'separated')}
    base = tracks['fresh']
    return dict(frames=len(base), free=sum(t[2] for t in base.values()),
                saved=delta(base, tracks['saved']), separated=delta(base, tracks['separated']))


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    info = probe(*sys.argv[1:])
    print('Responder under solver control:', info['free'], '/', info['frames'], 'frames')
    for key, label in [('saved', 'Saved vs fresh'), ('separated', 'Pair disabled vs fresh')]:
        v = info[key]
        print(f"{label}: first difference {v['first']}, max {v['distance']:.6g} scene units, {v['degrees']:.3f} degrees")
    if info['saved']['first'] is not None:
        print('REVIEW replay differs from the saved motion. Resolve cache or solver drift first.')
    elif not info['free'] or info['separated']['first'] is None:
        print('REVIEW no clear evidence of this pair driving the response. Check release, proxies and layers.')
