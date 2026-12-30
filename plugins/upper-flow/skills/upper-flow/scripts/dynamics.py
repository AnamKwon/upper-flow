"""Blender rigid bodies for a fresh build. Call bake() before saving or skipping frames.
See references/physics.md for an example. Use unparented meshes in world space."""
import bpy


def body(obj, shape, *, fixed=False, animated=False, mass=1., friction=.5,
         bounce=0., margin=.001):
    """Attach one Bullet body. Use fixed=True for supports, animated=True for a keyed driver.
    For a controlled release use an active animated body and key its kinematic switch.
    Geometry is centred on the origin. Set real sizes in mesh data, apply scale first.
    """
    if obj.type != 'MESH' or obj.parent:
        raise ValueError(f'{obj.name}: provide an independent mesh')
    if max(abs(d-1) for d in obj.scale) > 1.e-5:
        raise ValueError(f'{obj.name}: apply scale before adding a body')
    if obj.rigid_body:
        raise ValueError(f'{obj.name} already has a rigid body')
    if mass <= 0 or margin < 0 or not 0 <= bounce <= 1 or not 0 <= friction <= 1:
        raise ValueError('Use positive mass, nonnegative margin and friction and bounce in [0,1]')
    with bpy.context.temp_override(object=obj, active_object=obj):
        status = bpy.ops.rigidbody.object_add(type='PASSIVE' if fixed else 'ACTIVE')
    if 'FINISHED' not in status:
        raise RuntimeError(f'Could not add body to {obj.name}')
    r = obj.rigid_body
    r.collision_shape = shape
    r.mass, r.friction, r.restitution = mass, friction, bounce
    r.use_margin, r.collision_margin = True, margin
    r.kinematic = animated
    return r


def bake(*, substeps=16, iterations=20):
    """Bake only this scene's fresh rigid world in memory, including the last film frame.
    Call once after completing the colliders, timing, keyframes and dynamics settings.
    """
    scene = bpy.context.scene
    world = scene.rigidbody_world
    if not world or not world.enabled:
        raise ValueError('Add a rigid body and enable its world first')
    cache = world.point_cache
    if cache.is_baked or cache.use_disk_cache or cache.use_external:
        raise ValueError('Use a fresh in-memory cache. Leave existing bakes intact.')
    world.substeps_per_frame = substeps
    world.solver_iterations = iterations
    cache.frame_start, cache.frame_end = scene.frame_start, scene.frame_end
    scene.frame_set(scene.frame_start)
    with bpy.context.temp_override(point_cache=cache):
        status = bpy.ops.ptcache.bake(bake=True)
    if 'FINISHED' not in status or not cache.is_baked:
        raise RuntimeError('Rigid body bake failed')
    scene.frame_set(scene.frame_start)
