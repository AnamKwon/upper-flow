"""Optional Blender armature and a straight grounded walk for a cast of stylised people.
Create one rig at the origin, bind your own meshes in rest pose, then place the actor.
See cast.md for the API. Front is -Y, .L is +X. The walk leaves upper-body keys alone."""
import math
import bpy
from mathutils import Quaternion, Vector


def actor(name, height=1.7):
    """Create an editable armature. Bind geometry to it before posing or placing it."""
    if height <= 0:
        raise ValueError('Use a positive height')
    bpy.ops.object.select_all(action='DESELECT')
    data = bpy.data.armatures.new(name)
    rig = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(rig)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    def link(name, a, b, parent=None):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = Vector(a)*height, Vector(b)*height
        if parent:
            bone.parent = data.edit_bones[parent]
            bone.use_connect = (bone.head-bone.parent.tail).length < height*1e-5
    chain = ('hips','spine','chest','neck','head')
    z = (.51,.56,.64,.722,.765,.95)
    for i,key in enumerate(chain):
        link(key,(0,0,z[i]),(0,0,z[i+1]),chain[i-1] if i else None)
    for sign,side in ((1,'.L'),(-1,'.R')):
        def p(x,z,y=0): return sign*x,y,z
        link('shoulder'+side,p(0,.722),p(.107,.72),'chest')
        link('upper_arm'+side,p(.107,.72),p(.215,.595),'shoulder'+side)
        link('forearm'+side,p(.215,.595),p(.308,.48,-.025),'upper_arm'+side)
        link('hand'+side,p(.308,.48,-.025),p(.35,.43,-.045),'forearm'+side)
        link('thigh'+side,p(.061,.51),p(.061,.28),'hips')
        link('shin'+side,p(.061,.28),p(.061,.05),'thigh'+side)
        link('foot'+side,p(.061,.05),p(.061,.023,-.10),'shin'+side)
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def walk(rig, first, last, distance, steps):
    """Key a straight walk on level ground, along the actor's local -Y. Both feet start
    and finish together. Place the unscaled rig and set yaw in radians before calling.
    Keep hips, legs, foot and rig location free of other animation on this interval.
    """
    if type(steps) is not int or steps < 1 or first >= last or distance <= 0:
        raise ValueError('Use positive distance and an integer step count over a frame interval')
    bones = rig.data.bones
    length = bones['thigh.L'].length
    height = length/.23
    pitch = distance/steps
    if pitch > .265*height:
        raise ValueError('Add steps so one step is no more than 0.265 of the height')
    if max(abs(d-1) for d in rig.scale)>1e-5 or rig.parent or max(abs(rig.rotation_euler[i]) for i in (0,1))>1e-5:
        raise ValueError('Place an independent upright rig with scale 1')
    origin = rig.location.copy()
    forward = rig.rotation_euler.to_quaternion() @ Vector((0,-1,0))
    joints = rig.pose.bones
    def turn(name, angle, frame):
        b = joints[name]
        basis = b.bone.matrix_local.to_quaternion()
        b.rotation_mode = 'QUATERNION'
        b.rotation_quaternion = basis.inverted() @ Quaternion((1,0,0),angle) @ basis
        b.keyframe_insert('rotation_quaternion',frame=frame)

    for frame in range(first,last+1):
        t = (steps+1)*(frame-first)/(last-first)
        i = min(steps,int(t))
        phase = t-i
        s = min(1,max(0,(phase-.10)/.84))
        u = s*s*(3-2*s)
        # Start and stop with zero velocity. A double-support interval connects steps.
        centre = .5*t*t if t<1 else steps-.5*(steps+1-t)**2 if t>steps else t-.5
        heel = max(0,i-1)*(1-u) + min(steps,i+1)*u
        rig.location = origin+forward*(pitch*centre)
        squat = height*(.033-.017*math.sin(math.pi*phase)**2)
        for j,side in enumerate(('.L','.R')):
            swing = j==i%2
            dy = pitch*(centre-(heel if swing else i))
            lift = .047*height*math.sin(math.pi*s)**2 if swing else 0.
            down = 2*length-squat-lift
            reach = math.hypot(dy,down)/(2*length)
            if reach > 1.000001:
                raise ValueError('Shorten step length to keep the foot planted')
            bend = math.acos(min(1,reach))
            angle = math.atan2(dy,down)
            turn('thigh'+side,angle-bend,frame)
            turn('shin'+side,2*bend,frame)
            tip = .20*math.sin(2*math.pi*s)*math.sin(math.pi*s)**2 if swing else 0.
            turn('foot'+side,tip-angle-bend,frame)
        rig.location.z -= squat
        rig.keyframe_insert('location',frame=frame)
