"""Contact with one closed convex prop. Distances, targets and shifts are in world space.
Use the visible meshes after posing. A sample checks hand vertices, not a swept volume.
"""
from collections import Counter
from math import isfinite

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _surface(prop, side, graph):
    obj = prop.evaluated_get(graph)
    direction = Vector(side)
    if obj.type != 'MESH' or len(direction) != 3 or not all(map(isfinite, direction)):
        raise ValueError('Provide a mesh and a local three-dimensional direction')
    world = obj.matrix_world
    axis = world.to_3x3() @ direction
    if not axis.length or not world.to_3x3().determinant():
        raise ValueError('Use a nonzero direction and a solid prop')
    mesh = obj.data
    points = [world @ v.co for v in mesh.vertices]
    edges = Counter(k for p in mesh.polygons for k in p.edge_keys)
    if not edges or set(edges.values()) != {2}:
        raise ValueError('Use a single closed convex body for the prop')
    center = sum(points, Vector()) / len(points)
    tree = BVHTree.FromPolygons(points, [tuple(p.vertices) for p in mesh.polygons])
    return axis.normalized(), center, tree, points


def palm_target(prop, side, pad):
    """Contact centre for a rounded palm. side points outwards in the prop's local axes.
    pad is the world distance from palm centre to its resting surface, not wrist length.
    """
    if not isfinite(pad) or pad < 0:
        raise ValueError('Use a finite nonnegative palm radius')
    axis, center, tree, _ = _surface(prop, side, bpy.context.evaluated_depsgraph_get())
    point, normal, _, _ = tree.ray_cast(center, axis)
    if point is None:
        raise ValueError('No surface along this direction')
    if normal.dot(axis) < 0:
        normal.negate()
    return point + normal * pad


def inspect_grip(prop, hands, side, *, group=None):
    """Measure signed vertex clearance. Optionally keep one vertex group with weight > .5.
    shift seats the nearest pad against the supporting plane on the chosen side.
    If a hand misses laterally or the prop is curved, recheck clearance after moving.
    """
    graph = bpy.context.evaluated_depsgraph_get()
    axis, center, tree, body = _surface(prop, side, graph)
    samples = []
    for hand in hands:
        obj = hand.evaluated_get(graph)
        if obj.type != 'MESH' or hand == prop:
            raise ValueError('Supply separate hand meshes')
        if group is not None and group not in obj.vertex_groups:
            continue
        index = obj.vertex_groups[group].index if group is not None else None
        mat = obj.matrix_world
        for v in obj.data.vertices:
            if index is None or any(g.group == index and g.weight > .5 for g in v.groups):
                samples.append(mat @ v.co)
    if not samples:
        raise ValueError('No hand vertices in the requested meshes or vertex group')
    clearance = []
    for v in samples:
        p, normal, _, distance = tree.find_nearest(v)
        if normal.dot(p-center) < 0:
            normal.negate()
        clearance.append(-distance if normal.dot(v-p) < 0 else distance)
    plane = max(axis.dot(p) for p in body)
    shift = axis * (plane - min(axis.dot(p) for p in samples))
    return dict(signed_gap=min(clearance), inside=sum(d < -1.e-6 for d in clearance),
                vertices=len(samples), shift=tuple(shift), normal=tuple(axis))


def shift_hand(rig, name, shift, *, pole=None, slide=None):
    """Repose an unconstrained two-bone arm, preserving hand orientation. No keys written.
    shift is a world translation. Supply a world elbow pole if the arm starts straight.
    For a reachable alternative on the same plane pass its world normal as slide.
    This can miss a finite face. Check the new pose after moving.
    """
    from rigkit import aim_bone

    bpy.context.view_layer.update()
    hand = rig.pose.bones[name]
    forearm = hand.parent
    if not forearm or not forearm.parent:
        raise ValueError('Need an upper arm, forearm and hand chain')
    arm = forearm.parent
    chain = arm, forearm, hand
    if any(c for b in chain for c in b.constraints if not c.mute):
        raise ValueError('Move the IK target of a constrained arm instead')
    world = rig.matrix_world.copy()
    start, elbow, wrist = (world @ b.head for b in chain)
    target = wrist + Vector(shift)
    a, b, d = (start-elbow).length, (elbow-wrist).length, (target-start).length
    if slide is not None:
        # Keep the support distance while sliding within the shoulder's reach.
        normal = Vector(slide)
        if len(normal)!=3 or not all(map(isfinite,normal)) or not normal.length:
            raise ValueError('Use a finite nonzero plane normal')
        normal.normalize()
        reach = (a+b)*.998
        if d > reach:
            offset = target-start
            height = normal.dot(offset)
            if abs(height) < reach:
                tangent = offset-normal*height
                target = start+normal*height+tangent.normalized()*(reach*reach-height*height)**.5
                d = (target-start).length
    if not abs(a-b) < d <= a+b:
        raise ValueError('Wrist out of reach. Move the torso or the prop.')
    axis = (target-start)/d
    bend = (Vector(pole) if pole is not None else elbow)-start
    bend -= axis * axis.dot(bend)
    if not all(map(isfinite,bend)) or bend.length < 1.e-6:
        raise ValueError('Specify an elbow pole away from the shoulder-wrist line')
    along = (a*a-b*b+d*d)/(2*d)
    joint = start + axis*along + bend.normalized()*max(0.,a*a-along*along)**.5
    basis = [p.matrix_basis.copy() for p in chain]
    orientation = hand.matrix.copy()
    try:
        aim_bone(rig,arm.name,joint-start,tip=elbow)
        aim_bone(rig,forearm.name,target-joint,tip=world @ hand.head)
        orientation.translation = world.inverted() @ target
        hand.matrix = orientation
        bpy.context.view_layer.update()
        if (world @ hand.head-target).length > 1.e-4 or (world @ forearm.head-joint).length > 1.e-4:
            raise ValueError('Unexpected scale or animation on the arm chain')
    except Exception:
        for p, mat in zip(chain,basis):
            p.matrix_basis = mat
        bpy.context.view_layer.update()
        raise
    return chain


def seat_hand(rig, name, prop, hands, side, *, group=None, pole=None, held=True):
    """Adjust one sampled pose. Return the bones to key, or () if unchanged.
    Keep the side consistent as the object moves. During approach/release set
    held=False to remove penetration without pulling a free hand onto the prop.
    """
    def check():
        return inspect_grip(prop, hands, side, group=group)

    hit = check()
    initial = hit['signed_gap']
    if initial >= 0 and not held:
        return ()
    wrist = rig.pose.bones[name]
    if not wrist.parent or not wrist.parent.parent:
        raise ValueError('Need an upper arm, forearm and hand chain')
    bones = (wrist.parent.parent,wrist.parent,wrist)
    start = [p.matrix_basis.copy() for p in bones]
    def restore(pose):
        for p,m in zip(bones,pose):
            p.matrix_basis = m
        bpy.context.view_layer.update()

    def align(fraction):
        shift_hand(rig,name,Vector(hit['shift'])*fraction,pole=pole,slide=hit['normal'])
        return check()['signed_gap']

    try:
        end = align(1.)
        if abs(end) >= abs(initial) and initial >= 0:
            restore(start)
            return ()
        # A finite face can end before the palm reaches its support plane.
        # Bracket a contact between the original pose and the corrected one.
        if initial * end < 0 and abs(end) > .0001:
            best = [p.matrix_basis.copy() for p in bones]
            error = abs(end)
            lo, hi = 0.,1.
            for _ in range(10):
                restore(start)
                mid = (lo+hi)/2
                gap = align(mid)
                if abs(gap) < error:
                    error = abs(gap)
                    best = [p.matrix_basis.copy() for p in bones]
                if error <= .0001:
                    break
                if gap*initial > 0:
                    lo = mid
                else:
                    hi = mid
            restore(best)
    except Exception:
        restore(start)
        raise
    return bones
