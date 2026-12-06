"""Taper the covered trousers and share hip motion between the trouser rise and soft coat hem."""
from mathutils import Vector


def ramp(t):
    t=min(1.0,max(0.0,t))
    return t*t*(3-2*t)


def blend_toward(obj,vertex,target_weights,amount):
    if amount<=0:return
    groups=obj.vertex_groups
    old={groups[g.group].name:g.weight for g in vertex.groups if g.weight>.00001}
    for name,weight in old.items():
        groups[name].add([vertex.index],weight*(1-amount),'REPLACE')
    for name,weight in target_weights.items():
        group=groups.get(name) or groups.new(name=name)
        group.add([vertex.index],amount*weight,'ADD')


def fit_sitting_clothes(shell,rig):
    pants=[o for o in rig.children if o.name.startswith('PressCreasedTrouser')]
    if len(pants)!=2:raise ValueError('Expected the observer’s full-length trouser legs')
    for ob in pants:
        side=1 if sum(v.co.x for v in ob.data.vertices)>0 else -1
        for v in ob.data.vertices:
            z=v.co.z
            if z<.585:continue
            # The covered top originally rotated intact around a thigh pivot, exposing
            # two trouser corners outside the coat in the game's walking and seated poses.
            inset=ramp((z-.585)/.155)
            centre=Vector((side*(.097+.035*max(0.,(.835-z)/.25)),.001,z))
            v.co.x=centre.x+(v.co.x-centre.x)*(1-.49*inset)
            v.co.y=centre.y+(v.co.y-centre.y)*(1-.49*inset)
            blend_toward(ob,v,{'Hips':1.0},.98*ramp((z-.625)/.115))
        ob.data.update()
    for v in shell.data.vertices:
        z=v.co.z
        if z>.91:continue
        t=ramp((.905-z)/.145)
        # The coat vents flare slightly above each leg. The lower panels follow
        # a share of each thigh's motion while the belt and satchel stay on the hips.
        front=min(1.,max(0.,-v.co.y/.14))
        v.co.x*=1+.051*t
        v.co.y+=(-.014 if v.co.y<0 else .009)*t
        v.co.z+=(.021+.011*front)*t
        left=ramp((v.co.x+.07)/.14)
        blend_toward(shell,v,{'Thigh.L':left,'Thigh.R':1-left},.41*t)
    shell.data.update()
    return {'legs':len(pants),'upperLegGroups':['Hips','Thigh.L','Thigh.R'],'coatDeformStartsAtM':.905}
