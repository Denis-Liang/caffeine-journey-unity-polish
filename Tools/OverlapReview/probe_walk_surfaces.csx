// Evaluate in Unity Play mode. Test the imported collider in an isolated physics scene.
var options=new UnityEngine.SceneManagement.CreateSceneParameters(UnityEngine.SceneManagement.LocalPhysicsMode.Physics3D);
var testScene=UnityEngine.SceneManagement.SceneManager.CreateScene("Walk fixture test "+System.DateTime.UtcNow.Ticks,options);
var observations=new System.Collections.Generic.List<string>();
try {
    string[][] fixtures={
        new[]{"garden","East open drying house"},new[]{"garden","East kiln and jar stand"},
        new[]{"teaRoom","East low guest seating"},new[]{"teaRoom","East tea merchant crockery dresser"},
        new[]{"salon","East studio painting shelf"},new[]{"londonCoffee","Rack side"},
        new[]{"milan","Cast stool pedestal"},new[]{"seattle","RoomArchitecture"},new[]{"KyotoSetting","Cedar shop • dyed noren"}
    };
    foreach(var row in fixtures){
        var prefab=UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Resources/World/"+row[0]+".prefab");
        var candidates=row[0]=="KyotoSetting"?UnityEngine.Object.FindObjectsByType<MeshCollider>(FindObjectsInactive.Include,FindObjectsSortMode.None):prefab.GetComponentsInChildren<MeshCollider>(true);
        var authored=System.Array.Find(candidates,c=>c.transform.parent && c.transform.parent.name==row[1] && c.name=="Walking and camera clearance");
        if(!authored){observations.Add(row[0]+"\t"+row[1]+"\tmissing");continue;}
        var original=authored.transform;
        var obstacle=new GameObject("Authored fixture under test");
        UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(obstacle,testScene);
        // Preserve mirrored FBX axes and every local scale exactly as authored.
        var chain=new System.Collections.Generic.Stack<Transform>();
        for(var t=original;t;t=t.parent)chain.Push(t);
        Transform leaf=obstacle.transform;
        while(chain.Count>0){
            var t=chain.Pop();var child=new GameObject(t.name).transform;
            child.SetParent(leaf,false);child.localPosition=t.localPosition;child.localRotation=t.localRotation;child.localScale=t.localScale;
            leaf=child;
        }
        leaf.gameObject.layer=authored.gameObject.layer;
        var solid=leaf.gameObject.AddComponent<MeshCollider>();
        solid.sharedMesh=authored.sharedMesh;solid.excludeLayers=authored.excludeLayers;solid.includeLayers=authored.includeLayers;
        Physics.SyncTransforms();
        var b=solid.bounds;
        int tested=0,blocked=0;float bestResidual=0;
        foreach(var side in new[]{Vector3.right,Vector3.left,Vector3.forward,Vector3.back}){
            Vector3 along=Vector3.Cross(Vector3.up,side);
            float width=Mathf.Abs(Vector3.Dot(b.extents,along)),depth=Mathf.Abs(Vector3.Dot(b.extents,side));
            bool accepted=false;
            for(int j=0;j<45 && !accepted;j++){
                var origin=b.center+side*(depth+.5f)+along*(width*((j%15)/7f-1f));
                origin.y=Mathf.Clamp(.38f+.23f*(j/15),b.min.y+.015f,b.max.y-.015f);
                if(!solid.Raycast(new Ray(origin,-side),out var hit,depth*2+1) || Vector3.Dot(hit.normal,side)<.87f)continue;
                var person=new GameObject("Walking controller under test");
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(person,testScene);
                var start=hit.point+side*.5f;start.y=Mathf.Max(.025f,hit.point.y-.70f);person.transform.position=start;
                var walker=person.AddComponent<CharacterController>();walker.radius=.19f;walker.height=1.64f;
                walker.center=new Vector3(0,.85f,0);walker.skinWidth=.018f;walker.stepOffset=.23f;
                Physics.SyncTransforms();bool wall=false;
                float first=float.NaN;
                for(int step=0;step<44;step++){
                    if((walker.Move(-side*.025f)&CollisionFlags.Sides)==0)continue;
                    if(!wall)first=Vector3.Dot(person.transform.position-hit.point,side);
                    wall=true;
                }
                float residual=Vector3.Dot(person.transform.position-hit.point,side);
                tested++;if(wall && first>.025f){blocked++;bestResidual=Mathf.Max(bestResidual,first);}
                UnityEngine.Object.DestroyImmediate(person);accepted=true;
            }
        }
        observations.Add($"{row[0]}\t{row[1]}\t{tested}\t{blocked}\t{bestResidual:F4}");
        UnityEngine.Object.DestroyImmediate(obstacle);
    }
} finally { UnityEngine.SceneManagement.SceneManager.UnloadSceneAsync(testScene); }
return string.Join("\n",observations);
