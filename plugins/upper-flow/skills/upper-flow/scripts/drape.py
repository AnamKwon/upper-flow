"""Settle fabric on stationary props in a temporary Blender scene. Return an editable still mesh with UVs.

cloth = drape("Linen", (0,0,.38), (.9,.1,0), (-.1,.72,0), [seat, book], linen)
Centre, full edge vectors and colliders use world coordinates. Start clear of all surfaces.
Use simple closed collision proxies. A tilted edge, a short drop and an off-centre load help folds form.
Optional pins are UV pairs, e.g. [(0,1),(1,1)] holds two corners. Never changes the input objects.
"""
import math

import bpy
from mathutils import Vector


def drape(name, center, across, along, supports, material=None, *, pins=(), steps=32, resolution=30):
    """Use Blender Cloth with world -Z gravity, freeze at steps and remove simulation helpers."""
    if type(steps) is not int or steps < 2 or type(resolution) is not int or resolution < 3:
        raise ValueError('Use at least 2 simulation frames and 3 subdivisions')
    center, across, along = map(Vector, (center, across, along))
    if any(len(v)!=3 or not all(map(math.isfinite,v)) for v in (center, across, along)):
        raise ValueError('Use finite XYZ triples')
    width, height = across.length, along.length
    size = max(width, height)
    if not min(width,height) or across.cross(along).length < width*height*.01:
        raise ValueError('Use two non-parallel edges')
    pins, supports = list(pins), list(supports)
    if not pins and not supports:
        raise ValueError('Specify a support or pins for the fabric')
    if any(not (0 <= u <= 1 and 0 <= v <= 1) for u,v in pins):
        raise ValueError('Pin coordinates must lie within [0,1]')
    nx, ny = (max(3,round(resolution*n/size)) for n in (width,height))
    stride = nx+1
    uv = [(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    vertices = [(across*(u-.5)+along*(v-.5))/size for u,v in uv]
    faces = [(k,k+1,k+stride+1,k+stride) for j in range(ny) for k in range(j*stride,j*stride+nx)]
    # Evaluate each original only in its own graph. Normalise solver scale for small props.
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    proxies = []
    for obj in supports:
        target = obj.evaluated_get(graph)
        mesh = target.to_mesh()
        try:
            if mesh is None or not mesh.polygons:
                raise ValueError('Use solid mesh supports')
            points = [(target.matrix_world @ v.co-center)/size for v in mesh.vertices]
            polygons = [tuple(f.vertices) for f in mesh.polygons]
            if target.matrix_world.is_negative:
                polygons = [f[::-1] for f in polygons]
            proxies.append((points,polygons))
        finally:
            target.to_mesh_clear()
    window = bpy.context.window
    original = window.scene
    scene = bpy.data.scenes.new('Drape test')
    objects = []

    def create(label, coords, cells):
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(coords, [], cells)
        mesh.update()
        obj = bpy.data.objects.new(label,mesh)
        scene.collection.objects.link(obj)
        objects.append(obj)
        return obj

    try:
        window.scene = scene
        scene.render.fps = 24
        for points,polygons in proxies:
            prop = create('Temporary collider',points,polygons)
            prop.modifiers.new('Support','COLLISION')
            prop.collision.thickness_outer = .003
            prop.collision.cloth_friction = 10
        obj = create('Temporary cloth',vertices,faces)
        sim = obj.modifiers.new('Drape','CLOTH')
        sim.point_cache.frame_end = steps
        sim.settings.quality = 7
        sim.settings.bending_stiffness = .08
        sim.settings.air_damping = 2
        sim.collision_settings.distance_min = .004
        sim.collision_settings.collision_quality = 4
        sim.collision_settings.use_self_collision = True
        sim.collision_settings.self_distance_min = .005
        if pins:
            group = obj.vertex_groups.new(name='Anchors')
            indices = [round(u*nx)+round(v*ny)*stride for u,v in pins]
            group.add(indices,1.,'REPLACE')
            sim.settings.vertex_group_mass = group.name
        for frame in range(1,steps+1):
            scene.frame_set(frame)
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        result = [p.co.copy()*size for p in evaluated.data.vertices]
        if not all(math.isfinite(v.length) for v in result):
            raise RuntimeError('Unstable fabric. Reduce the drop and simplify colliders.')
    finally:
        window.scene = original
        for helper in objects:
            mesh = helper.data
            bpy.data.objects.remove(helper,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(result, [], faces)
    mesh.update()
    layer = mesh.uv_layers.new(name='Fabric')
    for loop in mesh.loops:
        layer.data[loop.index].uv = uv[loop.vertex_index]
    for poly in mesh.polygons:
        poly.use_smooth = True
    if material is not None:
        mesh.materials.append(material)
    sheet = bpy.data.objects.new(name,mesh)
    sheet.location = center
    original.collection.objects.link(sheet)
    return sheet
