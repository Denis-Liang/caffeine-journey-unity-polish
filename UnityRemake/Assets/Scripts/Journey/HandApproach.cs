using UnityEngine;
using Figure=CaffeineJourney.Remake.KyotoGuestSequence.Figure;

namespace CaffeineJourney.Remake
{
    // Remember the actual forearm and palm before reaching. Each hand has its own
    // retreat point, including when two people pass the same object.
    internal readonly struct HandApproach
    {
        readonly Figure figure;
        internal readonly int Side;
        readonly Vector3 start,direction,surface;
        public HandApproach(Figure actor,int side)
        {
            figure=actor;Side=side;
            start=actor.Knuckle(side);
            direction=(start-actor.Wrist(side)).normalized;
            surface=actor.PalmNormal(side);
        }
        public Vector3 Start=>start;
        public void Hold(Vector3 target,Vector3 along,Vector3 palm,float closed,float weight=1,float clearance=.045f,Vector3? through=null,Vector3 offset=default)
        {
            weight=Mathf.Clamp01(weight);
            var location=Vector3.Lerp(start,target,weight);
            if(through.HasValue){
                var first=Vector3.Lerp(start,through.Value,weight);
                var last=Vector3.Lerp(through.Value,target,weight);
                location=Vector3.Lerp(first,last,weight);
            }
            location+=offset+Vector3.up*(clearance*Mathf.Sin(Mathf.PI*weight));
            figure.Grip(Side,location,Vector3.Slerp(direction,along.normalized,weight),
                Mathf.Lerp(.23f,closed,weight),Vector3.Slerp(surface,palm.normalized,weight));
        }
    }
}
