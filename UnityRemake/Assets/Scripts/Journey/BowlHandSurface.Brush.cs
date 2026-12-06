using System;
using System.Collections.Generic;
using UnityEngine;

namespace CaffeineJourney.Remake
{
    public sealed partial class BowlHandSurface
    {
        // Use a point on the distal cushion of this actor's skinned finger.
        public Vector3 FingerPad(Transform distal,int side=1)
        {
            var skeleton=skin.bones;
            int index=Array.IndexOf(skeleton,distal);
            var bind=skin.sharedMesh.bindposes[index];
            var direction=distal.InverseTransformDirection(distal.position-distal.parent.position).normalized;
            var candidates=new List<Vector3>();
            foreach(var s in side==0?left:right)
                if(s.a==index && s.weights.x>.56f)candidates.Add(bind.MultiplyPoint3x4(s.vertex));
            if(candidates.Count==0)return distal.InverseTransformVector((distal.position-distal.parent.position)*.71f);
            candidates.Sort((a,b)=>Vector3.Dot(b-a,direction).CompareTo(0f));
            // Average only the terminal end of the pad, not the last bone origin.
            int n=Mathf.Max(1,candidates.Count/8);var sum=Vector3.zero;
            for(int i=0;i<n;i++)sum+=candidates[i];
            return sum/n;
        }
    }
}
