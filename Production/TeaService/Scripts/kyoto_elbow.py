"""Keep both plies of the Kyoto seller's work sleeve on the same elbow as the arm underneath."""
import numpy as np


def smooth(value):
    t=np.clip(value,0.,1.)
    return t*t*(3-2*t)


def right_elbow_weights(points,fore,upper,wrist,elbow):
    """Return the existing forearm and humerus mass redistributed along the sleeve.

    Distances follow the physical bone from wrist to elbow. The curve is measured
    at the forearm skin of this actor; the original cloth had already assigned
    most flexion to the humerus 6 cm before the skin changed over.
    """
    axis=elbow-wrist
    axis=axis/np.linalg.norm(axis)
    delta=points-wrist
    height=delta@axis
    radius=np.linalg.norm(delta-height[:,None]*axis,axis=1)
    total=fore+upper
    zone=smooth((height-.126)/.025)*smooth((.326-height)/.047)
    zone*=smooth((.118-radius)/.030)*smooth((total-.75)/.20)
    skin_profile=np.interp(height,[.13,.15,.17,.19,.20,.22,.24,.26,.28,.30,.326],
                           [.995,.993,.984,.961,.930,.770,.570,.370,.190,.080,.010])
    # Preserve the other bone groups and the outer sleeve/cuff positions.
    new_fore=fore+zone*(total*skin_profile-fore)
    return new_fore,total-new_fore


def fit(sleeve,rig):
    if sleeve.get('kyoto_working_elbow_39'):
        return
    fore,upper=(sleeve.vertex_groups[k+'.R'] for k in ('Forearm','UpperArm'))
    vertices=sleeve.data.vertices
    coords=np.array([v.co for v in vertices])
    original=np.zeros((len(vertices),2))
    for v in vertices:
        for membership in v.groups:
            if membership.group==fore.index:original[v.index,0]=membership.weight
            if membership.group==upper.index:original[v.index,1]=membership.weight
    bone=rig.data.bones['Forearm.R']
    f,u=right_elbow_weights(coords,*original.T,np.array(bone.tail_local),np.array(bone.head_local))
    selected=np.flatnonzero(abs(f-original[:,0])>.00001)
    for i in selected:
        for group,value in ((fore,f[i]),(upper,u[i])):
            if value>.000001:group.add([int(i)],float(value),'REPLACE')
            else:group.remove([int(i)])
    sleeve['kyoto_working_elbow_39']=1
    print('Kyoto working sleeve elbow weights:',len(selected),'vertices',flush=True)
