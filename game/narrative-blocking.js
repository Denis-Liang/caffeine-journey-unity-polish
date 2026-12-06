"use strict";
const AtelierBlocking = (() => {
  // Convert the working table and its cast back to life size in the hall.
  // Close views measure in table units; the walkable stage measures in metres.
  const chambers = {
    salon:[11.8,6.8,1,1.23,.68],
    londonCoffee:[11.83,6.78,.90,1.65,.60], milan:[11.83,6.66,.89,1.67,.66],
    seattle:[11.83,6.74,.88,1.23,.68],
    chemistry:[12.05,6.35,.69,1.64,.52], cabinet:[11.75,6.21,.84,2.32,1.02],
    london:[12,6.9,.71,1.44,.86], teaRoom:[11.8,6.7,.76,1.22,.48],
    kyoto:[10.25,7.25,.88,.77,.42], canton:[11.9,6.45,.73,1.21,.61],
    assam:[11.6,6.7,.73,1.10,.52], office:[11.8,6.8,.91,.80,.48],
    family:[11.9,6.6,.91,1.06,.42], pharmacy:[12.2,6.9,.88,1.78,.55],
    cafe:[12.1,6.9,.9,0,0], origin:[11.9,6.8,.74,1.2,.56],
    customs:[11.8,7,.72,1.10,.60], aftermath:[11.75,6.8,.72,1.14,.60],
  };
  const bystanders = {
    garden:[["picker",8.18,6.48,1.1],["traveller",12.18,5.58,-.62]],
    dock:[["worker",10.32,6.46,-.38],["clerk",14.33,6.83,-1.12],["colonial",13.31,7.85,2.47]],
    hall:[["resident",9.8,6.2,.65],["clerk",12.31,5.6,.24],["resident",13.78,7.37,-1.25]],
    chemistry:[["chemist",10.05,6.10,.75]],
    cabinet:[["host",14.43,5.75,-.58]],
    kyoto:[["wayfarer",11.79,7.95,-1.67]],
    cafe:[["worker",13.86,7.72,-1.72]],
    office:[["worker",13.06,6.82,-.98]],
    family:[["nurse",13.5,5.26,-.45]],
    pharmacy:[["pharm",13.22,5.57,-.35]],
    assam:[["grower",13.22,6.65,-1.2]],
    origin:[["barista",13.53,6.5,-1.2]],
    teaRoom:[["porter",9.73,7.26,1.3]],
  };
  function arrange(mesh,room,marks,angle,walkingVisitor=false) {
    const place=chambers[room], people=[];
    let obstacle=null;
    if(place){
      const [x,z,scale,halfX,halfZ]=place;
      const island=new Expedition3D.Mesh(!!mesh.blocks);
      island.indexedActors=mesh.indexedActors;
      island.rosterDetail="walk";
      island.omitVisitor=walkingVisitor;
      const floor=NarrativeTable.floorLevel(room);
      NarrativeMaterials.setAngle(Math.PI);
      try {
        if(room==="chemistry"){
          island.box(0,-.54,.01,3.96,.86,1.04,"#776450");
          Field3DBench.build(island,"chem",{rotation:marks.alignment??90});
        }else{
          if(room==="cabinet"){
            island.box(0,-.56,.12,5.28,.86,2.16,"#72533d");
            for(const x of [-1.68,0,1.68])island.box(x,-.57,1.22,1.55,.64,.036,"#86694c");
          }
          NarrativeTable.draw(island,room,room==="salon"?{...marks,salonWide:true}:room==="londonCoffee"?{...marks,wide:true,walkingVisitor}:{...marks,walkingVisitor},1.3);
        }
      }
      finally { NarrativeMaterials.setAngle(angle); }
      const data=island.data;
      const floorY=Number.isFinite(floor)?floor:-1;
      let range=0;
      if(mesh.blocks)StudioWorld.appendStation(mesh,island,x,z,scale,floorY);
      else for(let i=0;i<data.length;i+=18){
        // Walls and the original display platform live in the room builder.
        const indexes=[i,i+6,i+12];
        const xs=indexes.map(j=>data[j]),zs=indexes.map(j=>data[j+2]);
        if(Math.max(...xs)-Math.min(...xs)>5.7 || Math.max(...zs)-Math.min(...zs)>5.7)continue;
        if(indexes.every(j=>Math.abs(data[j])>4.7 || Math.abs(data[j+2])>4.2))continue;
        if(indexes.every(j=>data[j+1]<=floorY+.004))continue;
        const from=mesh.data.length/6;
        while(range<island.actorRanges.length&&i/6>=island.actorRanges[range][1])range++;
        for(const j of indexes)mesh.data.push(x+scale*data[j],.022+scale*(data[j+1]-floorY),z+scale*data[j+2],data[j+3],data[j+4],data[j+5]);
        if(range<island.actorRanges.length&&i/6>=island.actorRanges[range][0])mesh.markActor(from);
      }
      for(const p of NarrativeTable.roster(island))
        people.push({id:p.id,x:x+p.x*scale,z:z+p.z*scale,yaw:p.yaw,seated:p.seated,baked:true});
      if(halfX)obstacle=[x-halfX,x+halfX,z-halfZ,z+halfZ];
    }
    for(const [id,x,z,yaw] of bystanders[room]||[]){
      if(people.some(p=>p.id===id||Math.hypot(p.x-x,p.z-z)<.68))continue;
      const p={id,x,z,yaw,baked:true};people.push(p);
      Field3DCast.figure(mesh,{...p,room,detail:"walk",y:StudioWalker.groundHeight(room,x,z),gaze:[12,1.21,7],time:1.3});
    }
    return {people,obstacle};
  }
  // Shortest walkable route over the room's floor. Only runs when a visitor
  // taps a destination. This also routes both ways over the narrow tea bridge.
  function route(start,end,allowed){
    const step=.32,nx=64,nz=26,point=n=>[2+(n%nx)*step,4+Math.floor(n/nx)*step];
    const cell=(x,z)=>Math.max(0,Math.min(nx-1,Math.round((x-2)/step)))+nx*Math.max(0,Math.min(nz-1,Math.round((z-4)/step)));
    const first=cell(...start),q=[first],prev=new Int16Array(nx*nz).fill(-1);
    prev[first]=first;let best=first,closest=Infinity;
    for(let i=0;i<q.length;i++){
      const u=q[i],[x,z]=point(u),d=(x-end[0])**2+(z-end[1])**2;
      if(d<closest){closest=d;best=u;if(d<step*step*.12)break;}
      for(const [dx,dz] of [[1,0],[-1,0],[0,1],[0,-1],[1,1],[1,-1],[-1,1],[-1,-1]]){
        const xx=u%nx+dx,zz=Math.floor(u/nx)+dz,v=xx+zz*nx;
        if(xx<0||xx>=nx||zz<0||zz>=nz||prev[v]!==-1)continue;
        if(!allowed(x+dx*step,z+dz*step)||(dx&&dz&&(!allowed(x+dx*step,z)||!allowed(x,z+dz*step))))continue;
        prev[v]=u;q.push(v);
      }
    }
    const path=[];
    for(let n=best;n!==first;n=prev[n])path.push(point(n));
    path.reverse();
    if(allowed(...end)&&Math.hypot(...point(best).map((v,i)=>v-end[i]))<.49)path.push(end);
    return path;
  }
  return {arrange,route};
})();
