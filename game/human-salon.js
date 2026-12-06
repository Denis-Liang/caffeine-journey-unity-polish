"use strict";

// The two paintings and their different motifs are original line and wash studies.
// Each stroke is paper-space geometry, so the desk sheet can become the same object in the cabinet.
const HumanSalon = (() => {
  const host="Host of the gathering|茶会主人", painter="Companion at the inkstone|砚边的画友", self="My notebook|我的手记";
  const act=(id,label,to,set,add)=>({id,label,to,...(set?{set}:{}),...(add?{add}:{})});
  const beat=(shot,speaker,line,prop,actions)=>({room:"salon",shot,speaker,line,prop,actions});
  const scenes={
    salonArrival:beat("wide",host,"Come through the garden gate. We have left a tea bowl for you. My friend has brought a brush, but her paper is still rolled up.|穿过园门进来吧。给你留了一盏茶。画友带了笔，纸还卷着。","Jiangnan · a Ming literati tea gathering, imagined for this game|江南 · 明代文人茶会，教学重构",[act("salonApproach","Join the host at the tea stand|走到茶摊旁见主人","salonCup")]),
    salonCup:beat("salon",host,"Take this little porcelain bowl. The writing table stands across the path, beside the kettle. Carry it level and we can make room for the paper.|请端起这只小瓷盏。小路那边，水壶旁就是书案。端稳慢走，到案边再腾地方铺纸。","The bowl is on the serving stand|茶盏还在茶托上",[act("salonLift","Lift the porcelain bowl|托起瓷盏","salonHeld",{salonCupLifted:true})]),
    salonHeld:beat("salon",self,"I feel the foot of the bowl against my palm. The cup leaves a pale ring on its saucer. I can see the dark writing felt beyond the path.|掌心抵着圈足，茶盏离了碟，碟上露出一道圆印。隔着小路，我看见书案上的深色画毡。","Bowl in hand · the writing table is across the path|茶盏在手 · 对面是书案",[act("salonWalk","Carry the tea along the path|端着茶走向书案","salonCarryWalk",{salonCupCarried:true})]),
    salonCarryWalk:beat("wide",painter,"Here, by the roll of paper. Bring the tea to the near side of the writing table.|到画卷这边来。把茶端到书案靠你的一边。","Walk with WASD or tap the writing table|用方向键或 WASD 行走，也可以点书案",[act("salonReachDesk","Walk to the writing table with the cup|端茶走到书案边","salonDesk",{salonAtDesk:true})]),
    salonDesk:beat("salon",painter,"Set your bowl in the little wooden tray. The kettle stands behind it. I have kept the middle of the table clear so a sheet can open there.|把茶盏放进小木托。水壶在后头，我把案中央空出来，好摊一张纸。","The bowl is still in your hand|茶盏仍在手中",[act("salonSetCup","Set the bowl in the tray|把茶盏放上案头木托","salonPaper",{salonCupSet:true})]),
    salonPaper:beat("salon",painter,"My hands are near the inkstone. Would you take that scroll? Its loose edge is curled in front of the felt.|我手边是砚。劳你取一下那卷纸。松开的一角就在画毡前面。","Pick up the curled edge of the paper|从卷起的纸角拿起画纸",[act("salonTakePaper","Take the drawing paper|拿起画纸","salonSheetHeld",{salonPaperTaken:true})]),
    salonSheetHeld:beat("salon",self,"The paper bows between my hands. I can lay the far edge on the felt first, then ease the curl out toward me.|纸托在两手间，微微弯着。先让远边落在毡上，再把卷起的一侧朝我摊开。","The dark felt is ready for the sheet|把手中的纸铺到深色画毡上",[act("salonLayPaper","Lay the paper on the felt|把画纸摊在毡上","salonCompose",{salonPaperLaid:true})]),
    salonCompose:beat("salon",painter,"What should the next guest see? Follow the kettle back to the spring, or begin with the bowls passed between friends. Touch the kettle or the pair of bowls to choose what we draw.|想让后来的人先看见什么？可以循着水壶画山泉，也可以从两盏茶画起，记下席间的人。点水壶或那对茶盏，我们就从那里落笔。","Choose the spring kettle or the two cups|在煮泉的水壶与成对的杯盏之间选一处落笔",[
      act("salonSpring","Draw tea by the mountain spring|画一张山泉煮茶图","salonMade",{salonSketch:"spring"},"salonDraft"),
      act("salonFriends","Draw the friends sharing tea|画一张以茶会友图","salonMade",{salonSketch:"friends"},"salonDraft")]),
    salonMade:beat("salon",painter,m=>m.salonSketch==="spring"?"You left the waterfall white. The stove is just a speck beneath the pine. Someone looking at this sheet will first ask where the water came from.|你把瀑布留白，松树下的炉子只有一点。后来的人看这张画，会先问水是从哪里来的。":"You brought the guests close together. I can follow the raised cup across the empty space between their hands. Someone will ask who offered tea to whom.|你把人画得很近。顺着举起的杯，可以看到两双手之间的空处。后来的人会问，是谁给谁递了茶。",m=>m.salonSketch==="spring"?"Your study · Tea by the Spring|你的画稿 · 山泉煮茶":"Your study · Tea between Friends|你的画稿 · 以茶会友",[
      act("salonCarry","Keep the drawing and visit the Kyoto tea seller|收起画稿，去京都茶摊看看","kyotoArrival",{salonKept:true,tea:"kyoto"}),
      act("salonReframe","Try the other composition on fresh paper|换张纸，试另一种构图","salonCompose")])
  };
  const motions=new Set(["salonHeld","salonPaper","salonSheetHeld","salonCompose","salonMade"]);
  function motion(from,to){return typeof from==="string" && from!==to && motions.has(to) && from.startsWith("salon");}

  const ink="#393d32", grey="#727765", moss="#687551", brown="#8c6747", blue="#667b7a", rust="#a35a46";
  const paperTone="#e9dcb9", artwork=new Map();
  const area=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function curve(points,sub=4){
    const list=[];
    for(let i=0;i<points.length-1;i++){
      const a=points[Math.max(0,i-1)],b=points[i],c=points[i+1],d=points[Math.min(i+2,points.length-1)];
      for(let j=0;j<sub;j++){
        const t=j/sub,t2=t*t,t3=t*t*t;
        list.push(b.map((v,k)=>.5*(2*v+(-a[k]+c[k])*t+(2*a[k]-5*v+4*c[k]-d[k])*t2+(-a[k]+3*v-3*c[k]+d[k])*t3)));
      }
    }
    return [...list,points.at(-1)];
  }
  function makePlate(name){
    const parts=[];let layer=[],mark=0;
    function tri(a,b,c,col){layer.push([a,b,c,col,mark]);}
    function commit(){if(layer.length){parts.push(layer);layer=[];mark=0;}}
    function polygon(vertices,col){
      mark++;
      const points=vertices.map(p=>p.slice());
      if(points.reduce((n,p,i)=>n+p[0]*points[(i+1)%points.length][1]-points[(i+1)%points.length][0]*p[1],0)<0)points.reverse();
      let remaining=points.map((_,i)=>i);
      while(remaining.length>2){
        let clipped=false;
        for(let i=0;i<remaining.length;i++){
          const ia=remaining[(i+remaining.length-1)%remaining.length],ib=remaining[i],ic=remaining[(i+1)%remaining.length];
          const a=points[ia],b=points[ib],c=points[ic]; if(area(a,b,c)<1e-8)continue;
          if(remaining.some(k=>![ia,ib,ic].includes(k)&&area(a,b,points[k])>1e-8&&area(b,c,points[k])>1e-8&&area(c,a,points[k])>1e-8))continue;
          tri(a,b,c,col); remaining.splice(i,1);clipped=true;break;
        }
        if(!clipped)break;
      }
    }
    function stroke(path,width,col,smooth=true){
      mark++;
      const pts=path.length===2?[path[0],path[0].map((v,i)=>(v+path[1][i])/2),path[1]]:smooth?curve(path):path;const n=pts.length;
      let previous;
      for(let i=0;i<n;i++){
        const a=pts[Math.max(0,i-1)],b=pts[Math.min(n-1,i+1)],dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy)||1,t=i/(n-1);
        const w=width*(.21+.79*Math.pow(Math.sin(Math.PI*t),.48))*(1+.13*Math.sin(i*1.7));
        const p=pts[i],pair=[[p[0]-dy/length*w,p[1]+dx/length*w],[p[0]+dy/length*w,p[1]-dx/length*w]];
        if(previous){tri(previous[0],previous[1],pair[1],col);tri(previous[0],pair[1],pair[0],col);} previous=pair;
      }
    }
    function oval(x,y,rx,ry,col){
      mark++;
      const n=16;for(let i=0;i<n;i++){const a=i*2*Math.PI/n,b=(i+1)*2*Math.PI/n;tri([x,y],[x+rx*Math.cos(a),y+ry*Math.sin(a)],[x+rx*Math.cos(b),y+ry*Math.sin(b)],col);}
    }
    const hash=n=>{const v=Math.sin(n*127.1+4.11)*19977.243;return v-Math.floor(v);};
    const grass=(x,y,h,col)=>{for(let i=0;i<5;i++){const u=i-2;stroke([[x,y],[x+u*h*.21,y-h*.69],[x+u*h*.49,y-h*(.70+.23*Math.cos(u))]],.0018,col);}};
    function figure(x,y,s,tint,turn,gesture){
      const P=(a,b)=>[x+a*s*turn,y+b*s],shape=(v,c)=>polygon(v.map(p=>P(...p)),c),line=(v,w,c=ink)=>stroke(v.map(p=>P(...p)),w*s,c);
      shape([[-.14,-.11],[-.24,.01],[-.33,.42],[-.43,.65],[-.12,.71],[.28,.60],[.35,.36],[.18,.10],[.11,-.10]],tint);
      shape([[-.33,.42],[-.43,.65],[-.12,.71],[.28,.60],[.33,.46],[.06,.49]],grey);
      line([[-.14,-.10],[-.20,.05],[-.29,.39],[-.422,.65],[-.12,.69],[.28,.60]],.013);
      line([[.08,-.11],[-.004,.065],[-.107,.18],[-.014,.30]],.011);
      line([[.02,.20],[.15,.34],[.29,.39]],.009);line([[-.09,.38],[-.22,.52],[-.34,.61]],.007);
      oval(x,y-.275*s,.097*s,.154*s,"#c6ab84");
      shape([[-.11,-.29],[-.116,-.42],[-.08,-.48],[.042,-.48],[.12,-.4],[.084,-.32],[.02,-.37]],ink);
      line([[.07,-.35],[.097,-.30],[.146,-.263],[.096,-.246],[.075,-.18],[.043,-.152]],.009);
      line([[.032,-.305],[.075,-.32]],.006);
      const end=gesture?[.40,.025]:[.29,.35];
      shape([[.09,-.079],[.18,-.008],[end[0]-.04,end[1]-.067],[end[0]+.014,end[1]+.045],[.13,.24],[-.025,.145]],tint);
      line([[.13,-.05],[.20,.005],[end[0],end[1]-.046]],.012);line([[end[0]+.012,end[1]+.045],[.13,.24],[-.025,.145]],.011);
      oval(...P(end[0]+.032,end[1]),.043*s,.025*s,"#be9974");
      if(gesture){shape([[.405,-.018],[.488,-.018],[.47,.032],[.422,.032]],paperTone);line([[.402,-.016],[.449,-.006],[.49,-.018]],.008);}
    }
    if(name==="spring"){
      polygon([[.07,.47],[.16,.40],[.21,.29],[.27,.34],[.34,.22],[.43,.35],[.53,.24],[.61,.29],[.68,.18],[.76,.27],[.91,.16],[.94,.52]],"#c5c7ae");
      polygon([[.055,.56],[.15,.45],[.23,.43],[.33,.35],[.41,.48],[.50,.42],[.57,.32],[.65,.43],[.79,.37],[.94,.40],[.94,.56]],"#aeb7a0");commit();
      polygon([[.42,.73],[.46,.57],[.52,.53],[.55,.38],[.61,.29],[.63,.17],[.67,.105],[.74,.15],[.769,.255],[.739,.37],[.692,.44],[.664,.56],[.60,.66],[.54,.73]],"#858f75");
      polygon([[.57,.66],[.641,.55],[.673,.433],[.724,.37],[.747,.25],[.79,.223],[.84,.29],[.856,.43],[.916,.47],[.944,.62],[.93,.79],[.77,.75],[.64,.74]],"#a3a486");
      for(const p of [[[.425,.737],[.467,.572],[.518,.533],[.558,.38],[.61,.29],[.628,.174],[.67,.102],[.736,.15]],[[.524,.65],[.582,.55],[.616,.41],[.661,.35],[.69,.23]],[[.57,.65],[.637,.55],[.671,.431],[.723,.367],[.752,.243],[.79,.22],[.842,.29]],[[.80,.31],[.78,.46],[.828,.54],[.842,.68]]])stroke(p,.0045,grey);commit();
      polygon([[.749,.249],[.765,.253],[.751,.37],[.719,.452],[.705,.53],[.686,.594],[.673,.67],[.653,.697],[.637,.68],[.662,.60],[.676,.52],[.694,.438],[.731,.368]],"#f2e7cb");
      stroke([[.754,.273],[.741,.37],[.707,.454],[.681,.574],[.659,.676]],.002,"#a4b3a1");
      for(let i=0;i<38;i++){const row=i%13, column=Math.floor(i/13),x=.464+column*.045+row*.012,y=.662-row*.027+(hash(i)-.5)*.025;stroke([[x-.006,y+.024],[x+.006,y],[x+.012,y-.014]],.0016,grey);}
      for(let i=0;i<24;i++){const x=.758+hash(i+103)*.147,y=.47+hash(i+148)*.20;stroke([[x,y],[x+.011,y-.02],[x+.020,y-.025]],.0017,"#7f876a");}commit();
      polygon([[.07,.76],[.16,.72],[.24,.74],[.34,.69],[.43,.724],[.48,.797],[.59,.783],[.677,.727],[.79,.705],[.94,.754],[.94,.86],[.07,.86]],"#bdc5ac");
      for(let i=0;i<18;i++){const x=.32+hash(i+202)*.52,y=.731+hash(i+212)*.091;stroke([[x,y],[x+.024,y-.005],[Math.min(.935,x+.065),y+.001]],.0018,blue);}
      polygon([[.055,.73],[.14,.635],[.247,.65],[.34,.733],[.40,.766],[.355,.80],[.25,.796],[.164,.837],[.055,.875]],"#959e7c");
      stroke([[.052,.737],[.141,.638],[.249,.649],[.34,.736],[.402,.767],[.353,.80],[.255,.791],[.165,.838]],.005,grey);commit();
      // A wind-bent pine overhangs the tiny kettle at the water's edge.
      const limbs=[[[.115,.743],[.16,.665],[.171,.543],[.133,.453],[.138,.33]],[[.16,.635],[.201,.532],[.288,.478]],[[.163,.527],[.213,.452],[.26,.392]],[[.144,.462],[.105,.399],[.073,.395]],[[.143,.397],[.19,.331],[.215,.313]]];
      limbs.forEach((p,i)=>stroke(p,i?.0055:.011,brown));
      for(const [x,y,scale] of [[.136,.318,.093],[.09,.39,.065],[.21,.323,.064],[.252,.392,.076],[.288,.47,.079],[.2,.456,.065]]){for(let j=0;j<50;j++){const t=j/49,a=Math.PI*t,r=scale*(.4+.6*hash(j+911));stroke([[x+(t-.5)*scale*.82,y+.014],[x+(t-.5)*scale*1.47+.33*r*Math.cos(a),y-.44*r*Math.sin(a)]],.002,moss);}}commit();
      polygon([[.234,.662],[.272,.658],[.274,.728],[.232,.728]],"#987458");oval(.254,.650,.035,.021,ink);oval(.254,.638,.024,.011,grey);stroke([[.226,.648],[.226,.616],[.239,.604],[.263,.606],[.279,.631]],.0035,ink);
      grass(.122,.79,.08,moss);grass(.39,.765,.046,moss);figure(.317,.687,.087,blue,-1,false);commit();
    }else if(name==="friends"){
      polygon([[.066,.68],[.26,.610],[.38,.634],[.55,.615],[.75,.666],[.927,.716],[.907,.792],[.72,.835],[.35,.814],[.09,.766]],"#c9bd9d");
      stroke([[.10,.713],[.20,.681],[.31,.666]],.003,grey);stroke([[.775,.788],[.844,.77],[.892,.765]],.0028,grey);commit();
      // A hanging bamboo screen and reeds enclose one end of the gathering.
      for(const [x,y,lean] of [[.85,.57,.035],[.893,.64,-.019],[.904,.49,.032]]){stroke([[x,y],[x+lean*.6,y-.21],[x+lean,y-.36]],.0046,moss);for(let n=1;n<6;n++){const t=n/6,xx=x+lean*t,yy=y-.33*t,side=n%2?1:-1;stroke([[xx,yy],[xx+side*.023,yy-.02],[xx+side*.041,yy-.025]],.0025,moss);polygon([[xx+side*.012,yy-.014],[xx+side*.032,yy-.052],[xx+side*.049,yy-.063],[xx+side*.030,yy-.030]],"#7c886c");}}
      figure(.54,.316,.266,"#887b62",-1,true);figure(.777,.440,.265,"#83908a",-1,false);commit();
      polygon([[.306,.555],[.527,.493],[.701,.547],[.684,.587],[.465,.655],[.297,.598]],"#9b8563");
      stroke([[.302,.556],[.522,.495],[.699,.547],[.465,.617],[.302,.565]],.006,brown,false);
      for(const [x,y] of [[.333,.601],[.465,.646],[.663,.596]])stroke([[x,y],[x-.006,y+.112],[x-.018,y+.125]],.008,brown);
      for(const [x,y] of [[.413,.56],[.579,.541],[.519,.584]]){polygon([[x-.022,y],[x+.022,y],[x+.011,y+.025],[x-.012,y+.026]],"#e3dcc0");stroke([[x-.020,y],[x,y+.005],[x+.022,y]],.0036,ink);}commit();
      figure(.244,.492,.35,"#6d8385",1,true);figure(.66,.662,.292,"#ad7961",-1,true);
      stroke([[.12,.781],[.21,.811],[.297,.799]],.0035,moss);grass(.876,.76,.071,moss);commit();
    }
    if(name){
      // A studio seal marks a completed game drawing. Its cut lines are original.
      polygon([[.871,.844],[.905,.842],[.906,.896],[.869,.898]],rust);
      stroke([[.876,.85],[.878,.884],[.886,.884],[.885,.852]],.0019,paperTone,false);
      stroke([[.895,.848],[.895,.889],[.901,.882]],.0017,paperTone,false);commit();
    }
    return parts;
  }
  function art(mesh,variant,{at=[0,0,0],width=1,height=.61,tilt=0,yaw=0,progress=1,bend=0}={}){
    const name=["spring","friends"].includes(variant)?variant:"";
    if(!artwork.has(name))artwork.set(name,makePlate(name));
    const parts=artwork.get(name),st=Math.sin(tilt),ct=Math.cos(tilt),sy=Math.sin(yaw),cy=Math.cos(yaw);
    const surface=(u,v,lift)=>{
      const x=(u-.5)*width,y=(.5-v)*height,d=lift+bend*(Math.pow(Math.abs(2*u-1),3)+.18*Math.sin(v*Math.PI));
      return [at[0]+x*cy-y*st*sy+d*ct*sy,at[1]+y*ct+d*st,at[2]-x*sy-y*st*cy+d*ct*cy];
    };
    const rgb=Expedition3D.rgb;
    function triangle(a,b,c,color,depth){const shade=rgb(color);for(const p of [a,b,c])mesh.data.push(...surface(p[0],p[1],depth),...shade);}
    const columns=bend?14:1,rows=bend?3:1;
    for(let i=0;i<columns;i++)for(let j=0;j<rows;j++){
      const a=[i/columns,j/rows],b=[i/columns,(j+1)/rows],c=[(i+1)/columns,(j+1)/rows],d=[(i+1)/columns,j/rows];
      triangle(a,b,c,paperTone,0);triangle(a,c,d,paperTone,0);
    }
    // Thin warm paper edges follow the same bend as the face.
    for(let j=0;j<12;j++){const u=j/12,v=(j+1)/12;
      for(const edge of [0,1]){const col=rgb(edge?"#b4a381":"#d4c7ab");const a=surface(u,edge,0),b=surface(v,edge,0),c=surface(v,edge,-.005),d=surface(u,edge,-.005);for(const p of [a,b,c,a,c,d])mesh.data.push(...p,...col);}}
    const total=Math.ceil(parts.length*Math.max(0,Math.min(1,progress)));
    for(let j=0;j<total;j++){
      const layer=parts[j],lastMark=layer.at(-1)[4];
      for(const [a,b,c,color,mark] of layer)triangle(a,b,c,color,.00075+.00062*j+.00038*mark/lastMark);
    }
  }

  const blend=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*t);
  const smooth=(x,a,b)=>{const u=Math.min(1,Math.max(0,(x-a)/(b-a)));return u*u*(3-2*u);};
  const turn=(x,z,yaw)=>[Math.cos(yaw)*x+Math.sin(yaw)*z,-Math.sin(yaw)*x+Math.cos(yaw)*z];
  const tableFinish="#927554", joinery="#665643";
  function bench(b,x,y,z,w,d,h,wood=tableFinish){
    b.box(x,y+h-.034,z,w,.068,d,wood);
    for(const a of [-1,1]){
      b.box(x,y+h-.114,z+a*(d/2-.064),w-.04,.125,.041,joinery);
      b.box(x+a*(w/2-.064),y+h-.114,z,.041,.125,d-.06,joinery);
      for(const e of [-1,1])b.box(x+a*(w/2-.082),y+(h-.1)/2,z+e*(d/2-.072),.071,h-.1,.071,joinery);
    }
  }
  function furniture(b){
    const floor=-.754;
    b.box(0,floor-.05,0,8,.1,5,"#aa9e85");
    for(let i=-4;i<6;i++)b.box(i*.51,floor+.002,.54,.012,.004,3.80,"#938977");
    for(let j=-3;j<6;j++)b.box(0,floor+.003,j*.46,7,.004,.009,"#948978");
    const cx=-.61,cy=.91,r=.68,back=-1.58;
    // The pavilion wall is built around an open circular window.
    for(let i=0;i<80;i++){
      const pair=[i,i+1].map(k=>{const a=k*Math.PI*2/80,dx=Math.cos(a),dy=Math.sin(a);
        const lx=(dx>0?3.65-cx:-3.65-cx)/(dx||.00001),ly=(dy>0?2.05-cy:floor-cy)/(dy||.00001),reach=Math.min(lx,ly);
        return [[cx+r*dx,cy+r*dy,back],[cx+reach*dx,cy+reach*dy,back]];});
      const [[a,c],[d,e]]=pair;b.tri(a,c,e,"#d7cfb6");b.tri(a,e,d,"#d7cfb6");
      b.beam(a,d,.032,"#8e7964",7);
    }
    // Distant crags are real silhouettes behind the opening, with a forked willow in front.
    for(let j=0;j<3;j++){
      const ridge=[[-3,.38],[-2.4,.48],[-1.95,.81],[-1.51,.62],[-1.13,.92],[-.82,.74],[-.56,1.04],[-.35,.77],[-.14,.79],[.24,.56],[.68,.68],[1.21,.38]];
      const tint=["#aebba7","#96a790","#819680"][j],zz=back-.80+j*.18;
      for(let i=1;i<ridge.length;i++){const [x,y]=ridge[i-1],[u,v]=ridge[i];const sx=x+j*.20,ux=u+j*.20,hy=y-j*.19,hv=v-j*.19;
        b.tri([sx,hy,zz],[ux,hv,zz],[ux,-.01,zz],tint);b.tri([sx,hy,zz],[ux,-.01,zz],[sx,-.01,zz],tint);}
    }
    const wood="#74644e";for(const [a,c,w] of [[[-1.37,-.05,-1.77],[-1.12,.83,-1.75],.062],[[-1.12,.83,-1.75],[-1.31,1.54,-1.70],.046],[[-1.14,.79,-1.74],[-.83,1.19,-1.70],.039],[[-.83,1.19,-1.7],[-.54,1.43,-1.68],.022]])b.beam(a,c,w,wood,8);
    for(let i=0;i<14;i++){const x=-1.23+i*.041,top=1.35+.12*Math.sin(i/3);b.beam([x,top,-1.68],[x+.06,top-.29-(i%3)*.055,-1.65],.009,"#89966f",5);}
    for(const x of [-2.07,.52,2.39])b.box(x,.61,back+.048,.099,2.72,.115,joinery);
    for(const y of [-.10,1.90])b.box(0,y,back+.075,7,.092,.132,joinery);
    b.box(1.36,.84,back+.070,1.32,1.52,.033,"#c5bba0");
    for(let i=0;i<7;i++)b.box(.72+i*.207,.85,back+.115,.023,1.47,.044,joinery);
    for(const y of [.15,.39,1.11,1.43,1.56])b.box(1.34,y,back+.119,1.28,.026,.044,joinery);
    for(const x of [-2.64,2.59])b.box(x,.67,.66,.13,2.83,.13,"#79604b");
    b.box(0,2.00,.63,5.40,.124,.16,"#785d48");b.box(0,1.90,-1.28,5.52,.12,.17,"#866a50");
    bench(b,.39,floor,-.13,2.53,1.02,.755);
    bench(b,-1.51,floor,.15,.77,.53,.756,"#9a8362");
    bench(b,.63,floor,.91,.46,.35,.45,"#9c8260");
    b.box(.30,.009,-.038,1.39,.010,.824,"#47574e");
    for(const x of [-.356,.953])b.box(x,.016,-.040,.015,.004,.805,"#738074");
    // A small, open bamboo-footed tea tray and a second one by the entrance.
    for(const [x,z] of [[.98,.29],[-1.46,.29]]){
      b.cone(x,.019,z,.14,.171,.032,"#a38a67",32);b.cone(x,.035,z,.150,.152,.012,"#7d634c",32);
      for(const dx of [-.08,.08])b.box(x+dx,.038,z,.024,.016,.155,"#b59c74");
    }
    AtelierObjects.teapot(b,{kind:"sencha",x:-.57,y:.006,z:-.258,radius:.216,height:.396,yaw:-.65});
    for(const [x,z] of [[1.17,-.17],[1.42,-.33]]){
      AtelierObjects.teacup(b,{x,y:.016,z,radius:.078,height:.065,kind:"porcelain",liquid:.42});
      b.cone(x,.006,z,.099,.110,.015,"#a59271",28);
    }
    b.box(.442,.038,-.433,.34,.055,.163,"#53615a");b.box(.442,.069,-.433,.26,.014,.101,"#35403d");
    b.cone(.443,.077,-.434,.052,.053,.006,"#202e2c",23);
    b.box(.145,.028,-.424,.159,.043,.080,"#967650");
    for(const xx of [.11,.16,.21])b.ball(xx,.055,-.425,.016,.022,.035,"#b1976e",1);
  }
  function porcelain(mesh,at){AtelierObjects.teacup(mesh,{x:at[0],y:at[1],z:at[2],radius:.094,height:.084,kind:"porcelain",liquid:.69,line:"#83968b"});}
  function carryPose(x,y,z,yaw,stride=0,time=0){
    const offset=turn(.087,.265,yaw),forward=turn(.12,.99,yaw);
    const center=[x+offset[0],y+.976+.010*Math.abs(stride),z+offset[1]];
    return {id:"traveller",room:"salon",x,y,z,yaw,scale:1.04,coat:"#74827c",skin:"#b78d70",stride,time,lean:.07,gaze:[x+forward[0],y+1.18,z+forward[1]],
      reach:[{side:"left",point:center,grip:"underCup",aim:[forward[0],.03,forward[1]],palm:[0,1,0],closure:.95}]};
  }
  function walkActor(mesh,{x,y=.025,z,yaw=0,stride=0,time=0,walkFeet,footYaw,footPitch}){
    const actor={...carryPose(x,y,z,yaw,stride,time),walkFeet,footYaw,footPitch};
    const p=Field3DCast.landmarks(actor).pads.left.palm;
    const start=mesh.vertexCount;Field3DCast.figure(mesh,actor);mesh.markActor(start);porcelain(mesh,[p[0],p[1]+.007,p[2]]);
  }
  function hitDesk(stage,nx,ny){
    if(!stage.cam)return false;
    const corners=[[10.9,.78,6.2],[13.35,.78,6.2],[13.35,.78,7.31],[10.9,.78,7.31]].map(p=>stage.projectPoint(...p));
    const xs=corners.map(p=>p.x),ys=corners.map(p=>p.y);
    return nx>=Math.min(...xs)-.025&&nx<=Math.max(...xs)+.025&&ny>=Math.min(...ys)-.045&&ny<=Math.max(...ys)+.060;
  }
  function reachDesk(stage,done){stage.moveTo(13.10,7.53,done);}
  function view(m){
    if(["salonCup","salonHeld"].includes(m.beat))return {eye:[-2.56,1.04,1.93],target:[-1.40,.27,.22],fov:39};
    if(m.beat==="salonMade")return {eye:[-.40,1.06,2.21],target:[.28,.34,-.015],fov:37};
    return {eye:[-.42,1.54,2.47],target:[.43,.135,-.084],fov:40};
  }
  function render(mesh,m,time,kit){
    const {place,model,actor}=kit, at=m.beat||"salonArrival", q=m.workPhase??1;
    place(mesh,model("Jiangnan salon working pavilion",furniture),0,0,0);
    const wide=!!m.salonWide||at==="salonCarryWalk"||at==="salonArrival";
    const stand=[-1.46,.046,.29], tray=[.98,.046,.29], lift=[-1.73,.285,.73], beside=[1.085,.273,.539];
    const sourceSide=["salonArrival","salonCup","salonHeld"].includes(at);
    const scan=["salonSheetHeld","salonCompose","salonMade"].includes(at);
    const serving=at==="salonHeld", setting=at==="salonPaper",taken=at==="salonSheetHeld",unfurl=at==="salonCompose",painting=at==="salonMade";
    const cup=serving?blend(stand,lift,smooth(q,.31,.85)):setting?blend(beside,tray,smooth(q,.08,.35)):sourceSide?stand:at==="salonDesk"?beside:tray;
    if(serving)cup[1]+=.026*Math.sin(Math.PI*smooth(q,.31,.85));
    const sheetStart=[.70,.063,.224],sheetHeld=[.52,.350,.48],flat=[.26,.024,-.025];
    const take=taken?smooth(q,.26,.86):0,lay=unfurl?smooth(q,.1,.75):0,raise=painting?smooth(q,.71,.98):0;
    let paper=sheetStart.slice(), tilt=1.32, width=.52,height=.38,bend=.080;
    if(taken){paper=blend(sheetStart,sheetHeld,take);tilt=1.32-.63*take;width=.52+.24*take;height=.38+.14*take;bend=.08-.034*take;}
    else if(unfurl){paper=blend(sheetHeld,flat,lay);tilt=.69+(Math.PI/2-.69)*lay;width=.76+.45*lay;height=.52+.18*lay;bend=.046*(1-lay);}
    else if(painting){tilt=Math.PI/2-1.30*raise;width=1.21;height=.70;paper=[flat[0],flat[1]+.35*Math.cos(tilt),flat[2]+.35*(1-Math.sin(tilt))];bend=0;}
    // Walk around the front corner of the writing stool. The traveller starts
    // in the same clear aisle as their wide-view arrival, then backs onto the seat.
    const backed=serving?smooth(q,.46,.95):0;
    const across=setting?smooth(q,.47,.82):scan?1:0;
    const lowered=setting?smooth(q,.83,1):scan?1:0;
    const entry=u=>({x:-1.255-.225*u,z:.615+.435*u,yaw:-2.97});
    const toSeat=u=>({x:1.30-.67*u,z:.73-.106*Math.sin(Math.PI*u*.59),yaw:-2.55-.59*u});
    const gait=KyotoSteps.walk(sourceSide?entry:toSeat,sourceSide?backed:across,sourceSide?2:4,1.04,{floorOffset:0});
    if(lowered){
      const dz=(.91-toSeat(1).z)*lowered;
      gait.z+=dz;
      for(const foot of Object.values(gait.walkFeet)){
        foot[0]+=Math.sin(gait.yaw)*dz/1.04;
        foot[2]-=Math.cos(gait.yaw)*dz/1.04;
      }
    }
    const playerX=gait.x, playerZ=gait.z;
    const performer={...carryPose(playerX,-.754,playerZ,gait.yaw),...gait,
      seatBlend:lowered,seated:lowered===1,useExistingSeat:true};
    performer.gaze=scan?paper:cup;
    if(!wide){
      const paperReady=(side)=>{
        const sign=side==="right"?1:-1;
        return {side,point:[playerX+sign*.16,.18-.14*lowered,playerZ-.25-.06*lowered],
          grip:"pinch",closure:0,palm:[0,-.20,-1],aim:[sign*.12,-.20,-1]};
      };
      if(serving||setting||at==="salonDesk"||at==="salonCup"){
        const bow=serving?1-backed:setting?smooth(q,.015,.14)*(1-smooth(q,.36,.47)):at==="salonCup"?1:0;
        performer.lean=.07+.26*bow+.14*lowered;
        if(setting)performer.crouch=.32*smooth(q,.08,.29)*(1-smooth(q,.36,.47));
        const gain=at==="salonCup"?0:serving?smooth(q,0,.30):1;
        const loss=setting?smooth(q,.35,.46):0;
        const support=[cup[0]+.025,cup[1]-.002,cup[2]+.014];
        performer.reach=[{side:"left",point:support,grip:"underCup",aim:[.09,.015,-1],palm:[0,1,0],
          closure:gain*(1-loss),readyHand:paperReady("left"),engagement:gain*(1-loss)},paperReady("right")];
      }else if(scan){
        performer.lean=.21;
        // Both hands have reached the lower edge before the paper lifts;
        // they withdraw only after the sheet settles flat on the writing felt.
        const working=taken?smooth(q,0,.26):unfurl?1-smooth(q,.75,.98):smooth(q,.52,.69);
        performer.reach=["left","right"].map(side=>{
          const ready=paperReady(side),u=side==="right"?.80:.42,v=.97;
          const edge=(v-.5)*height,d=bend*(Math.abs(2*u-1)**3+.18*Math.sin(v*Math.PI));
          const touch=[paper[0]+(u-.5)*width,paper[1]-edge*Math.cos(tilt)+d*Math.sin(tilt),
            paper[2]+edge*Math.sin(tilt)+d*Math.cos(tilt)];
          return {...ready,point:blend(ready.point,touch,working),closure:working};
        });
      }
      actor(mesh,performer);
    }
    const host={id:"merchant",room:"salon",x:-1.63,y:-.754,z:-.40,yaw:.30,scale:1.07,coat:"#716e54",skin:"#bc9274",lean:.08,gaze:cup};
    actor(mesh,host);
    const brushBase=[.35,.117,-.442],brushStart=[.42,.105,-.39];
    const stroke=painting?smooth(q,.04,.66):0;
    const traces=m.salonSketch==="friends"?[[.04,.083,-.18],[.18,.087,-.24],[.51,.09,-.17],[.17,.095,-.07],[.07,.093,.10],[.50,.09,.07]]:
      [[.45,.095,-.22],[.51,.09,-.15],[.43,.09,-.08],[.34,.09,.02],[.09,.09,.08],[-.14,.09,.02]];
    const n=stroke*(traces.length-1),i=Math.min(traces.length-2,Math.floor(n));
    const gesture=painting?blend(brushStart,blend(traces[i],traces[i+1],n-i),smooth(q,0,.14)*(1-smooth(q,.65,.76))):brushBase;
    const artist={id:"poet",room:"salon",x:.15,y:-.754,z:-.84,yaw:.14,scale:1.09,seated:true,coat:"#5d7978",skin:"#b58d70",lean:.27,gaze:painting?paper:cup};
    const handAt=[gesture[0]+.020,gesture[1]+.13,gesture[2]-.033];
    artist.reach=[{side:"left",grip:"pinch",point:handAt,aim:[-.08,-.64,.77],palm:[-.61,-.54,.51]}];actor(mesh,artist);
    const grip=Field3DCast.landmarks(artist).fingertip.left;
    const end=painting?[gesture[0],gesture[1]-.065,gesture[2]]:[gesture[0]-.09,gesture[1]-.016,gesture[2]-.012];
    const top=grip.map((v,i)=>v+(v-end[i])*.57);
    mesh.beam(top,blend(end,top,.15),.009,"#9e784b",8);mesh.beam(blend(end,top,.16),blend(end,top,.067),.009,"#454a3d",9);mesh.beam(blend(end,top,.070),end,.005,"#303d35",7);
    if(at!=="salonCarryWalk")porcelain(mesh,cup);
    if(scan||!wide)art(mesh,painting?m.salonSketch:null,{at:paper,width,height,tilt,bend,progress:painting?smooth(q,.05,.66):0});
    else art(mesh,null,{at:sheetStart,width:.52,height:.38,tilt:1.32,bend:.08});
    return {salonApproach:[-1.63,.73,-.36],salonLift:[stand[0],stand[1]+.06,stand[2]],salonWalk:[lift[0],lift[1]+.045,lift[2]],salonSetCup:tray,
      salonTakePaper:[sheetStart[0]+.17,sheetStart[1]+.065,sheetStart[2]],salonLayPaper:flat,
      salonSpring:[-.57,.26,-.27],salonFriends:[1.25,.085,-.23],salonCarry:[paper[0],paper[1]+.03,paper[2]],salonReframe:[.43,.12,-.435]};
  }
  return {scenes,art,motion,render,walkActor,hitDesk,reachDesk,view};
})();
