"""Bind individual fingers using the disconnected digit cross-sections of the CC0 rest mesh."""
import bpy
from mathutils import Vector


def fit_picking_hand(body, rig):
    vertices = body.data.vertices
    adjacency = [set() for _ in vertices]
    for edge in body.data.edges:
        a, b = edge.vertices
        adjacency[a].add(b)
        adjacency[b].add(a)

    def parts(side, cutoff):
        pool = {v.index for v in vertices if side * v.co.x > .31 and .65 < v.co.z < cutoff}
        islands = []
        while pool:
            first = pool.pop()
            found, fringe = {first}, {first}
            while fringe:
                fringe = set().union(*(adjacency[idx] for idx in fringe)) & pool
                pool.difference_update(fringe)
                found.update(fringe)
            if len(found) >= 6:
                islands.append(found)
        return islands

    def tip(members):
        zs = sorted(vertices[i].co.z for i in members)
        near = [vertices[i].co for i in members if vertices[i].co.z < zs[min(4, len(zs)-1)] + .0003]
        return sum(near, Vector()) / len(near)

    fingers = ('Index', 'Middle', 'Ring', 'Little')
    bind = {}
    for side, sign in (('R', -1), ('L', 1)):
        islands = sorted(parts(sign, .774), key=lambda group: tip(group).y)
        if len(islands) != 4:
            raise RuntimeError('Expected four separated fingers in the neutral hand, found ' + str(len(islands)))
        isolated_thumb = min(parts(sign,.821), key=len)
        for i, (finger, members) in enumerate(list(zip(fingers, islands)) + [('Thumb', isolated_thumb)]):
            fingertip = tip(members)
            if finger == 'Thumb':
                joint = Vector((sign*.374,-.145,.835))
                points = [Vector((sign*.381,-.112,.855)),joint,fingertip]
            else:
                root_y = (-.138,-.112,-.090,-.065)[i]
                knuckle = Vector((sign*.407,root_y,.803 if i!=3 else .794))
                # Actual curved centre-line of this one finger. Cross-section ownership prevents
                # export weights on the next finger even when both fingers touch in the rest pose.
                points = [knuckle]
                for fraction in (.44, .76):
                    height = knuckle.z + (fingertip.z - knuckle.z) * fraction
                    ring = [vertices[j].co for j in members if abs(vertices[j].co.z - height) < .0055]
                    points.append(sum(ring,Vector())/len(ring) if ring else knuckle.lerp(fingertip,fraction))
                points.append(fingertip)
            bind[finger+'.'+side] = (points,members)

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name,(points,members) in bind.items():
        finger, side=name.split('.')
        for i,(a,b) in enumerate(zip(points,points[1:]),1):
            segment=rig.data.edit_bones[finger+str(i)+'.'+side]
            segment.head=a;segment.tail=b
    bpy.ops.object.mode_set(mode='OBJECT')

    # The baseline weights use Euclidean neighbours. Replace weights on the physically
    # separate digit islands with adjacent phalanges of the *same* finger.
    for name,(points,members) in bind.items():
        finger,side = name.split('.')
        groups=[body.vertex_groups[finger+str(i)+'.'+side] for i in range(1,len(points))]
        all_names=['Hand.'+side]+[f+str(i)+'.'+side for f in (*fingers,'Thumb') for i in range(1,3 if f=='Thumb' else 4)]
        for other in all_names:
            body.vertex_groups[other].remove(list(members))
        for ident in members:
            co=vertices[ident].co
            weights=[]
            for a,b in zip(points,points[1:]):
                d=b-a
                t=max(.11,min(.89,(co-a).dot(d)/d.length_squared))
                weights.append(1/((co-a-t*d).length_squared+.000025)**2.6)
            total=sum(weights)
            for group,w in zip(groups,weights):
                if w/total>.001:group.add([ident],w/total,'REPLACE')
    # The two-level CC0 sculpt already has its own nails and fingertip folds.
    # A second cosmetic nail mesh would use a different subdivision interpolation.
    for obj in list(bpy.context.scene.objects):
        if obj.name.startswith('Nail.'):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.view_layer.update()

