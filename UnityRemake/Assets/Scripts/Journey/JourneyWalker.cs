using System;
using System.Linq;
using UnityEngine;
using UnityEngine.InputSystem;

namespace CaffeineJourney.Remake
{
    [Serializable] public sealed class WalkBookmark
    {
        public string id;
        public float x,z,yaw;
        public int reached;
    }
    public sealed class JourneyWalker : MonoBehaviour
    {
        CharacterController capsule;
        Transform figure;
        KyotoGuestSequence.Figure hands;
        Transform carried;
        Transform basketA,basketB;
        Vector3 carryOrigin;
        Quaternion carryRotation,carryOffset;
        bool automatic, standPressed;
        readonly Transform[] thigh=new Transform[2],shin=new Transform[2],upper=new Transform[2],fore=new Transform[2],foot=new Transform[2];
        readonly Quaternion[,] rest=new Quaternion[2,5];
        Transform hips;
        Vector3 hipRest,figureOffset,walkVelocity;
        Transform chest;
        Quaternion hipRotation,chestRotation;
        float distance,weight,yaw,verticalSpeed;
        Vector3[] route=Array.Empty<Vector3>();
        bool crossesBridge;
        Transform[] people=Array.Empty<Transform>();
        public int Reached {get;private set;}
        public string ActiveNode {get;private set;}
        public bool IsTravelling=>ActiveNode!=null;
        public bool IsDelivery=>route.Length>0;
        public bool AutomaticApproach=>automatic && !CanDock;
        public Vector3 Objective=>route.Length>0?route[Math.Min(Reached,route.Length-1)]:transform.position;
        public bool CanDock=>IsTravelling && IsDelivery && Reached>=route.Length-1 && FlatDistance(transform.position,route[route.Length-1])<.83f;
        static float FlatDistance(Vector3 a,Vector3 b)=>Vector2.Distance(new(a.x,a.z),new(b.x,b.z));
        static Transform Named(Transform parent,string name)=>parent==null?null:parent.GetComponentsInChildren<Transform>(true).FirstOrDefault(t=>t.name==name);
        public void Bind(GameObject actor)
        {
            capsule=gameObject.AddComponent<CharacterController>();
            capsule.radius=.19f; capsule.height=1.64f; capsule.center=new Vector3(0,.85f,0);capsule.skinWidth=.018f;capsule.stepOffset=.23f;
            capsule.enabled=false;
            if(actor==null)return;
            figure=actor.transform;actor.SetActive(true);figure.SetParent(transform,false);figure.localPosition=Vector3.zero;
            var left=Named(figure,"UpperArm.L");var right=Named(figure,"UpperArm.R");
            if(left&&right)
            {
                // Anatomical right crossed with up points away from the observer's face.
                var direction=Vector3.Cross(right.position-left.position,Vector3.up);direction.y=0;
                if(direction.sqrMagnitude>.00001f)figure.rotation=Quaternion.FromToRotation(direction,Vector3.forward)*figure.rotation;
            }
            for(int i=0;i<2;i++)
            {
                string side=i==0?".L":".R";
                thigh[i]=Named(figure,"Thigh"+side);shin[i]=Named(figure,"Shin"+side);foot[i]=Named(figure,"Foot"+side);
                upper[i]=Named(figure,"UpperArm"+side);fore[i]=Named(figure,"Forearm"+side);
                Transform[] joints={thigh[i],shin[i],foot[i],upper[i],fore[i]};
                for(int k=0;k<5;k++)if(joints[k])rest[i,k]=joints[k].localRotation;
            }
            hips=Named(figure,"Hips");
            if(hips){hipRest=hips.localPosition;hipRotation=hips.localRotation;}
            chest=Named(figure,"Chest");
            if(chest)chestRotation=chest.localRotation;
            hands=new KyotoGuestSequence.Figure(figure);
            figureOffset=figure.localPosition;
        }
        public void Begin(string node,bool wide,Transform setting,Vector3 origin,StoryProgress state)
        {
            capsule.enabled=false;ActiveNode=null;route=Array.Empty<Vector3>();Reached=0;verticalSpeed=0;clickDestination=null;automatic=false;standPressed=false;
            walkVelocity=Vector3.zero;weight=0;distance=0;
            if(figure)figure.gameObject.SetActive(false);
            bool delivery=node=="basketWalk"||node=="jarWalk"||node=="salonCarryWalk";
            if(node==null || (!wide && !delivery))return;
            Transform start=Named(setting,"TrailStart"), via=Named(setting,"TrailWaypoint01"),dock=Named(setting,"TrailDock");
            crossesBridge=false;
            if(node=="jarWalk"){
                start=Named(setting,"JarTrailStart")??start;
                via=Named(setting,"JarTrailWaypoint")??via;
            }
            if(!delivery)start=Named(setting,"PlayerSpawn");
            var spawn=start?start.position:origin+new Vector3(-.63f,.03f,-2.24f);
            if(delivery)
            {
                Vector3 final=dock?dock.position:origin+new Vector3(-.23f,0,-.62f);
                var middle=via?via.position:Vector3.Lerp(spawn,final,.54f);
                route=via || node=="basketWalk" ? new[]{middle,final}:new[]{final};
                if(node=="basketWalk"||node=="jarWalk"){
                    var approach=Named(setting,"BridgeNear");var exit=Named(setting,"BridgeFar");
                    if(approach&&exit){
                        route=new[]{approach.position,exit.position,final};
                        crossesBridge=true;
                    }
                }
                if(!start)spawn=final+new Vector3(0,0,-3.42f);
            }
            // The camera and pointer keep their own layer masks. Only pedestrian
            // motion uses these hips, so a seated person never blocks a view or a click.
            people=FindObjectsByType<SkinnedMeshRenderer>(FindObjectsInactive.Exclude,FindObjectsSortMode.None)
                .Where(s=>s.enabled && (!figure || !s.transform.IsChildOf(figure)) &&
                    (s.name.Contains("Skin") || s.name.EndsWith("Body",StringComparison.Ordinal)))
                .Select(s=>Array.Find(s.bones,b=>b && b.name=="Hips")).Where(t=>t).Distinct().ToArray();
            ActiveNode=node;
            var saved=state.walk?.Find(w=>w.id==node);
            float h=0;
            if(saved!=null)
            {
                bool kyoto=node.StartsWith("kyoto",StringComparison.Ordinal);
                bool garden=setting && setting.name.StartsWith("garden",StringComparison.Ordinal);
                float width=kyoto?7.73f:garden?5.42f:4.0f;
                if(!float.IsNaN(saved.x)&&!float.IsInfinity(saved.x))spawn.x=Mathf.Clamp(saved.x,-width,width);
                if(!float.IsNaN(saved.z)&&!float.IsInfinity(saved.z))spawn.z=Mathf.Clamp(saved.z,kyoto?-5.9f:-4.48f,kyoto?12.8f:garden?5.7f:4.36f);
                h=float.IsNaN(saved.yaw)||float.IsInfinity(saved.yaw)?0:saved.yaw;
                Reached=Mathf.Clamp(saved.reached,0,route.Length);
                // Old two-point saves could be standing over the creek east of the bridge.
                // Rejoin the deck from its near end unless this footfall is already on it.
                if(crossesBridge && Reached>0 && spawn.z<route[1].z-.42f){
                    bool onDeck=Mathf.Abs(spawn.x-route[0].x)<.48f && spawn.z>=route[0].z-.2f;
                    Reached=onDeck?1:0;
                }
            }
            else if(delivery)
            {var towards=route[0]-spawn;h=Mathf.Atan2(towards.x,towards.z)*Mathf.Rad2Deg;}
            yaw=h;transform.SetPositionAndRotation(new Vector3(spawn.x,Mathf.Max(.025f,spawn.y),spawn.z),Quaternion.Euler(0,yaw,0));
            if(figure){figure.gameObject.SetActive(true);Pose(0,0);}
            capsule.enabled=true;
        }
        public void Carry(Transform item)
        {
            if(!IsDelivery||!item||!figure)return;
            carried=item;carryOrigin=item.position;carryRotation=item.rotation;
            carryOffset=Quaternion.Inverse(transform.rotation)*carryRotation;
            basketA=Named(item,"BasketGripL");basketB=Named(item,"BasketGripR");
            if(basketA&&basketB)
            {
                var cane=Vector3.ProjectOnPlane(basketB.position-basketA.position,Vector3.up);
                var level=Quaternion.AngleAxis(Vector3.SignedAngle(cane,transform.right,Vector3.up),Vector3.up);
                carryOffset=Quaternion.Inverse(transform.rotation)*level*carryRotation;
            }
        }
        public void Release()
        {if(carried){carried.position=carryOrigin;carried.rotation=carryRotation;carried=null;}}
        public void ShowFigure(bool visible){if(figure && figure.gameObject.activeSelf!=visible)figure.gameObject.SetActive(visible);}
        public void Approach()
        {
            if(!IsDelivery || CanDock)return;
            automatic=true;clickDestination=Objective;
        }
        public void Capture(StoryProgress state)
        {
            if(!IsTravelling || state?.node!=ActiveNode)return;
            state.walk??=new System.Collections.Generic.List<WalkBookmark>();
            var bookmark=state.walk.Find(w=>w.id==ActiveNode);
            if(bookmark==null){bookmark=new WalkBookmark{id=ActiveNode};state.walk.Add(bookmark);}
            bookmark.x=transform.position.x;bookmark.z=transform.position.z;bookmark.yaw=yaw;bookmark.reached=Reached;
        }
        public void Step(Keyboard key, bool moveAllowed,float viewYaw, bool pointerAvailable,JourneyRuntime story)
        {
            if(!IsTravelling)return;
            float lateral=moveAllowed?((key.dKey.isPressed?1:0)-(key.aKey.isPressed?1:0)):0;
            float advance=moveAllowed?((key.wKey.isPressed?1:0)-(key.sKey.isPressed?1:0)):0;
            Vector3 move=Quaternion.Euler(0,viewYaw,0)*Vector3.ClampMagnitude(new Vector3(lateral,0,advance),1);
            var mouse=Mouse.current;
            if(!moveAllowed || !pointerAvailable || mouse==null || !IsDelivery)standPressed=false;
            else if(mouse.leftButton.wasPressedThisFrame || mouse.leftButton.wasReleasedThisFrame)
            {
                Vector2 pos=mouse.position.ReadValue();
                var target=route[route.Length-1];
                bool overStand=!JourneyPointer.OverUI(story,pos) &&
                    (JourneyPointer.NearSegment(Camera.main,pos,target,target+Vector3.up*.82f,.48f) ||
                     JourneyPointer.NearSegment(Camera.main,pos,Objective,Objective+Vector3.up*.25f,.30f));
                if(mouse.leftButton.wasPressedThisFrame)standPressed=overStand;
                if(mouse.leftButton.wasReleasedThisFrame){
                    bool useStand=standPressed && overStand;
                    standPressed=false;
                    if(useStand && !CanDock)Approach();
                    else if(useStand){
                        var options=story.Choices();
                        if(options.Length==1 && story.Choose(options[0].id))return;
                    }
                }
            }
            if(move.sqrMagnitude>.01f){clickDestination=null;automatic=false;}
            if(automatic && IsDelivery && !CanDock)clickDestination=Objective;
            else if(moveAllowed && clickDestination.HasValue)
            {
                var d=clickDestination.Value-transform.position;d.y=0;
                if(d.sqrMagnitude<.1f)clickDestination=null;else move=d.normalized;
            }
            if(automatic && moveAllowed && !CanDock){var towards=Objective-transform.position;towards.y=0;move=towards.normalized;}
            if(CanDock){if(automatic)clickDestination=null;automatic=false;}
            var before=transform.position;
            if(capsule.isGrounded&&verticalSpeed<0)verticalSpeed=-1.0f;
            else verticalSpeed=Mathf.Max(-8f,verticalSpeed-13f*Time.deltaTime);
            if(move.sqrMagnitude>.001f)
            {
                float heading=Mathf.Atan2(move.x,move.z)*Mathf.Rad2Deg;
                yaw=Mathf.MoveTowardsAngle(yaw,heading,(carried?225:300)*Time.deltaTime);
                transform.rotation=Quaternion.Euler(0,yaw,0);
                // Plant and pivot first on a reversal. A carried vessel reduces the turning pace.
                float alignment=Mathf.Max(0,Vector3.Dot(transform.forward,move.normalized));
                move*=Mathf.Lerp(.12f,1,alignment);
            }
            if(!moveAllowed) walkVelocity=Vector3.zero;
            else walkVelocity=Vector3.MoveTowards(walkVelocity,move*1.62f,(move.sqrMagnitude>.001f?5.2f:8.0f)*Time.deltaTime);
            var stride=walkVelocity*Time.deltaTime;
            foreach(var pelvis in people){
                if(!pelvis || !pelvis.gameObject.activeInHierarchy)continue;
                var separation=Vector3.ProjectOnPlane(before-pelvis.position,Vector3.up);
                float distance=separation.magnitude;
                if(distance<.001f || distance>.40f+stride.magnitude)continue;
                var outward=separation/distance;
                float inward=-Vector3.Dot(stride,outward);
                float allowed=Mathf.Max(0,distance-.40f);
                if(inward>allowed)stride+=outward*(inward-allowed);
            }
            capsule.Move(stride+Vector3.up*(verticalSpeed*Time.deltaTime));
            var delta=transform.position-before;delta.y=0;
            distance+=delta.magnitude;
            float arrival=crossesBridge && Reached<route.Length-1?.23f:.72f;
            if(Reached<route.Length && FlatDistance(transform.position,route[Reached])<arrival)Reached++;
            float goal=delta.magnitude/Mathf.Max(.0001f,Time.deltaTime)*.62f;
            weight=Mathf.MoveTowards(weight,Mathf.Clamp01(goal),Time.deltaTime*5);
            if(figure)Pose(distance,weight);
            if(carried)
            {
                float height=ActiveNode=="basketWalk"?.85f:ActiveNode=="jarWalk"?.96f:1.03f;
                Vector3 middle=transform.TransformPoint(new Vector3(0,height,.30f));
                carried.position=middle+Vector3.up*.006f*weight*Mathf.Sin(distance*6);
                carried.rotation=transform.rotation*carryOffset;
                var outward=upper[0]&&upper[1]?Vector3.ProjectOnPlane(upper[0].position-upper[1].position,Vector3.up).normalized:-transform.right;
                Vector3 span=outward*(ActiveNode=="jarWalk"?.087f:.059f);
                var reach=Vector3.up*(ActiveNode=="jarWalk"?.078f:.035f);
                bool twoEars=basketA&&basketB;
                bool nearA=twoEars&&Vector3.Dot(basketA.position-basketB.position,outward)>=0;
                // Fingers follow each outside wall. Keep the two wrists on their own side.
                for(int side=0;side<2;side++)
                {
                    var edge=side==0?span:-span;
                    var toward=-edge.normalized;
                    var grip=twoEars?((side==0)==nearA?basketA:basketB).position+Vector3.up*.011f:carried.position+reach+edge;
                    hands?.Grip(side,grip,transform.forward*.83f+toward*.28f,.62f,twoEars?Vector3.down:toward+Vector3.up*.25f);
                    hands?.CloseWorkingFingers(side,twoEars?.69f:.48f,.52f);
                }
            }
        }
        Vector3? clickDestination;
        void Pose(float travelled,float scale)
        {
            float phase=travelled/1.05f*Mathf.PI*2;
            if(figure)figure.localPosition=figureOffset+Vector3.up*((-.034f+.013f*(1-Mathf.Cos(phase*2))*.5f)*scale);
            float strideTwist=Mathf.Cos(phase)*scale*(carried?.48f:1);
            if(hips)
            {
                hips.localPosition=hipRest;
                hips.localRotation=hipRotation;
                hips.rotation=Quaternion.AngleAxis(3.0f*strideTwist,transform.up)*hips.rotation;
            }
            if(chest)
            {
                chest.localRotation=chestRotation;
                chest.rotation=Quaternion.AngleAxis(-5.5f*strideTwist,transform.up)*chest.rotation;
            }
            if(hands!=null)
            {
                var lead=walkVelocity.sqrMagnitude>.01f?walkVelocity.normalized:transform.forward;
                hands.Look(transform.position+Vector3.up*(carried?1.15f:1.58f)+lead*2.4f,carried?.52f:.66f);
            }
            for(int i=0;i<2;i++)
            {
                float f=Mathf.Sin(phase+(i==0?0:Mathf.PI));
                Turn(thigh[i],rest[i,0],-21*f*scale);
                Turn(shin[i],rest[i,1],Mathf.Max(0,-f)*27*scale);
                Turn(foot[i],rest[i,2],8*f*scale);
                if(hands!=null){
                    hands.PlantWalkingFoot(i,transform.position,transform.forward,travelled/1.05f,scale);
                }
                Turn(upper[i],rest[i,3],13*f*scale);
                Turn(fore[i],rest[i,4],-Mathf.Max(0,f)*9*scale);
                if(!carried && hands!=null)hands.RelaxArm(i,f*scale);
            }
        }
        void Turn(Transform bone,Quaternion idle,float degrees)
        {
            if(!bone)return;
            bone.localRotation=idle;
            bone.rotation=Quaternion.AngleAxis(degrees,transform.right)*bone.rotation;
        }
    }
}
