"use strict";

/* Hand-dressed sets shared by the encounter table and the walkable rooms.
   All objects, including the outdoor views beyond the sashes, participate
   in the scene's depth test and move with its perspective camera. */
const NarrativeMaterials = (() => {
  const tau = 2 * Math.PI, { rgb, Mesh } = Expedition3D;
  const cache = new Map();
  let openBack = false;
  const isRear = angle => Math.cos(Number(angle) || 0) < -.32;
  function setAngle(angle) { openBack=isRear(angle);return openBack; }
  const mix = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);
  const rng = seed => () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  function vertex(m, pos, tint) { m.data.push(pos[0], pos[1], pos[2], tint[0], tint[1], tint[2]); }
  function patch(m, a, b, c, d) {
    for (const v of [a, b, c, a, c, d]) vertex(m, v[0], v[1]);
  }
  function surface(m, cols, rows, fn) {
    let previous;
    for (let j = 0; j <= rows; j++) {
      const current = Array.from({length:cols+1}, (_, i) => fn(i/cols,j/rows));
      if (j) for (let i=0;i<cols;i++) patch(m,previous[i],previous[i+1],current[i+1],current[i]);
      previous = current;
    }
  }
  function rect(m, a, b, c, d, tint) { m.tri(a,b,c,tint); m.tri(a,c,d,tint); }
  function curve(m, points, radius, tint, sides=5) {
    for (let i=1;i<points.length;i++) m.beam(points[i-1],points[i],radius,tint,sides);
  }
  function repeat(m, data, x=0,y=0,z=0, scale=1, yaw=0) {
    const c = scale*Math.cos(yaw), t=scale*Math.sin(yaw);
    for(let i=0;i<data.length;i+=6) m.data.push(x+c*data[i]+t*data[i+2],y+scale*data[i+1],
      z-t*data[i]+c*data[i+2],data[i+3],data[i+4],data[i+5]);
  }
  function item(key, build) {
    if(!cache.has(key)) {
      const m=new Mesh();build(m);
      const packed=m.pack();
      packed.staticScenery=true;
      cache.set(key,packed);
    }
    return cache.get(key);
  }
  // Controlled-width strips on the xy and xz planes preserve individual
  // brushstrokes, leaf veins and gold tooling even on the software renderer.
  function stroke(m, points, width, tint, horizontal=false) {
    const axes=horizontal?[0,2]:[0,1], rows=[];
    for(let i=0;i<points.length;i++){
      const p=points[i], a=points[Math.max(0,i-1)], b=points[Math.min(points.length-1,i+1)];
      const dx=b[axes[0]]-a[axes[0]],dy=b[axes[1]]-a[axes[1]], l=Math.hypot(dx,dy)||1;
      const w=typeof width==="number"?width:width(i/(points.length-1));
      const side=d=>{const q=p.slice();q[axes[0]]+=d*(-dy/l)*w*.5;q[axes[1]]+=d*dx/l*w*.5;return q;};
      rows.push([side(-1),side(1)]);
      if(i) rect(m,rows[i-1][0],rows[i][0],rows[i][1],rows[i-1][1],tint);
    }
  }
  function mould(m,x,y,z,w,h,size,tint) {
    const a=w/2,b=h/2;
    for(const [xx,yy,ww,hh] of [[x,y-b,w,size],[x,y+b,w,size],[x-a,y,size,h],[x+a,y,size,h]])
      m.box(xx,yy,z,ww,hh,size*.66,tint);
  }
  function frame(m,x,y,z,w,h,r=.09) {
    mould(m,x,y,z,w+r*1.6,h+r*1.6,r*.92,"#684b35");
    mould(m,x,y,z+.024,w+r*.99,h+r*.99,r*.72,"#ab7c45");
    mould(m,x,y,z+.041,w+r*.72,h+r*.72,r*.23,"#efd49a");
    mould(m,x,y,z+.029,w+r*.37,h+r*.37,r*.37,"#886a3b");
    mould(m,x,y,z+.047,w+r*.15,h+r*.15,r*.19,"#e0ba73");
  }
  // The sampled colour studies are cropped from the game's original art.
  // They are used as shallow, triangulated distant views or framed works.
  // No illustrated people stand in for the playable three-dimensional cast.
  const paintings = {
    "tea": [26, 15, "zKab5Lam1a2gwp2S16aU4KyZ06COqYqCjHx8cG11kHh3sYd+1Z2L4aCM5JyF45yG4pqC45d46Meb6cyg45x556OLonZmfl5OnXhn16aXcnBxgXd0d3Fzd3V7gnl8fHZ6dHN9Ymd0XmVxa3B6eHV/enF5kX+EnoqOq5KUxJyWxJiU0p2R47WP2K6O26ecq4N9VEM2cFdMa1ZMd2NYdHV5d3Z4a2tqcnJye3Z4c3J1cHJ7eHiCgX+IhIKNeXmEe3mEfnmCiH+Ij4eRkouXlIuXpZGYu5WUwZmfoYiRbV1cUUZCZ1tbal5VTUg/fXx7opiLenl/goGHjYmFcnByh4B/gn2AhYGEk42TlI6UmpObmZKcmZGan5CSkoSGnIqKnYyQn4uOp4qKgm9xZFpVWVFLMzMuS0g/XVRMgHpph4BneXd6s6aAgoKAa3B6dXV4gnt4gXl7g3yAmoyMrJiZr52ej4eLZWdqX15ha2VjcmtrgXZ6gXd7aGJgUE5GSUY8bmBaindug3BnmY9okIpouKdjmo5fdHJ9f3p9cXF5eXd9hIB2loyAi4CAg3l3dG9tXl9iYWNnZGVpbW1yf32DeniBe3mBUlJOS0c/XVNLrZeMpI+FfmtigHlMw7Fer50+Z2VkeXFvhn9zn5WJi4VUj4gln5M6i4ReY2drX2JnYmZsc3Bwf3t+gH2BbmhpW1VRYFdUW1JPaFlSoIqAfm1lTEI7aldMgHlOqZ01eXJHdnFngYRvi5OGqqF2gHkfgnxOZWdpZmdpaGlpcnFyhH99gXt5enVybGdkemtil4N5bF5XW0xDa1hOi3lsY1BDf21jiXZqhYBMe3U4Y2JPa3VSc39th4dng3s7eXVga213ZWdsdnR1hn99aWNebGFVfHRwa2JSiXprxK2gvKadeWlfZ1hNfm9kmoV5j3RjzLau0by2iYJFa2ZMaXNdbnlffH1djINdmZCGioSLkoeCm42LppiXfHNuVVFIU0w/dmZNUks5dmxlzbavfnFrjXhvp4uA1Lmvpo6Ek3luvKSUm4d2eXI9XF04c3hMhoVli4Jpo5aRZmNeeWxgrJqVpJKMo5SUioOCSUlERUM8ZlhMYVVMgnFgnot6eW1ZhHRdloBjl4Rhi3tZintafnBPfXBPWFY3gX9PpZx1dnVviYiNbGtmS0tFaF9VlYiEZ2FYiHlua2BaUE5HcGRVhHJYhXhWgXZRcmpLfXRVe3NVbmhNZGFHf3RVaWZMZ2RMa2dSkolnm5Rri4mEhoOEhoF6fHp3TExGVVNLd2pZWFNKZVpKh3hdgXhceXBVc2tRb2tQdm1QeG5QaGVNaGJNYllIV1hLbmBYeGdbYV5RYF9VhoFUdXVwko2Pa2lkXllMc2lZTEpAVVJGZ2FPcGlVgHlfcGxVaGRPYV1MXldHYl5NXllLXVlJZ2FOYVxMYFxKbGdNY15UcF9PgHVVjX5afHlpeHh6Z2FZa2JVTkxEU1FJaGRQhntclolld3BZc21VcGtVcGpWYGBPXl1MXVhKWlZIWFdIWFZHc2hVd29Wf3hbgXlednJWgHZQjH9W"],
    "canton": [47, 16, "p5SBrpmF3sm14s673cq4wqeNlXRVpIx1nIp31cKuybiliHdksJ+P2cW128a03cm43si14My8w7CX28ew6tTA5tG76tXC6tbC6dXC5M+73cez3Mey3si03caw2MOwzruuzLuuy7uvy7y0y722yLu2yLu2zsG6z8K6z8K6zL+5zsG508O6z76008K428vBvaiVv6yX49C/2MKrsJBwrohfnXhSnoRtp5SC0L6ry7qpjXpmsJ6M2saw5tO/5dPC3867xKiMoXpQtZh669bB6NS+5tK85M+75dC85s+54865486638u43caw5s2148y13ci02cS0zbywyrqwy7uxy7muzr6y1sW53su61cS31MO41cO51MW53cu/3cu+u6SMxbOgvqeQpoFdq4VctY1lpoFcln1ltJ+Mx7Wjzbunl4NtvKua18a08d3G3civr4xop35TqYFVpIFc59S+7dvH59S/4cy528a13cm24Mu54Mu548253ciz4cu328Ou18Gw2sW11MK10b6x2se53Mm52ce53Mu93cq518O01cO208Cz0cCy1sK018W5wKqWsJ2Lp4ZjtoxhuZNqso1nnntZl3thp5R/x7epz7+wkX5puqeV2ca0yrScqINcqH1RsIhct41ho31Vzrac7trE6NO86NTA5NC+5tO/48672MOw0Lus1MGy1sO2wLClyLar0sCz0L6w28e43sm54Mu63su60r+z08G00b+y0b+y0b2w0r+x1MG03Mq7r5uGiW9UqIRhs4xluZRruZNqnnxai2xPo5GAz8O408K0h3Fev6uW0sKznn5csIhatIxfsoxhsIhfp39Tya6R7tnD5tG56tbC6NTA5tG94Mu33sq4wbGkzr+x3cm5u6qcy7qr4M28zLut3cy838u63cm43sq42cW21MK11MGz1cGw1MCz08K10cC20cG3mXlalXhbp4Rhto9ntI1lsIpjpoJfj3FVq5eDybqs2MWzjnpovqybqpN7knNQuI5lt45juI9ks4xjontSsJJz7dvH5tK66NS/6dS+5c224cu34Mu5v6+hz7yn6NG8uamczLmo18Oztaec1MK12ce52Ma44My93sm54s686NTA6tS95tG+3cu+2cm+zsG7mnpdnntcp4ZjsoxjupBlu5Rps45ohmhOloJuzLuq1MOyf25dkXNXlXJQlHNUtItiupJmrYdfsYpfsIZauZh37NjD69bD5M+95tK/69fC4M+83s28xranzbuo5tTGu66iyLSh18SyvrCm4c275dC/5NHA28e55tTC5tLB4M7A2Mi73sy/48/A28rA08W+lXhco4FgqohmqYZit5BotY5mt5FqjGtNjXhnsaSdt6aZdl9IlHJTmXlam3tasIxkuI1is41lrIZfsIhctZZ17trG3cm52cm+28m/2se5zLyvy7yxqp+XtKWX3s29o5iOuaib0L+xnJCG1MOz5tG+4M26tJmSuZiP3su/3czA18jC1ca72ci+1MO71snCkHRZoIFgtZFuqYZktpBntpFruJFrmXpaj3topJOJr6CZemJMj25PmHlZpYJfrIpksYxmt49nu5ZxsItir5J339HG1ce85dTF1cW7xrmxwrewyL63uaujy7ms5NPExLOmz7+x0cG2s6SZ3Mu+5tXH3MvB28m8072w0sS7z8K918rD1MS62MvFxbKpyLmyjXJXoIFhtI9qp4ZotZNxs45qso1olHZYiHlsrZyOsJ+SeF9Ijm9OnXpYooBfp4Vhr4plqINfrIlopIBboohyuq6pvbKsw7awtKekq6Ges6eht6qjtqeewLKrua+ruaiewbGnr6Ketaeeu66mtaSWsKCVt6yox727wLWywLWyw7i0s6eirqOdtKSWoZKHg2pTiG9Xi3JakHhfkHheoIFlknpheWROh3VksKKZr56Qd19IimxPjXBSi3FWm35fnoBjo4VtmH5mjnFYlIN0uauisJ2Mq5uTrqOfrJ6WenVzamhnenJxhXpzinxykoR6intxkoFziYB4cmllgG9icWNckYiDsqmlq56XrJ+ZrpySw7CfmYyCs6KVqZWDbFlIhnhuh3x1jHxsal9Zem5okIN4i3hnfWxajHpphXRlZlVFfGtdfnBmh3typZePrqSdw7mzsqWeppiRwrewxLWqoJOIqpySz8K6yr2zr6Oegnp6jIaEhn59jIWCi4F7jIN+i4SBh354iIJ+f3l2jImGxrmxu66nv7Wwv7KtsJ2Mp5WDtqWVuaiarpmHf2xcg3dtjoJ5lYV6npGGs6GSrJeFjHRfhm9bcV9Rc2ZcbFtKrJyRv7SwwLWvrZ+Xuq6lqZ6Tyrmsm4Z1tqmeppeMrZ6TsqefxLew0sbAxbuzxbq0uK+ptrCr0sS9vK+nwrmzzcC4sqmgxLiu1ci/yb6208W83dDJ1Me9p5aJlYV5gHNsopmUzb+2zL+1gnFiX1JJWEk9cV9RdGNSd2ZXcF5NZVRGbVtKcV5MhnZofm1cno6Cq52UoJGDcV1Ng3FgaltNjXxufWVRd2RWgG9faFZHjIN+p52ZtKqkurOwubOwq6ShsKupw7q4t6+ruLGwua2os6umvLOvxby4x725v7Wwxry5xby5w7mzwravwbizxby5uqeasJyLemVVdGNSoIVsnH1hlnldgmlPf2VMiW1WeGJNc15KdmVUcWBPdGNUcWJVeWdUdWNSc2BPdWRWempckXxoc2NWYFNFf3JpvbWtyLuyy72y0cK208S5yLmvyb203M/GzcC3xrmw3MzAy7mr3c7Dz76ysKObzcC4yryzyL+6zMPAxru4ysC7j4d/gnFkgnFkYlRGcF9PdWJTc2FOZlZJdWBOemROiG9XblxKaFZJblpKWU1De2tei3psjXppinVhf2tbalxPgmtVd2JPZVhNbmZfwrSt18q/08W618i6vq2d3MvA39DC2cvA3s3ByrSioY9/1cS3zbml1L6sr52PZV1ZqZiJwbKn1snC0MXBy8K+0sbAurCrrqaep56V"],
    "nursery": [35, 14, "ubSx0MzM1dXUzMbGvLi2y8/Ux83Yz9LYz9PYyc7WxcrUxsvUyM3V0NTa09TY09PY0tXazM/UsLS1u8DJ1Nbbz8/SkpmVeYF5sra7sbW0foZ0dXtydn52maKnpqiZW189X2JRf4B3hoaDz9Ta3d7g2NjY3dza3Nrb4N3e2NnZx87Tz9LW393a2NbX1tXWzs/Po6ern6SnrK+ywMLEqaupdHpvp6uo1dLOtLSvgYaAb3d1i5GSoqife4N7aW9ib3ZnbHZ0cndjXGFCWl5NZ2thdXx5zc7NqbCxk5ufsrWsyMjD0s/M1dfY0tXYz9LX19jZ09LUoKKnh46Ui5OXmJ6hjJOYgomDdX51bXVofoR3e4N7mZ+efoV8aHNvdX51e4V8aHBoZGpmhYh1ZGxfYm5xanRvZnV2cnVvb3Nsh5SXf46Tfo6Ym6Oii5mZmKKiq7K0p6+0rrS3lp2ghIyVeoKMfYeTkJihmaCmjJeidH10cXhhWGBZY2tdcHpngYd9bXVqbXVvcXx1bHiAV2NkcnZwZG1rUmBiWGRmWmNeeIJ2f4BtdXRdjpyhiZieg5ailKOroqutmqeukJmZh5KOhJGUgIqHh46OgYmOgY2XipCPe35olp+WdH5+TllRWGFYZWxaaXNjdn51Y25td3t6a3Z2YW50dYKHhIqJcnlsbXdijJF0io9tfIdkkJFwjYttk6ClnKmtmaarfouMmaWnh5CNbXRfgIZxjZWNhI+Qj5ugmKKnlqChgIZzdXhgmJuJgYqEZmxbZGxiWWJaaHBsjpaWmp+VkpaPk5mUnaKXnJ+OlpeDmZxzoqN6mp11mp94kJhwkJJ1h4RpmqSio6efiZGMYXJ2d4aHdX5wZG1jZ29geYJ2lqOli5aTkpqRk5uVcXdkbHFbh4xzdX1uaXFheHx1ipKNkZeLjJGKoKSRnaKLhI1zjJBul5hwlZd0lZlwk5dugYZdi5BmiZBkhYZihH5kkZmZj5aUcn9+dYN+g4yCfoRvdX5rcHlogol5qbGqfod+b3t5hYyBZGlQb3VkbG5ZYmtdYGljaW9ogIeBjJKCfoRveoJklpJ8kJVylZlzm5twkJZqjZFnio9dq6uAk5Rqi41ckJBmbGlVoaOTmKCZfomEdH54ho6GgYqBZm1db3NihIt+h5GOc318ZXJzgYqFYmtia3FsWmVmYWxkdX1ugYl3jpJ1j5N1godolZ57kIZ3qZJ+kZZsiY1kkphrjo5emppmmI11opp7nJ5yfoJhfIBih4l1m6OckJSHkJF4gouHaHJig4V1enx0Y29oY25seoKDlpmRdX98XWtsanJslJ2Kkph+pKqNpKmGoqV8oaZ8m6F1oqF6oZqHopVzlpdjhoVRhYVRiotSt7CIppZ6uKmPjY15fIBhjpFsgoqCiZKNbHNmlpNxnJyHgoZ4i5CEdHx2ipCJb3ZxiI+Go6GTn6KMsLSVnp9/oqSBm596lJhzlJhzlJl0iIxrfIFakI1dlpVnkphejYtRn5tcn59jmJlij29SdV1FjXdfjoVvmZt+nZ95a3h1dX51fH5reX5siIp2YW9oi5KJipCGkJaHoqSLlJiCrrCNtLWHpqh8n6N5l5xykZZsjpJsj5Jsmppwj5Bnh4xagoZSh4dZoqFnnptYjoxWiIdebG9TkXhXkolamJhhl5dplZZskJBmhIp6dX51bHZze4N4np2Jh5GBnJ+Om52Dp6uLrK+PoqWDnJ5xlJZtjZBqfIBhhYlpo5+Ai4xjnp9qnZ5pj49fkZRenp5fop9jp6Jqe3RVWVJJi4Rxnp1sqqpmp6dqoqJsnp5vk5Njn51gjpB/n6SSjY6HlJCGo6eQmJ2AnJ2An59+ra+OoqV+mZxxlZdshIdmf4NkkJZrpKSQfWthnp5zoKFpoKFumZlnmJloj45epJ1zvq+TvqmQyLCT072izriavbGFlpNdjo9bkZFmmZlooKBu"],
    "botany": [42, 17, "ODksNzkqQUIvVFM9dm5Uq5d8i35lU045c2k6Xlg0ZWVOoYlWmHVDtY1/qW9mk0k/dTguXFVEY15ASUYvU003hG9gZk5BRzkqVFM4VldAd3Nddm5OYFw1bmpEfnVOkYRidG1PUFE2W1Y6Y1xEQEAwR0QxNjUqQj4vSEMvR0MuPz8vNTgnODomTkkwVVNCuqaNk4FnSEQwSUYxin1WeHFRiGc3lFZIomFbnVxRiEI2bjImRjgqUE4vW1dFfWlYdl5MY045Q0IwXWJTYGNUe3ZcbWhOTlE5bWtSgnpflotucGxRTlI3U1E0a2RGaWJCUE40OTkpOTkrSkcyS0YxNDgoVVREbmlXZmFLdWpSxbCYnopueXNivLCkvKaNeG1FWTkrhzkydzEnfjowai4laTkrZE4/nX1rqHFjlWxcXkkyYFQybGZEf35pf3xphH5oUFM8V1lCaWlRiINpp5h9bWhKSEkvUFI0UFEzWVYwd2tJfHBRREAqSEUyWE84OTwoY19NyLeoyrmoo5F0tJ16t6KDxK+Vo5eEWlIyVkssZ0k6gz0wdjQnaTEkVCogXjAmom9cw5aDn2VTi2lUVD8qQj8sOTwnXlcyhX5cc3NbamlUdXZecG5Whn5iamJEPD8qTE81UFAzUlM0TU0vg29KzLCNl4dnVE43XVQ7PEIzOj8sXlk/l4husp1/tZ1ztZtwtaCEgnZbi35QnYROi2hKhEc7ikY+ZTQkWzQiYzMkmVdAlFdOnXpjeF5EYUQyVFQ9ODsrODgncGdAm49oe3hdh4Bpd3JZXl5FS040Q0YtUFM1WFo/Y2NGXlw8fGk8sJhz0LaYtZ19rJh3Oj4qVVQ+c2xQeXFWu6iPt514rZZxzLqrx7ShloFNbVcvmF5Jp21hqm5piEQ7eUU7f0k5hEQyjWZXc19CblEufVtCgHRSP0AtPT8uNTYlh3pVnZBsi4NdfHtheHZiZ2VNeHljY2dSVltDTFA2PUQscGM+o4pdinhUw6uJzLKUaWdOt6eRuaOFyrafwq+YiHhVeWhEgHhhuqaNnY1zfkg3nFJIw6ifuJGLkUY/kExHg0w/mHRidVxKWUAniG4/dGRAfWZAY1s/PEMwKjEkWVU5bmhGi4NmmJBxgXtabW5egIF4bWxWREguP0ItQEQwUE42aWFGRkkta2FCv6eGd3FeeHNdjoNjuaKIoItpf3NXfG5NUEowjXNKiGhOlFRIm1VLsoB5rXBpj0E1h0lAhWZXfmVQQy8faUwtqHtSiVxAklA8kE05fEY3ZkM2U0s1WFYxiHpcjohufXpfbm5RaGlSSU05SUw0T1I5TlA2TU81SUs0TlE5WVlEfHNVTlU/aGxOpJVnhXFGpZFx2MWyqZR1h3hdmINZXTohejsxjkQ2kUY6lUg8gjktgEQ2XDwySzkna1I+k2FLu41no2lMgTkqeC8jiT8rk0QvhkQ0c1w/c21KfnNTaGhOen1rcXFYX149WFs+WVo/YWNOc3NedXNfbm5acm9ZXl5Ecmhbl35unINWVE4vYFMvhnRWpIpmoINNl4JSkXpkhUo9bi8kdDEncDMoazAkdEIvXD8siWNOqXBpqm9YondLr4NakF1Dgkw5hEs3aC4gfToqiEAxc1k/UlQ3X15Eg4BqZmlUampPZWRIX19Gbm5ZeHVeeXNdbmxSWFg+XVxAr4V7t4N/lE1Ba0tAX1UxXlc5kX5aoIVMnoBMqJF3h1dFXCohYzAjbDkmbTspaT8qdkM0qWxjn2FXmmI/glQ0uI1mm3NOqoJYontXhlo+cUAvdzgqjUw4YlQ8dHFZgnlegH5kaWlRdHRiZ2VJXl5CTE85P0IvSEkzTlE3YFw8t4mFr3drk0Qvh0Q1hm5NooBunWxUhGhGjXdUlIBiVkUxVS8jZjolWTkkWDcnZjkqnV5VqXdzpmtghFU5jmlJm3FKglgzrpNox7OWuqJ+lnRQc0IziEo5hFNDkot5jodulIx0fnhfe3hhU1ZBYmNKWVlAV1g/XlxAWVg7Xlw9jkM5ij80lEkvfj0rqH97wJqTpFlQfTgsg2dVu6SLXlQ7SjknRC0jRDokUz8mhUg/snt2sX58qXdlkGY+tp17t6KDl3lOqI5dt6F7vqiJtJx1jGpJd0A0lVVDeWRMb2pPg3pgopmFjYZuZmZMbmxRbmxNY2FFZmJJamdJcm5NZisibi8mgTgnlEw/wpeSsoN4oV5UhjwzZTgqfm5Qd2NOWkQ0VkAuUUYnZEMsnVlTqnZvuI+Oom9Xon5UvaeMwrCTsJhul3pErZdruKN+vaiIoohgflU+n2ZVeE05NzUiS0QqcWdIeG1JcGc2b2Uxdmo2f3JAZ2A+YF5CYV5BbzYnbDclZCwikkQ7nVlPm1JIl1RKcjApVS4jYU00YEk9VD4wUD0qQDAid0k+lE5EnWNfrn59nGZKmnpQuKKIvaqMsp1zmHxLpIxfsJx0vaeBsptzj25MpXdhm2NUUEMvPz4qQz4keGtHiXlPdGc7bF40bmAzfG0+YV4/SUw2d0kqYzwiVzAmfDUshToviD0xdzYuYSskXkI2fmNTWUI1UkEwVkQyQi4khkk/jkI3lVFMj0hClVw/lndOsp1/vaiIuKV+n4dYlHlJqpVqt6B4tZ94mXtUiVg6rHJeb1Q7Q0ApRD8od2pLx66PwqmLsZt6kH5ZhnRJc2pGXl5IqphjdGMqXD0rdjkvZywkaC8lYC8lYDUtiW1ablRCWEg0Tkw3SUAuUzQrfkA3jD82ij83gjUtmFw8mHhOqI5pu6aDvKeAqJJkj3NBqJBls511uKF7mH5XiFlBrXFjcU47TksvS0QqXlQ1vKWFx62Pxq2Pya+Pr5h2gHRPaWhP"]
  };
  const plates = new Map();
  function plate(key) {
    if(!plates.has(key)) {
      const [w,h,source]=paintings[key], digits="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
      const bytes=[], end=w*h*3;
      let value=0, bits=0;
      for(const c of source){const q=digits.indexOf(c);if(q<0)continue;value=(value<<6)|q;bits+=6;
        if(bits>=8){bits-=8;bytes.push((value>>bits)&255);if(bytes.length===end)break;}}
      plates.set(key,{w,h,bytes});
    }
    return plates.get(key);
  }
  function view(m,key,x,y,z,w,h,slant=0) {
    const img=plate(key);
    surface(m,img.w-1,img.h-1,(u,v)=>{
      const k=3*(Math.round(u*(img.w-1))+Math.round(v*(img.h-1))*img.w);
      const color=[img.bytes[k]/255,img.bytes[k+1]/255,img.bytes[k+2]/255];
      return [[x+(u-.5)*w,y+(.5-v)*h,z+(u-.5)*slant],color];
    });
  }
  function ceramic(m,x,y,z,scale,profile,sections=22,phase=0) {
    let last;
    for(let j=0;j<profile.length;j++){
      const [r,ht,swatch]=profile[j], base=rgb(swatch);
      const band=[];
      for(let i=0;i<=sections;i++){
        const a=tau*i/sections, irregular=.009*Math.sin(a*3+phase)+.007*Math.cos(a*7+.8);
        const rad=scale*r*(1+irregular), rim=ht+(.004*Math.sin(a*4+phase)*Math.min(ht*2,1));
        const spec=Math.pow(Math.max(0,Math.cos(a-2.06)),14), bounced=.95+.105*Math.sin(a+1.08)+.08*spec;
        band.push([[x+rad*Math.cos(a),y+scale*rim,z+rad*Math.sin(a)],base.map(v=>Math.min(1,v*bounced+.044*spec))]);
      }
      if(last)for(let i=0;i<sections;i++) patch(m,last[i],last[i+1],band[i+1],band[i]);
      last=band;
    }
  }
  function silk(m,x,top,z,h,w,side,modern=false) {
    const dark=rgb(modern?"#859f97":"#5f343e"),light=rgb(modern?"#d3e0c9":"#b66759");
    const point=(u,v)=>{
      const waist=modern?1: .32+.68*Math.min(1,Math.abs(v-.62)*2.7);
      const inner=modern?0:(1-waist)*.43*side*w;
      const f=Math.cos(u*tau*4.15+v*.29);
      const pos=[x+inner+(u-.5)*w*waist,top-v*h+.027*Math.cos(u*tau*4.15)*(v*v),z+.078*f*waist+.045*(1-Math.cos(v*tau))];
      return [pos,mix(dark,light,Math.min(1,Math.max(0,.48+.39*Math.cos(u*tau*4.15+.6)+.10*Math.cos(v*4.9))))];
    };
    surface(m,23,8,point);
    if(!modern){
      for(const v of [.59,.612,.628])curve(m,Array.from({length:10},(_,i)=>{const p=point(i/9,v)[0];p[2]+=.019;return p;}),h*.0035,"#d9b575",4);
      const p=point(side>0?.14:.86,.62)[0],end=[p[0]-.11*side,p[1]-.20,p[2]+.065];
      curve(m,[p,[p[0]-.10*side,p[1]-.10,p[2]+.091],end],.011,"#be965a");
      m.cone(end[0],end[1]-.043,end[2],.032,.016,.089,"#d7b276",8);
    }
  }
  function leaf(m,root,end,w,tint) {
    const c=mix(root,end,.55), axis=[end[0]-root[0],end[2]-root[2]],len=Math.hypot(...axis)||1;
    const d=[-axis[1]/len*w,w*.43,axis[0]/len*w], ridge=[c[0],c[1]+w*.72,c[2]];
    const edge1=c.map((v,i)=>v+d[i]),edge2=c.map((v,i)=>v-d[i]);
    const base=rgb(tint),upper=base.map(v=>Math.min(1,v*1.12+.014)),lower=base.map(v=>v*.80);
    for(const t of [[root,edge1,ridge],[ridge,edge1,end],[root,ridge,edge2],[ridge,end,edge2]]){
      vertex(m,t[0],t[0]===ridge?upper:base);vertex(m,t[1],t[1]===ridge?upper:lower);vertex(m,t[2],t[2]===ridge?upper:base);
    }
  }
  function branch(m,x,y,z,scale=1,flower=false,seed=22) {
    const rand=rng(seed), world=(a,b,c)=>[x+a*scale,y+b*scale,z+c*scale];
    const trunk=[[0,0,0],[-.03,.25,.015],[.07,.53,0],[-.065,.79,-.035],[-.16,1.04,-.02]];
    for(let i=1;i<trunk.length;i++)m.beam(world(...trunk[i-1]),world(...trunk[i]),scale*(.032-i*.0045),"#685441",6);
    const shades=["#375e47","#668358","#75965c","#4c7150"];
    for(let j=0;j<7;j++){
      const h=.2+j*.11,dir=j%2?1:-1, length=(.48-h*.28)*(.8+.44*rand());
      const root=world(.03*Math.sin(h*7),h,0),middle=world(dir*length*.53,h+.105,(rand()-.5)*.18);
      const end=world(dir*length,h+.25,.05+(rand()-.5)*.24);
      curve(m,[root,middle,end],scale*.014,"#716143");
      for(let i=0;i<4;i++){
        const base=mix(middle,end,i/4),a=i*2.34+j*1.71,len=scale*(.13+.075*rand());
        const tip=[base[0]+len*Math.cos(a),base[1]+len*(rand()*.5-.15),base[2]+len*.83*Math.sin(a)];
        leaf(m,base,tip,len*.23,shades[(i+j)%4]);
      }
      if(flower && j%2===0){
        const center=end;const palette=["#e6c3ad","#f4e1c8","#d9ac9b"];
        for(let k=0;k<5;k++){
          const a=k*tau/5,reach=.043*scale,b=[center[0]+reach*Math.cos(a),center[1]+reach*Math.sin(a),center[2]+.012*scale];
          const n=[-.44*reach*Math.sin(a),.44*reach*Math.cos(a),0];
          const c=mix(center,b,.78);rect(m,center,c.map((v,i)=>v+n[i]),b,c.map((v,i)=>v-n[i]),palette[k%3]);
        }
      }
    }
  }
  function jar(m,x,y,z,s,green=true) {
    const a=green?"#496f66":"#8e5f47",b=green?"#76998a":"#ae8060",e=green?"#aac6aa":"#ccaa78";
    ceramic(m,x,y,z,s,[[.14,0,a],[.17,.025,a],[.17,.057,b],[.24,.11,b],[.30,.29,b],
      [.28,.42,e],[.19,.51,b],[.135,.54,a],[.13,.61,a],[.159,.625,e],[.162,.655,b],[.128,.666,e],[.119,.645,a],[.114,.61,"#3a4d42"]]);
  }
  function timber(m,x,y,z,w,d,seed,col) {
    const rand=rng(seed);
    for(let i=0;i<27;i++){
      const px=x+(rand()-.5)*w*.97,start=z+(rand()-.5)*d*.90,l=.045+d*.25*rand(),end=Math.min(z+d*.49,start+l);
      const bend=.013+rand()*.023;
      stroke(m,Array.from({length:7},(_,j)=>[px+bend*Math.sin(j*.64+i),y,start+(end-start)*j/6]),
        u=>(.002+.003*Math.sin(u*Math.PI))*Math.min(1,(1-u)*11),col,true);
    }
  }
  function windowRails(m,x,y,z,w,h,c,r,trim="#776446") {
    for(let i=0;i<=c;i++)m.box(x+w*(i/c-.5),y,z,.028,h+.03,.04,trim);
    for(let i=0;i<=r;i++)m.box(x,y+h*(i/r-.5),z,w+.03,.033,.043,trim);
    m.box(x,y-h/2-.04,z+.025,w+.19,.071,.17,trim);
  }
  function harbour(m,x,y,z,w,h,night=false) {
    const P=(u,v,d=0)=>[x+w*(u-.5),y+h*(v-.5),z+d];
    const sky=[rgb(night?"#829596":"#d4bda2"),rgb(night?"#354653":"#a9c1be")];
    surface(m,1,2,(u,v)=>[P(u,.33+v*.67),mix(sky[0],sky[1],v)]);
    surface(m,1,2,(u,v)=>[P(u,.34*v,.001),mix(rgb(night?"#445e64":"#718c8a"),sky[0],v*.87)]);
    const random=rng(119);
    for(let i=0;i<22;i++){
      const u=i/23,roof=.37+.052*random(),gap=.004+.005*random(),d=.003;
      const shade=night?"#596769":i%3?"#938e81":"#a69c88";
      rect(m,P(u,.315,d),P(u+.045-gap,.315,d),P(u+.045-gap,roof,d),P(u,roof,d),shade);
      m.tri(P(u-.001,roof,d),P(u+.019,roof+.023,d),P(u+.045,roof,d),night?"#4f5a5f":"#867c70");
      if(i%3===0)rect(m,P(u+.013,roof,d),P(u+.018,roof,d),P(u+.018,roof+.055,d),P(u+.013,roof+.055,d),shade);
    }
    // Two distant brigs with curved hulls and independently furled topsails.
    for(const [u,v,k] of [[.28,.21,.52],[.69,.28,.29]]){
      const p=(a,b,e=.008)=>P(u+a*k,v+b*k,e);
      rect(m,p(-.16,.025),p(.16,.025),p(.106,-.023),p(-.108,-.029),night?"#435052":"#5f584d");
      for(const [t,ht,dy] of [[-.069,.30,.004],[.028,.40,.012]]){
        stroke(m,[p(t,0),p(t-.010,ht)],w*.0032,night?"#485758":"#756a59");
        for(const [yy,ww] of [[ht*.49,.099],[ht*.74,.073]]){
          const b=yy-.07;
          const sail=night?"#89918a":"#ded5ba";
          rect(m,p(t-ww,yy,.013+dy),p(t+ww,yy+.015,.013+dy),p(t+ww*.72,b+.013,.013+dy),p(t-ww*.84,b,.013+dy),sail);
          m.tri(p(t-ww*.84,b,.014+dy),p(t+.012,b-.022,.015+dy),p(t+ww*.72,b+.013,.014+dy),sail);
        }
        stroke(m,[p(-.151,.019,.030),p(t-.009,ht*.90,.030),p(.158,.019,.030)],w*.0019,"#6e7366");
      }
    }
    for(let i=0;i<24;i++){const u=.055+random()*.87,v=.035+random()*.26,l=.012+.08*random();
      stroke(m,[P(u,v,.023),P(u+l,v+.004*(random()-.5),.023)],h*.003,night?"#8ba29e":"#d2c3a2");}
  }
  function rosette(m,x,y,z,r,tint) {
    // Gilt stamping along a crest. Each petal folds to a highlight at its ridge.
    for(let k=0;k<8;k++){const a=tau*k/8,
      p=(v,shift,d)=>[x+r*(v*Math.cos(a)-shift*Math.sin(a)),y+r*(v*Math.sin(a)+shift*Math.cos(a)),z+d];
      rect(m,p(.12,0,.002),p(.64,.14,.009),p(1,0,0),p(.54,-.13,.005),tint);}
  }
  function acanthus(m,x,y,z,s,side=1) {
    // A cast corner leaf made of tapered scrolls and small raised lobes.
    const p=(u,v,d=.0)=>[x+s*side*u,y+s*v,z+d];
    stroke(m,Array.from({length:19},(_,i)=>{const t=i/18,a=-1.0+t*6,r=.35*(1-.78*t);return p(.18+r*Math.cos(a),.23+r*Math.sin(a),.018);}),
      t=>s*(.045+.028*(1-t)),"#c59e64");
    for(let i=0;i<4;i++){const off=i*.092;
      const root=p(-.08+off*.5,.02+off,.013),tip=p(-.15+off*.22,.19+off,.017);
      const ridge=p(-.07+off*.56,.12+off,.035);
      m.tri(root,p(-.135+off*.26,.103+off),ridge,"#b68e52");m.tri(ridge,tip,p(-.135+off*.26,.103+off),"#e4c684");}
  }
  function gardenWindow(m,x,y,z,w,h,seed) {
    const rand=rng(seed),P=(u,v,d=0)=>[x+(u-.5)*w,y+(v-.5)*h,z+d];
    const skyLo=rgb("#ded6b7"),skyHi=rgb("#bad0c4");
    surface(m,1,2,(u,v)=>[P(u,v),mix(skyLo,skyHi,v)]);
    rect(m,P(0,0,.003),P(1,0,.003),P(1,.32,.003),P(0,.32,.003),"#b2b395");
    // Georgian terraces behind a garden wall; not the maritime picture over
    // the centre panel. Each sash looks out at a different stand of trees.
    for(let i=0;i<5;i++){const a=i*.22,b=a+.19,ht=.42+.07*rand(),base=.22;
      rect(m,P(a,base,.004),P(Math.min(1,b),base,.004),P(Math.min(1,b),ht,.004),P(a,ht,.004),"#bbaa91");
      rect(m,P(a,ht,.005),P(Math.min(1,b),ht,.005),P(Math.min(1,b)-.033,ht+.047,.005),P(a+.02,ht+.047,.005),"#a09784");
      for(let j=0;j<2;j++)for(let k=0;k<2;k++){
        const u=a+.035+j*.077,v=.26+k*.083;
        rect(m,P(u,v,.007),P(u+.027,v,.007),P(u+.027,v+.052,.007),P(u,v+.052,.007),"#84928a");}}
    for(let k=0;k<3;k++){const cx=.07+k*.38+(rand()-.5)*.11,cy=.36+rand()*.12,rad=.12+rand()*.06;
      stroke(m,[P(cx,.14,.009),P(cx+.012,.37,.009),P(cx-.011,cy+.04,.009)],w*.016,"#798277");
      for(let j=0;j<11;j++){const a=rand()*tau,r=Math.sqrt(rand())*.75,px=cx+rad*r*Math.cos(a),py=cy+rad*r*Math.sin(a),radius=rad*(.45+rand()*.24);
        const c=i=>P(Math.max(0,Math.min(1,px+radius*Math.cos(tau*i/7))),py+radius*Math.sin(tau*i/7),.012+j*.0002);
        for(let i=0;i<7;i++)m.tri(P(px,py,.015),c(i),c(i+1),["#889c83","#8fa489","#a8b298","#96a88f"][j%4]);}}
    stroke(m,[P(0,.13,.019),P(1,.15,.019)],h*.028,"#bbb39a");
  }
  function mapleBough(m,x,y,z,scale) {
    // Forked old wood bears many fine lateral sprays. Each maple blade has
    // five separate lobes joined at the petiole rather than a flat triangle.
    const rand=rng(634),P=(a,b,c)=>[x+a*scale,y+b*scale,z+c*scale];
    const bark=["#665748","#7b6952","#81725a"];
    const trunk=[[0,0,0],[-.08,.30,-.035],[-.03,.57,0],[-.17,.80,-.06],[-.13,1.01,-.12]];
    trunk.slice(1).forEach((p,i)=>m.beam(P(...trunk[i]),P(...p),scale*(.047-i*.007),bark[i%3],7));
    for(let i=0;i<11;i++){
      const t=.26+i*.061,side=i%2?1:-1,endX=side*(.27+.29*rand())-.10,endY=t+.26+rand()*.23,endZ=(rand()-.5)*.48;
      const a=P(-.07,t,-.04),b=P(-.09+endX*.5,t+.13,endZ*.3),c=P(endX,endY,endZ);
      curve(m,[a,b,c],scale*.015,bark[i%3],6);
      for(let j=0;j<4;j++){const r=.35+j*.16,q=mix(b,c,r),dx=(rand()-.5)*.28*scale,dy=(.09+.07*rand())*scale;
        const tip=[q[0]+dx,q[1]+dy,q[2]+.08*scale*Math.sin(j+i)];
        curve(m,[q,tip],scale*.005,"#8a7658",4);
        for(let n=0;n<3;n++){const origin=mix(q,tip,.4+n*.28),rotation=rand()*tau,len=(.054+.036*rand())*scale;
          const base=["#819667","#93a472","#799164","#a7ad76","#879665"][(i+j+n)%5],shade=rgb(base),hi=shade.map(v=>Math.min(1,v*1.09+.018));
          const p=(a,d,dy)=>[origin[0]+len*d*Math.cos(a+rotation),origin[1]+len*dy,origin[2]+len*d*Math.sin(a+rotation)];
          for(let l=-2;l<=2;l++){const ang=l*.48,reach=.95-.18*Math.abs(l),point=p(ang,reach,.18+.25*Math.cos(ang)),
              left=p(ang-.19,reach*.48,.14),right=p(ang+.20,reach*.51,.21);
            vertex(m,origin,shade);vertex(m,left,shade);vertex(m,point,hi);
            vertex(m,origin,shade);vertex(m,point,hi);vertex(m,right,shade);}
        }
      }
    }
  }
  function london(m) {
    if(!openBack) {
    const z=-2.30;
    m.box(0,1.36,z,9.9,4.16,.08,"#4c7066");
    for(let i=-5;i<6;i++)for(let j=0;j<4;j++){
      const x=i*.53+.265*(j%2),y=1.03+j*.42;
      const P=(u,v)=>[x+u,y+v,z+.043];
      stroke(m,[P(-.125,0),P(-.062,.066),P(0,.14),P(.06,.066),P(.125,0)],.009,"#708575");
      m.tri(P(0,.027),P(-.034,.081),P(0,.117),"#899578");m.tri(P(0,.027),P(.034,.081),P(0,.117),"#798d78");
    }
    m.box(0,.30,z+.047,9.3,1.20,.10,"#53695a");
    for(let i=-3;i<=3;i++){mould(m,i*.98,.39,z+.123,.82,.63,.053,"#8c9072");mould(m,i*.98,.39,z+.131,.72,.53,.015,"#b49f73");}
    for(const [y,d,h,c] of [[.86,.17,.054,"#5b5845"],[.90,.22,.035,"#d6bb88"],[.94,.15,.039,"#8e926e"],
       [2.21,.19,.043,"#c6ac78"],[2.26,.18,.062,"#e2cda1"]])m.box(0,y,z+.066,9.4,h,d,c);
    const cx=-.3,cy=1.57;
    harbour(m,cx,cy,z+.107,1.31,.82);
    frame(m,cx,cy,z+.13,1.31,.82);
    for(const side of [-1,1])acanthus(m,cx+side*.66,cy+.397,z+.20,.26,side);
    rosette(m,cx,cy+.51,z+.16,.069,"#d4af67");
    for(const cx of [-2.4,1.9]){
      gardenWindow(m,cx,1.50,z+.092,1.18,1.63,cx>0?1902:1775);
      windowRails(m,cx,1.50,z+.134,1.18,1.63,3,3,"#dccda9");
      for(const sign of [-1,1])silk(m,cx+sign*.61,2.40,z+.17,1.73,.36,sign);
      m.box(cx,2.39,z+.162,1.65,.09,.15,"#987a50");
    }
    }
    // A woven vine border follows the damask runner on the working table.
    for(const sy of [-1,1]){
      const zz=-.16+sy*1.17;
      for(let i=-17;i<17;i++){const a=i*.12;
        const p=j=>[a+.12*j,.0213,zz+sy*.033*Math.sin((i+j)*Math.PI/2)];
        stroke(m,[p(0),p(.5),p(1)],.011,"#887c51",true);
        if(i%2===0){const q=p(.6);m.tri(q,[q[0]+.034,.022,q[2]+sy*.055],[q[0]+.058,.022,q[2]+sy*.052],"#a29766");}}
    }
    // Inlaid corners and brass escutcheon on the locked tea caddy.
    for(const sign of [-1,1]) {
      m.box(1.48+sign*.32,.203,-.720,.022,.33,.016,"#b2955d");
      m.box(1.48+sign*.20,.408,-.976,.015,.012,.47,"#c7a678");
    }
    mould(m,1.48,.208,-.713,.48,.215,.012,"#bfa778");
  }
  function orchid(m,x,y,z,k=1) {
    jar(m,x,y,z,k*.72,true);
    branch(m,x,y+.44*k,z,k*.56,true,77);
  }
  function sluice(m,x,y,z,w,h,depth=0) {
    const dark="#68513f",light="#b29a6c", P=(u,v,d=0)=>[x+w*u,y+h*v,z+d+u*depth];
    // Lattice motif is a repeating ice-ray border with clear glazed openings.
    for(let i=0;i<=8;i++){
      const q=i/8-.5;curve(m,[P(q,-.5,.02),P(q,.5,.02)],.012,dark,4);
      if(i%2===0&&i<8){for(const v of [-.13,.27])stroke(m,[P(q,v),P(q+.064,v+.12),P(q+.125,v),P(q+.185,v+.12),P(q+.247,v)],.014,light);}
    }
    for(const q of [-.48,-.34,.10,.45,.49])curve(m,[P(-.5,q,.013),P(.5,q,.013)],.017,dark,5);
  }
  function teaRoom(m) {
    if(!openBack) {
    const z=-2.32;
    m.box(0,1.18,z,10,3.45,.055,"#b8ac88");
    for(const cx of [-2.18,0,2.18]){
      view(m,"tea",cx,1.15,z+.046,1.98,1.27);
      for(const x of [cx-.99,cx+.99])m.box(x,1.18,z+.07,.094,2.74,.13,"#6b503b");
      sluice(m,cx,1.14,z+.094,1.92,1.26);
      m.box(cx,.43,z+.1,2.10,.13,.20,"#775c43");
    }
    for(const x of [-1.86,1.88]){
      m.beam([x,2.17,-1.91],[x,1.79,-1.91],.011,"#65523c",5);
      ceramic(m,x,1.23,-1.91,.61,[[.13,0,"#614f3b"],[.25,.06,"#a6784f"],[.34,.25,"#dea75f"],[.34,.53,"#ffd38a"],
        [.25,.73,"#e6b36d"],[.13,.80,"#795a3d"]],12);
      for(let i=0;i<5;i++){const y=1.31+i*.079;m.cone(x,y,-1.91,.198,.198,.009,"#b18154",12);}
      const p=[x,1.24,-1.91];curve(m,[p,[x+.007,1.13,-1.91],[x-.013,1.09,-1.91]],.008,"#b65e3b");
    }
    }
    timber(m,0,.003,.1,3.48,1.85,8,"#8e6a50");
    orchid(m,1.57,.004,-.39,.59);
  }
  function ridgeBands(m,x,y,z,w,h) {
    const shades=["#b2c1ac","#96ac98","#839e85","#728c70"];
    for(let j=0;j<4;j++){
      let prev;
      for(let i=0;i<=45;i++){const u=i/45,a=u*11+.83*j,
        p=[x+(u-.5)*w,y+h*(1-j*.13+.17*Math.sin(a)+.11*Math.sin(a*2.4+j)),z+j*.14];
        if(prev)rect(m,prev,p,[p[0],y-.8,p[2]],[prev[0],y-.8,prev[2]],shades[j]);prev=p;}
    }
  }
  function shoji(m,x,y,z,w,h) {
    surface(m,7,4,(u,v)=>[[x+(u-.5)*w,y+(v-.5)*h,z],mix(rgb("#c3bc9c"),rgb("#f3e6c5"),.19+.55*v+.15*Math.cos(u*3.4))]);
    windowRails(m,x,y,z+.019,w,h,6,5,"#9c845f");
    for(const a of [-1,1])m.box(x+a*w*.5,y,z+.034,.067,h+.11,.07,"#6b5a46");
  }
  function basket(m,x,y,z,r,h) {
    // Flattened splints run over and under the bands. At the rim the
    // vertical warp disappears under a separate, doubled binding.
    const sides=20,rows=8,colors=["#b08b54","#a48050","#c4a168","#c4a875"];
    const P=(a,v,d=0)=>[x+(r*(.78+.22*Math.sin(v*1.7))+d)*Math.cos(a),y+h*v,z+(r*(.78+.22*Math.sin(v*1.7))+d)*Math.sin(a)];
    for(let j=0;j<rows;j++)for(let i=0;i<sides;i++){
      const a=tau*i/sides,b=tau*(i+1)/sides;
      rect(m,P(a,j/rows),P(b,j/rows),P(b,(j+1)/rows),P(a,(j+1)/rows),colors[(i+j)%3]);
      if((i+j)%2===0)rect(m,P(a+.08,j/rows,.003),P(a+.145,j/rows,.003),P(a+.145,(j+1)/rows,.003),P(a+.08,(j+1)/rows,.003),colors[3]);}
    ceramic(m,x,y+h*.98,z,r,[[.90,0,"#866c43"],[1,.010,"#c8aa75"],[1,.048,"#d6bd87"],[.92,.072,"#c4a372"],
      [.88,.034,"#8d774f"],[.86,-.052,"#796c49"]],sides);
    m.cone(x,y+h*.92,z,r*.86,r*.83,.014,"#a9915e",sides);
    for(let j=0;j<4;j++){const psi=j*.54-.8;curve(m,[[x-r*.72*Math.cos(psi),y+h*.955,z-r*.72*Math.sin(psi)],
      [x+r*.71*Math.cos(psi),y+h*.955,z+r*.71*Math.sin(psi)]],.004,"#b7a576",4);}
  }
  function shopCurtain(m,x,y,z,w,h) {
    const dark=rgb("#324e53"),lit=rgb("#668085");
    for(let i=0;i<3;i++){
      const xx=x+w*(i-1)/3,ww=w/3-.019;
      surface(m,9,4,(u,v)=>{const f=Math.cos(u*tau*1.4+.75*i+v*.52);
        return [[xx+(u-.5)*ww,y-v*h+.016*(f+.5)*v,z+.034*f],mix(dark,lit,.52+.31*f+.11*v)];});
      for(const sy of [.86,.91]){
        stroke(m,Array.from({length:10},(_,j)=>{const u=j/9,f=Math.cos(u*tau*1.4+i*.75+sy*.52);
          return [xx+(u-.5)*ww,y-sy*h+.016*(f+.5)*sy,z+.035*f+.001];}),.007,"#a9b4a6");
      }
    }
    m.beam([x-w*.56,y+.021,z],[x+w*.56,y+.021,z],.027,"#897554",7);
  }
  function kyoto(m){
    if(!openBack) {
    if(typeof StudioKyotoSet==='undefined')ridgeBands(m,0,.52,-5.87,23,1.17);
    rect(m,[-9,-.284,-5.9],[9,-.284,-5.9],[9,-.284,-2.62],[-9,-.284,-2.62],"#8f9b7d");
    const z=-2.29;
    // One enclosed bay and one open garden bay behind the roadside tea stall.
    m.box(1.52,.84,z,3.1,2.22,.09,"#b7a987");
    shoji(m,.88,.99,z+.083,1.16,1.40);shoji(m,2.25,.99,z+.083,1.17,1.4);
    m.box(1.55,.12,z+.10,3.23,.32,.25,"#7a684e");
    for(let i=0;i<12;i++)m.box(.06+i*.267,.30,z+.13,.236,.33,.037,i%2?"#a98c62":"#b29970");
    for(const xx of [-.08,1.57,3.18])m.box(xx,1.01,z+.13,.105,2.67,.14,"#6d5941");
    m.box(1.47,1.96,z+.19,3.65,.094,.22,"#5c5142");
    // Kawara-style roof: modeled tile pans, half-round rolls with end discs,
    // axial laps, eave shadow and row overlap instead of a single striped plane.
    const edge=-.43, end=3.64, front=z+.59, rear=z-.38, rows=5,n=22,W=(end-edge)/n;
    const y=(u,v)=>2.03+.39*v-.061*Math.sin(Math.PI*v)+.058*Math.abs(u*2-1)**2;
    for(let k=0;k<rows;k++){
      const v=k/rows,w=Math.min(1,(k+1.12)/rows);
      for(let i=0;i<n;i++){
        const x=edge+i*W, endX=x+W+.012, u=i/n;
        const clr=["#536463","#596868","#63716d","#64726c","#505f5f"][(i*3+k*7)%5];
        const p=(xx,t,dy=0)=>[xx,y(u,t)+dy,front+(rear-front)*t];
        rect(m,p(x,v),p(endX,v,.009),p(endX,w,.008),p(x,w),clr);
        const xf=x+.013,nose=p(xf,v,.022),tail=p(xf,w,.023);
        const rb=.033+((i*13+k*7)%4)*.0017;
        m.beam(nose,tail,rb,"#71817b",9);
        m.beam([nose[0],nose[1]-.011,nose[2]+.007],[tail[0],tail[1]-.012,tail[2]],rb*.91,"#5d6d69",9);
        if(k===0){
          m.beam([nose[0],nose[1]-.005,nose[2]+.026],[nose[0],nose[1]-.005,nose[2]-.006],rb*.91,"#72837b",10);
          m.beam([nose[0],nose[1]-.005,nose[2]+.028],[nose[0],nose[1]-.005,nose[2]+.022],rb*.44,"#4b615e",8);
          const bx=x+.041;
          m.beam([bx,1.94,front+.062],[bx,2.00,z-.43],.027,"#6e5b43",6);
        }
      }
    }
    m.box(1.61,1.931,front-.19,4.14,.062,.15,"#695940");
    m.box(1.61,1.887,front-.235,4.01,.038,.11,"#4b4336");
    for(const x of [.05,1.58,3.15]){
      m.box(x,.57,z+.35,.13,.071,.457,"#645540");
      m.box(x,.515,z+.26,.087,.071,.37,"#493f32");
      m.box(x,.316,z+.157,.107,.024,.040,"#b19871");
    }
    for(let i=0;i<7;i++){
      const z0=z+.10+i*.046;
      m.box(1.62,.615,z0,3.41,.023,.044,i%2?"#8b7857":"#998361");
    }
    shopCurtain(m,2.05,1.97,-1.85,1.43,.48);
    if(typeof StudioKyotoSet==='undefined'){
      for(let i=0;i<22;i++){const x=-3.9+i*.165,y=.58+.025*Math.sin(i*1.17);
        m.cone(x,.16,-2.74,.045,.033,.83,"#a99b6c",6);
        m.beam([x,y-.065,-2.74],[x+.011,y+.042,-2.74],.047,"#b6a577",6);}
      for(const yy of [.08,.40])m.beam([-4,yy,-2.68],[-.28,yy,-2.68],.034,"#7e7553",6);
      repeat(m,item("crooked plum",b=>mapleBough(b,0,0,0,1)),-2.08,-.29,-1.98,1.82);
      for(let i=0;i<4;i++)branch(m,-3.15+i*.78,-.29,-2.38,.53+(i%3)*.13,false,13+i);
    }
    }
    // The portable yoke carries two woven containers in the stall crate.
    basket(m,-1.61,.184,-.28,.16,.20);basket(m,-1.32,.184,-.30,.122,.16);
    for(const [x,z,sc] of [[2.55,-1.82,.47],[2.94,-1.78,.32]]){
      ceramic(m,x,-.27,z,sc,[[.20,.005,"#766354"],[.32,.021,"#9b7c61"],[.44,.112,"#957a61"],[.47,.244,"#a88a69"],
        [.38,.434,"#a88e71"],[.24,.552,"#7b6d5a"],[.25,.58,"#a98668"],[.20,.598,"#b99c7a"],[.18,.551,"#576556"]],26);
      for(let j=0;j<7;j++){const a=tau*j/7;const path=[.13,.24,.36,.48].map((v,i)=>[x+Math.cos(a)*(.43-.04*i)*sc,-.27+v*sc,z+Math.sin(a)*(.43-.04*i)*sc]);
        curve(m,path,.0025,"#bea17d",5);}
    }
    reedPanel(m,-2.91,-.275,-1.38,.70,.49);
    branch(m,3.11,-.278,-1.48,.82,true,214);
    if(typeof StudioKyotoSet==='undefined')for(let i=0;i<18;i++){
      const x=-3.65+.41*i,z=-1.62+.33*Math.sin(i*1.25);
      branch(m,x,-.285,z,.115+(i%3)*.035,true,402+i);
    }
    // Rounded stepping stones and fallen petals lie flat beside the kettle.
    const random=rng(63);
    for(let i=0;i<13;i++){const x=-2.7+i*.43,z=-1.23+.49*Math.sin(i*.68),r=.12+.11*random();
      m.ball(x,-.269,z,r,.051+r*.14,r*.63,i%3?"#979783":"#b0ad94",0);}
    for(let i=0;i<31;i++){const x=-2.55+random()*3.4,z=-1.65+random()*2.9,v=.022+random()*.017;
      rect(m,[x-v,-.267,z],[x-v*.68,-.264,z+v*.32],[x+v,-.266,z+v*.48],[x+v*.18,-.264,z-v*.29],i%2?"#d8b7a4":"#eacbb5");}
  }
  function shipping(m, night) {
    const z=-2.24;
    // The existing working deck continues into a pointed stem and a curved
    // transom. Five strakes follow the changing sheer instead of a box edge.
    const stations=[[-3.2,.38,.02],[-2.55,.20,.43],[-1.76,.12,.64],[-.9,.105,.68],[.2,.10,.68],
      [1.25,.125,.66],[2.52,.23,.61],[3.17,.32,.38],[3.65,.49,.03]];
    const wood=night?["#424746","#505653","#4c514d","#59615a"]:["#594f43","#73624d","#695a49","#867355"];
    const surfacePoint=([x,r,d],u,side)=>[x,r-.59+u*.68, z+side*d*(.36+.69*Math.sin(u*1.52))];
    for(const sign of [-1,1])for(let j=0;j<5;j++){
      const l=j/5,h=(j+1)/5;
      for(let i=1;i<stations.length;i++){const a=stations[i-1],b=stations[i];
        rect(m,surfacePoint(a,l,sign),surfacePoint(b,l,sign),surfacePoint(b,h,sign),surfacePoint(a,h,sign),wood[j%4]);
        if(j===4||j===2)curve(m,[surfacePoint(a,h,sign),surfacePoint(b,h,sign)],j===4?.024:.012,night?"#879088":"#b7a077",5);}
    }
    const clothTop=rgb(night?"#767d77":"#d2bf98"),clothLo=rgb(night?"#4d5c5c":"#9c9680");
    // The canvas hangs in catenary folds from a real yard, gathered at the
    // leeches. Seams follow its belly when viewed from the other side.
    const sail=(cx,ht,w,h,furled)=>{
      const p=(u,v)=>{const arch=Math.sin(Math.PI*u),fold=Math.sin(u*tau*4.4+v*.23);
        return [[cx+(u-.5)*w*(1-.12*v),ht-v*(h*(.8+.2*arch))-.06*arch+.012*fold,
          z-.15+.15*v*arch+.035*fold*(.22+.78*v)],mix(clothLo,clothTop,.38+.27*fold+.23*v)];};
      surface(m,24,furled?2:6,p);
      for(let i=1;i<8;i++){const u=i/8;stroke(m,Array.from({length:6},(_,j)=>{const pos=p(u,j/5)[0];pos[2]+=.004;return pos;}),.007,night?"#697370":"#9e9581");}
      m.beam([cx-w*.55,ht,z-.15],[cx+w*.55,ht+.025,z-.15],.027,wood[1],7);
    };
    sail(.64,1.39,2.08,.39,true); sail(.62,2.2,1.40,.62,false);
    const mx=-1.29;m.beam([mx,.16,z+.02],[mx-.10,2.25,z-.14],.042,wood[2],8);
    sail(mx-.055,1.66,1.24,.56,false);
    for(const dx of [-.43,.43]){
      curve(m,[[mx+dx,.16,z+.39],[mx-.075,1.88,z-.06]],.009,wood[1]);
      curve(m,[[.64+dx*.86,.26,z+.55],[.61,2.47,z-.08]],.012,wood[1]);
    }
    for(let j=0;j<12;j++){const v=j/12,y=.36+v*1.4,half=.28*(1-v*.73);
      curve(m,[[.62-half,y,z+.47-v*.44],[.62+half,y+.018,z+.47-v*.44]],.008,wood[1],4);}
    // Waterside stores stand on piles; both pitches and the gable ends
    // remain visible when the player rotates around the working line.
    const random=rng(97);
    m.box(0,-.27,-11,41,.55,5,night?"#475558":"#6f796f");
    m.box(0,-.10,-8.59,36,.47,.23,night?"#5b6663":"#9b9781");
    for(let i=0;i<8;i++){
      const x=-8.2+i*2.32, z=-9.00+.36*random();
      const half=.68+.31*random(), height=1.25+.78*random(), ridge=height+.33+.25*random();
      const siding=night?"#515c60":i%2?"#8d8b77":"#a4977f";
      const roof=night?"#475154":"#786f60", trim=night?"#768285":"#b3a68a";
      const window=night&&i%3===1?"#c3a278":night?"#424f51":"#5f6a65";
      const pos=(u,h,v)=>[x+u,h,z+v];
      m.box(x,height/2-.17,z,half*2,height,.99,siding);
      for(const side of [-1,1]){
        rect(m,pos(-half-.07,height-.16,side*.57),pos(half+.07,height-.16,side*.57),
          pos(half+.07,ridge-.16,0),pos(-half-.07,ridge-.16,0),roof);
        m.tri(pos(half*side,height-.17,-.495),pos(half*side,height-.17,.495),pos(half*side,ridge-.17,0),siding);
      }
      for(const u of [-.60,.60]){
        const dx=u*half;
        for(const y of [height*.38-.18,height*.79-.18]){
          m.box(x+dx,y,z+.499,.19,.25,.012,window);
          m.box(x+dx,y,z+.509,.016,.25,.010,trim);
          m.box(x+dx,y+.01,z+.51,.19,.015,.010,trim);
        }
        m.beam(pos(dx,-.42,.70),pos(dx,.05,.70),.045,roof,6);
      }
      m.box(x,.28,z+.50,.27,.89,.014,roof);
      m.box(x,height*.73-.17,z+.50,.28,.36,.014,roof);
      m.beam(pos(0,height-.13,.33),pos(0,height-.13,.84),.031,roof,5);
      m.beam(pos(0,height-.13,.82),pos(0,height*.72,.82),.009,roof,4);
      m.box(x,-.117,z+.64,2.34,.10,.37,roof);
    }
    for(let i=0;i<62;i++){const x=-5+random()*10,zz=-5.66+random()*4.1,len=.05+.38*random(),v=(random()-.5)*.035;
      stroke(m,[[x,-.374,zz],[x+len*.38,-.372,zz+v],[x+len,-.374,zz+v*.4]],.015+random()*.013,
        night?(i%4?"#486367":"#849287"):(i%4?"#779997":"#a5b4a8"),true);}
  }
  function filing(m,x,y,z,w,h) {
    m.box(x,y,z,w+.08,h+.08,.23,"#61513f");
    for(let j=0;j<4;j++)for(let i=0;i<3;i++){
      const px=x+(i-1)*w/3,py=y+((j+.5)/4-.5)*h;
      m.box(px,py,z+.125,w/3-.026,h/4-.027,.06,(i+j)%3?"#896c49":"#947954");
      m.box(px,py+.040,z+.166,w*.125,.050,.011,"#bdab7d");
      curve(m,[[px-.035,py-.033,z+.158],[px-.034,py-.052,z+.188],[px+.032,py-.052,z+.188],[px+.036,py-.032,z+.158]],.009,"#534c39",5);
    }
  }
  function customs(m) {
    if(!openBack) {
    const z=-2.32;
    m.box(0,1.22,z,9,3.8,.07,"#a8997c");m.box(0,.19,z+.053,9,1.16,.11,"#687565");
    m.box(0,.74,z+.10,9,.10,.13,"#716850");
    const cx=-.58;
    const window=item("harbour sash",b=>{
      harbour(b,0,0,.005,1.99,1.34);
      windowRails(b,0,0,.044,1.99,1.34,4,3,"#aaa188");
      mould(b,0,0,.052,2.05,1.40,.071,"#72644e");
    });
    repeat(m,window,cx,1.26,z+.14,1,-.08);
    filing(m,1.44,1.21,z+.08,1.48,1.61);
    }
    // Bailiff's ink stand holds a cut quill; fine vanes lean into its shaft.
    const q=[1.26,.312,-.55], tip=[1.44,.91,-.62];
    const a=mix(q,tip,.45);
    for(let i=0;i<9;i++){const u=i/9,r=.05*Math.sin(Math.PI*(u*.79+.10)),p=mix(a,tip,u);
      for(const side of [-1,1]){const h=mix(a,tip,Math.min(1,u+.18));
        m.tri(p,[p[0]+r*side,p[1]+.04,p[2]-.015],h,i%2?"#d5c6a4":"#e1d4b7");}}
    timber(m,0,.005,0,3.76,1.70,73,"#75624f");
  }
  function hall(m) {
    if(openBack)return;
    const z=-2.33;m.box(0,1.23,z,10.2,3.52,.08,"#b5a589");
    harbour(m,-.48,1.39,z+.063,5.28,1.57);
    for(const [cx,w] of [[-1.52,.52],[.47,.65]])m.box(cx,1.39,z+.093,w,1.65,.034,"#b5a589");
    for(const x of [-2.45,-.57,1.47]){
      windowRails(m,x,1.39,z+.142,1.29,1.57,3,4,"#e0d3b2");
      mould(m,x,1.39,z+.13,1.40,1.68,.092,"#7c705b");
      m.box(x,2.29,z+.14,1.69,.077,.18,"#a2977b");
    }
    m.box(0,.25,z+.117,9.6,1.00,.105,"#80735d");m.box(0,.72,z+.18,9.6,.073,.17,"#aa9774");
    for(let i=-3;i<4;i++)mould(m,i*.94,.31,z+.185,.79,.49,.041,"#9a8668");
  }
  function aftermath(m) {
    hall(m);
    // Leather desk blotter surrounds three movable year cards.
    m.box(0,.005,.02,3.48,.012,1.63,"#756e55");
    for(const sign of [-1,1]){
      m.box(sign*1.69,.013,.02,.008,.003,1.48,"#b69765");
      m.box(0,.013,.02+sign*.75,3.38,.003,.008,"#b69765");
    }
  }
  function canton(m) {
    if(!openBack) {
    m.box(0,1.1,-2.30,9,3.3,.08,"#a99474");
    view(m,"canton",-.08,1.25,-2.242,4.02,1.34);
    for(let i=-2;i<=2;i++)m.box(i*1.04,.98,-2.17,.080,2.82,.135,"#6c4e3e");
    for(const xx of [-1.58,1.48])sluice(m,xx,1.24,-2.17,.93,1.33);
    m.box(0,.58,-2.135,9,.096,.18,"#765940");m.box(0,.19,-2.18,8.9,.67,.12,"#9a7b54");
    }
    timber(m,0,.005,.08,3.7,1.84,61,"#846649");
  }
  function assam(m) {
    if(!openBack) {
    m.box(0,1.22,-2.31,9.8,3.8,.09,"#8e896c");
    view(m,"nursery",-.12,1.19,-2.245,4.41,1.58);
    for(const x of [-2.32,-1.21,.95,2.09])m.box(x,1.09,-2.19,.07,2.76,.092,"#766949");
    for(const y of [.4,1.88])m.box(0,y,-2.19,5.4,.074,.12,"#8a7953");
    }
    for(const [x,y] of [[-1.43,.47],[-.98,.46]])branch(m,x,y,-.31,.55,false,Math.floor(x*-45));
    // The ochre plant-press sheet has a central stem and pinned pressed blades.
    if(!openBack){
    const px=1.52,py=1.27,z=-2.07;
    m.box(px,py,z,.72,.97,.03,"#ded2aa");mould(m,px,py,z+.018,.65,.90,.014,"#998d68");
    const at=(x,y)=>[px+x,py+y,z+.024];
    stroke(m,[at(-.11,-.30),at(-.048,-.15),at(.02,.06),at(.09,.30)],.011,"#726d49");
    for(let i=0;i<7;i++){const sign=i%2?1:-1,y=-.23+i*.075,x=y*.30;
      rect(m,at(x,y),at(x+sign*.06,y+.054),at(x+sign*(.14+.018*Math.sin(i)),y+.085),at(x+sign*.07,y+.02),i%2?"#8b8b5d":"#82815a");}
    }
    timber(m,0,.003,.08,3.59,1.88,12,"#92744c");
  }
  function cafeBar(m,origin=false) {
    if(!openBack) {
    const z=-2.29;
    m.box(0,1.18,z,11,3.91,.08,"#c0ac87");
    // Glazed rectangular tiles are laid in running bond with warm lime grout.
    const tones=["#739288","#698a81","#7c998e","#849f91","#76978b"];
    for(let j=0;j<5;j++)for(let i=-6;i<=6;i++){
      const x=(i+.5*(j%2))*.49,y=.20+j*.205;
      if(x<-.69||x>2.31)m.box(x,y,z+.066,.475,.195,.048,tones[(i+12+j*2)%5]);
    }
    m.box(.68,1.08,z+.062,2.97,2.21,.09,"#b9b08d");
    // An open service hatch has a working counter and actual shelves behind.
    m.box(.68,.14,-1.985,3.12,.13,.51,"#6c5742");
    m.box(.68,.229,-1.94,3.17,.064,.55,"#c7a27c");
    for(const x of [-.83,2.18])m.box(x,1.20,z+.24,.139,2.06,.183,"#6e523e");
    for(const yy of [.77,1.49])m.box(.69,yy,-2.018,2.91,.065,.32,"#896a4e");
    const profile=[[.090,0,"#786d5a"],[.105,.023,"#caad82"],[.13,.15,"#e3cda7"],
      [.133,.161,"#f1e0b9"],[.113,.165,"#e1caa5"],[.105,.12,"#978575"]];
    for(const [x,y,k] of [[-.48,.805,.78],[-.17,.805,.82],[.17,.805,.85],[-.48,1.525,.65],[-.17,1.525,.65],[.16,1.525,.66]]){
      ceramic(m,x,y,-1.975,k,profile,14);
      curve(m,[[x+.10*k,y+.12*k,-1.972],[x+.162*k,y+.13*k,-1.972],[x+.167*k,y+.066*k,-1.972],[x+.111*k,y+.056*k,-1.972]],.014*k,"#ccb994",6);
    }
    for(let j=0;j<4;j++){const x=.68+j*.32,w=.20+.015*(j%2),y=.804;
      ceramic(m,x,y,-2.01,1,[[w*.68,0,"#5d5b48"],[w*.75,.03,"#748171"],[w*.77,.24,"#9aa793"],
        [w*.62,.28,"#adc0a6"],[w*.65,.317,"#7b6a50"]],12);
      m.box(x,y+.148,-1.855,.124,.062,.015,"#ddd0ab");}
    }
    if(origin){
      // A coffee twig beside the design station shows opposite leaves and
      // ripening cherries, while leaving the two faces of the bag unobstructed.
      jar(m,1.66,.005,-.63,.64,false);branch(m,1.66,.386,-.63,.53,false,19);
      for(let i=0;i<7;i++){const u=(i-3)*.032;m.ball(1.68+u,.65+.037*Math.sin(i*1.6),-.60+u*.45,.032,.041,.03,
        ["#9f4e3c","#bd6747","#a8874f"][i%3],0);}
      timber(m,0,.004,.04,3.57,1.86,40,"#936f50");
    }else{
      // Tabletop light and an indigo maker's stripe make the two tables distinct.
      for(const xx of [-1.47,1.17]) for(let k=0;k<3;k++){
        const yy=.073,rr=.598+k*.012;
        stroke(m,Array.from({length:23},(_,i)=>[xx+rr*Math.cos(tau*i/22),yy,-.04+rr*Math.sin(tau*i/22)]),.006,"#92754e",true);
      }
      for(const [x,w] of [[-1.59,1.12],[2.73,.94]]){
        m.beam([x,2.56,-1.96],[x,1.83,-1.96],.013,"#615b49",6);
        ceramic(m,x,1.56,-1.96,w,[[.262,0,"#a69871"],[.28,.018,"#527263"],[.24,.077,"#6f8e78"],
          [.105,.232,"#44685a"],[.051,.26,"#6e7056"]],18);}
      branch(m,-2.45,-.60,-1.96,1.14,false,29);jar(m,-2.45,-.60,-1.96,.72,false);
    }
  }
  function skyline(m,x,y,z,w,h) {
    surface(m,1,3,(u,v)=>[[x+(u-.5)*w,y+(v-.5)*h,z],mix(rgb("#d9dfca"),rgb("#a7c3c3"),v)]);
    const random=rng(741);
    for(let i=0;i<16;i++){
      const u=i/16-.5,bw=.76*w/16,ht=h*(.18+random()*.34),xx=x+w*(u+.031),yy=y-h*.5+ht*.5;
      m.box(xx,yy,z+.015,bw,ht,.015,i%3?"#adbcb2":"#9fb2ad");
      if(i%3===0)for(let j=0;j<2;j++)m.box(xx+(j-.5)*bw*.47,yy,z+.026,bw*.095,ht*.79,.009,"#c4cdbd");
    }
  }
  function office(m) {
    if(!openBack) {
    const z=-2.31;m.box(0,1.25,z,10,3.81,.074,"#b5c2b0");
    skyline(m,-.31,1.24,z+.057,4.68,1.85);windowRails(m,-.31,1.24,z+.096,4.68,1.85,4,1,"#8b9f93");
    for(const xx of [-2.52,1.85]){
      for(let j=0;j<4;j++)m.box(xx,2.00-j*.095,z+.115,.55,.027,.072,"#c4caba");}
    }
    // Keyboard deck and touchpad are flush with the open laptop.
    for(let j=0;j<3;j++)for(let i=0;i<9;i++)m.box(-1.41+i*.053,.1385,-.36+j*.043,.044,.004,.033,"#596c65");
    m.box(-1.18,.139,-.206,.16,.003,.056,"#91a096");
    jar(m,1.96,-.60,-1.73,.93,false);branch(m,1.96,-.09,-1.73,1.08,false,43);
  }
  function coffeeCherry(m) {
    if(!openBack) {
    const z=-2.70;
    m.box(0,1.37,z,12,4.2,.09,"#7e876f");
    // This is a botanical study wall, with a magnified rendering of the
    // actual coffee plant. It is set behind the freestanding molecular model.
    const px=.07;
    view(m,"botany",px,1.43,z+.062,4.75,1.65);
    mould(m,px,1.43,z+.088,4.78,1.68,.063,"#8f7956");
    for(const side of [-1,1])m.box(px+side*2.53,1.24,z+.043,.15,3.4,.14,"#6f6951");
    }
    timber(m,0,.004,0,3.74,1.77,33,"#8b6c50");
  }
  function paperBird(m,x,y,z,s,base) {
    const p=(u,v,w)=>[x+s*u,y+s*v,z+s*w],body=p(0,0,0),tail=p(-.38,.08,-.17),head=p(.29,.11,0);
    m.tri(body,p(-.11,.34,-.26),tail,base);m.tri(body,p(-.33,.28,.25),tail,base);
    m.tri(body,head,p(.07,.04,.11),base);m.tri(head,p(.36,.09,0),p(.27,.16,.03),"#bd986a");
  }
  function nurseryBassinet(m,x,z) {
    // Empty teaching prop: linen, recessed pad, separate steel rails, castors.
    const metal="#8daba4",dark="#4f6964",w=1.18,d=.57;
    const y=-.13;
    for(const sx of [-1,1])for(const sz of [-1,1]){
      const px=x+sx*.46,pz=z+sz*.205;
      m.beam([px+sx*.035,-.48,pz],[px,y+.025,pz],.024,metal,8);
      m.cone(px+sx*.035,-.554,pz,.049,.045,.036,dark,10);
      m.ball(px+sx*.035,-.568,pz,.053,.042,.037,dark,1);
    }
    m.beam([x-.53,-.42,z],[x+.53,-.42,z],.018,metal,7);
    m.box(x,y,z,w,.075,d,"#6c9990");
    m.box(x,y+.050,z,w-.074,.056,d-.073,"#f3ebcf");
    const weave=(u,v)=>[[x+(u-.5)*1.04,y+.084+.012*Math.cos(v* Math.PI)+.009*Math.sin(u*9),z+(v-.5)*.455],
      mix(rgb("#c2c8b5"),rgb("#f3ecd9"),.60+.21*Math.cos(u*12-v*3)+.13*Math.cos(v*9))];
    surface(m,16,10,weave);
    m.ball(x-.375,y+.12,z,.20,.044,.20,"#e9e9d4",2);
    for(const sz of [-1,1]){
      const zz=z+sz*d*.49;
      const points=[[-.59,.165],[-.50,.223],[.50,.223],[.59,.165]].map(([dx,dy])=>[x+dx,y+dy,zz]);
      curve(m,points,.018,"#c2d4c9",8);
      for(let i=0;i<8;i++){const xx=x-.535+i*.151;
        m.beam([xx,y+.049,zz],[xx,y+.201,zz],.012,metal,6);
      }
    }
    for(const sx of [-1,1]){
      const px=x+sx*.58;
      m.beam([px,y+.108,z-d*.49],[px,y+.108,z+d*.49],.019,metal,8);
      m.beam([px,y+.165,z-d*.49],[px,y+.165,z+d*.49],.018,"#c2d4c9",8);
    }
  }
  function family(m) {
    if(openBack)return;
    const z=-2.31;
    m.box(0,1.10,z,9.7,3.62,.087,"#b7c8bf");
    skyline(m,.90,1.19,z+.064,2.97,1.64);windowRails(m,.90,1.19,z+.098,2.97,1.64,3,1,"#acc1b5");
    silk(m,-1.62,2.10,-1.56,2.52,1.56,1,true);
    nurseryBassinet(m,1.92,-1.46);
    m.box(2.78,.36,-2.213,1.56,.055,.082,"#79978b");
    m.box(2.78,.385,-2.152,1.12,.041,.133,"#d4decb");
    const x=.77,cy=1.54,cz=-1.76;
    curve(m,[[x,2.8,cz],[x,cy+.22,cz]],.008,"#aba389",5);
    curve(m,[[x-.48,cy+.13,cz-.02],[x,cy+.22,cz],[x+.47,cy+.14,cz+.05]],.014,"#af9879",6);
    for(const [dx,dy,co] of [[-.40,.26,"#c88b72"],[-.09,.56,"#dfbf78"],[.40,.35,"#81ada4"]]){
      curve(m,[[x+dx,cy+.15,cz],[x+dx,cy-dy,cz]],.005,"#beb09a",4);
      paperBird(m,x+dx,cy-dy,cz,.35,co);}
  }
  function pharmacy(m) {
    if(!openBack) {
    const z=-2.31;m.box(0,1.16,z,10.28,3.73,.09,"#a5bab0");
    for(const x of [-1.27,1.19]){
      m.box(x,1.14,z+.08,2.18,1.91,.13,"#d7ddd0");
      m.box(x,1.16,z+.16,1.99,1.67,.06,"#799388");
      for(const yy of [.45,.92,1.40])m.box(x,yy,z+.22,2.01,.039,.31,"#c3d0be");
      for(let j=0;j<2;j++)for(let i=0;i<4;i++){
        const xx=x+(i-1.5)*.45,y=.50+j*.475;
        m.box(xx,y+.123,z+.24,.24+(i%2)*.072,.241,.18,["#dedcc0","#c8d1ba","#e5d4b1","#abbbab"][(i+j)%4]);
        m.box(xx,y+.140,z+.335,.160,.055,.009,"#f1edda");m.box(xx,y+.076,z+.335,.11,.014,.009,"#91a69a");}
    }
    }
    // A thin tray lip and gauge lines anchor the pale paperwork against
    // the dispensing counter while leaving the movable receipt visible.
    for(const sign of [-1,1])m.box(0,.022,-.18+sign*.785,4.39,.015,.026,"#9bb2a5");
  }
  function cabinet(m) {
    if(openBack)return;
    const z=-1.025;
    const dark=rgb("#344e45"),light=rgb("#a69b6a");
    for(const x of [-1.61,0,1.61]){
      // Each recess has a curved fall of light on velvet and a narrow lip.
      surface(m,16,10,(u,v)=>{const w=.17+(1-v)*.55,fall=Math.exp(-Math.pow(u-.43,2)/(w*w))*Math.pow(v,.59);
        return [[x+(u-.5)*1.51,.13+v*1.61,z],mix(dark,light,Math.min(.88,fall*.85))];});
      mould(m,x,.947,z+.017,1.55,1.66,.032,"#907a52");
      m.box(x,1.796,z+.024,1.58,.045,.094,"#b29a68");
      m.box(x,1.755,z+.072,.30,.022,.14,"#c1ad7d");m.box(x,1.735,z+.075,.204,.015,.103,"#e9d1a1");
      for(const sx of [-1,1])acanthus(m,x+sx*.68,1.60,z+.035,.22,sx);
    }
    for(const xx of [-2.59,-.806,.806,2.59])m.box(xx,.947,z+.032,.051,1.80,.074,"#8b7051");
    for(const yy of [.052,1.83])m.box(0,yy,z+.05,5.31,.044,.084,"#b39765");
  }
  // Soft ambient contact and window light are sampled in world space. The
  // floor stays continuous under moving people and furniture at every orbit.
  const groundLevels={teaRoom:-1.04,london:-1.11,customs:-1.13,aftermath:-1.13,canton:-1.18,
    assam:-1.13,origin:-1.14,coffeeCherry:-1.13,family:-.615,pharmacy:-.64,office:-.605,
    hall:-.38,kyoto:-.275,cafe:-.615};
  function carpet(m,y){
    const x=0,z=.14,w=6.42,h=3.98;
    const dark=rgb("#67434a"),lit=rgb("#945e5c"),shadow=rgb("#583f42");
    const P=(u,v,dy=0)=>[x+w*(u-.5),y+dy,z+h*(v-.5)];
    surface(m,22,14,(u,v)=>{const d=Math.exp(-((u-.49)**2/.075+(v-.52)**2/.105));
      return [P(u,v),mix(mix(dark,lit,u*.51+v*.27),shadow,d*.57)];});
    for(const [margin,t,co] of [[.014,.013,"#bc986c"],[.024,.007,"#d6b88a"],[.073,.017,"#a68e69"],[.083,.007,"#c3a479"]]){
      const a=margin,b=margin*(w/h);
      stroke(m,[P(a,b,.001),P(1-a,b,.001),P(1-a,1-b,.001),P(a,1-b,.001),P(a,b,.001)],t,co,true);
    }
    const colors=["#aa8564","#b1916a","#807863"];
    function flower(x,z,k){
      for(let i=0;i<6;i++){const a=i*tau/6,q=(d,s)=>[x+k*(d*Math.cos(a)-s*Math.sin(a)),y+.002,z+k*(d*Math.sin(a)+s*Math.cos(a))];
        rect(m,q(.02,0),q(.56,.15),q(1,0),q(.62,-.18),colors[i%3]);}
    }
    for(const side of [-1,1]){
      const edge=z+side*(h*.5-.21);
      for(let i=-11;i<=11;i++)flower(i*.259,edge,.066);
      for(let j=-6;j<=6;j++)flower(x+side*(w*.5-.24),z+j*.263,.060);
    }
    for(let j=-2;j<=2;j++)for(let i=-4;i<=4;i++){
      const cx=i*.57+(j%2)*.17,cz=z+j*.50;
      stroke(m,[[cx-.145,y+.002,cz],[cx,y+.002,cz-.082],[cx+.145,y+.002,cz],[cx,y+.002,cz+.082],[cx-.145,y+.002,cz]],
        .009,"#98735a",true);flower(cx,cz,.050);}
  }
  function floorCells(m,y,kind) {
    const contemporary=["family","pharmacy","office"].includes(kind),outdoor=kind==="kyoto",
      tile=kind==="teaRoom"||kind==="canton"||kind==="cafe",wood=!tile&&!contemporary&&!outdoor;
    const schemes={
      teaRoom:["#9a9c86","#bab6a0"],canton:["#99927e","#b8ad96"],kyoto:["#a4a38a","#b7b197"],
      cafe:["#ac9b80","#d0bda0"],family:["#b9c8be","#d5d7c5"],office:["#b3b3a1","#d3caaa"],
      pharmacy:["#b6c3b9","#c9d1bf"],assam:["#9a8664","#c9ad7d"],london:["#826957","#b39372"]
    };
    const [a,b]=(schemes[kind]||["#8e7a64","#bda58a"]).map(rgb);
    const rand=rng(kind.charCodeAt(1)*47);
    const floorY=y+.003;
    function tint(x,z,offset=0) {
      const shade=Math.exp(-((x+.02)**2/3.3+(z-.05)**2/.74));
      const light=Math.exp(-((x+2.91-z*.57)**2/.99+(z-.05)**2/8));
      return mix(a,b,Math.min(1,Math.max(0,.38+.11*Math.sin(x*.38-z*.55)+offset+.36*light-.29*shade)));
    }
    const width=12,depth=8;
    const roomWidth=roomsByFinish[kind]?33:width,roomDepth=roomsByFinish[kind]?33:depth;
    // Use the same continuous floor on both sides of the camera orbit.
    // The timber and stone accents fade into this base before their last row.
    surface(m,32,32,(u,v)=>{
      const x=(u-.5)*roomWidth,z=(v-.5)*roomDepth;
      return [[x,floorY,z],tint(x,z,0)];
    });
    if(contemporary){
      if(kind!=="office")for(const x of [-2.72,2.7])m.box(x,y+.004,0,.032,.001,8,"#a4b9ad");
      return;
    }
    if(wood||tile){
      const dw=wood?1.93:.77,dd=wood?.28:.55;
      for(let j=-Math.ceil(depth/dd/2);j<=Math.ceil(depth/dd/2);j++){
        const fz=j*dd,offset=(j%2)*dw*.49;
        for(let i=-Math.ceil(width/dw/2);i<=Math.ceil(width/dw/2);i++){
          const fx=i*dw+offset,inset=wood?.005:.011;
          const fade=Math.max(0,Math.min(1,(width*.5-Math.abs(fx))*.70,(depth*.5-Math.abs(fz))*.86));
          const shade=(rand()-.5)*(wood?.36:.18)*fade;
          const P=(dx,dz)=>{const x=fx+dx*dw,z=fz+dz*dd;return [[x,y+.005,z],tint(x,z,shade)];};
          patch(m,P(-.5+inset,-.5+inset),P(.5-inset,-.5+inset),P(.5-inset,.5-inset),P(-.5+inset,.5-inset));
          if(wood&&rand()>.71){const z=fz+(rand()-.5)*dd*.6;
            const sx=fx-dw*.34,ex=fx+dw*(rand()*.55-.13);
            stroke(m,[[sx,y+.006,z],[sx+.1,y+.006,z+.005],[ex,y+.006,z]],.006,"#968169",true);}
        }
      }
    }
    if(outdoor){for(let i=0;i<120;i++){
      const x=(rand()-.5)*8.9,z=(rand()-.5)*6.6,r=.009+rand()*.026;
      m.tri([x-r,y+.005,z],[x+r,y+.005,z-.30*r],[x,y+.006,z+r*.45],i%3?"#b3af95":"#9b9b83");}}
  }
  // The work table occupies the near bay of a larger room. Its working wall
  // can be cut away, but the surrounding architecture stays at the far end
  // of every line of sight, including a fully zoomed mobile orbit.
  const roomsByFinish = {
    london:"drawing", customs:"office1773", hall:"hall1773", aftermath:"office1773",
    teaRoom:"teahouse", canton:"hong", assam:"nursery", cafe:"cafe", origin:"cafe",
    coffeeCherry:"nursery", office:"studio", family:"clinic", pharmacy:"clinic", cabinet:"museum"
  };
  const finishes = {
    drawing: ["#809585","#53695b","#d4b680","#715749","#ad9578","#e2d5b6"],
    office1773: ["#b7ad91","#68796d","#a69873","#756149","#a39177","#e5dac3"],
    hall1773: ["#bfb093","#877660","#c2ac81","#74634f","#ac9070","#e9dec5"],
    teahouse: ["#bfb08c","#997a54","#b89a69","#6b513d","#b0ac94","#e4d4b2"],
    hong: ["#bfad8e","#957852","#ac956e","#6b5140","#b1a38b","#d8c7a6"],
    nursery: ["#aba98b","#8b8767","#b5a17a","#776953","#ae9874","#dad4ad"],
    cafe: ["#c8bc9e","#849386","#c0a47a","#7e6652","#b7a58a","#e5dcc5"],
    studio: ["#c4d0c3","#9daea0","#c1c7ae","#82958b","#c5c1a8","#e0e4d5"],
    clinic: ["#cad9cf","#a0b8af","#dbe0c9","#85a398","#c7cfc1","#e3e8dd"],
    museum: ["#758778","#5f7060","#aa9369","#695944","#ac987c","#d5d0b7"]
  };
  const historicalAsia = finish => ["teahouse","hong","nursery"].includes(finish);
  const institutional = finish => finish==="clinic" || finish==="studio";
  function doorBay(m,finish,windowBay=false) {
    const [plaster,panel,trim,wood,,ceiling] = finishes[finish];
    const w=1.25,h=2.18;
    // This component sits on the wall and faces inward; every relief layer
    // projects into the room instead of disappearing inside the wall.
    if (windowBay) {
      m.box(0,1.74,.059,1.87,1.43,.083,wood);
      surface(m,2,2,(u,v)=>[[-.86+u*1.72,1.11+v*1.26,.104],
        mix(rgb(institutional(finish)?"#a3bcb2":"#aaa991"),rgb(ceiling),v*.74+u*.09)]);
      windowRails(m,0,1.74,.137,1.71,1.25,historicalAsia(finish)?6:3,3,trim);
      if(historicalAsia(finish))sluice(m,0,1.73,.153,1.68,1.22);
      return;
    }
    m.box(0,h*.5,.036,w+.18,h+.10,.12,wood);
    m.box(0,h*.5,.12,w-.06,h-.09,.075,institutional(finish)?panel:wood);
    if(institutional(finish)){
      m.box(0,1.57,.163,.65,.45,.035,trim);
      m.box(0,1.57,.184,.565,.365,.022,"#a7c0b5");
      m.box(.409,.997,.187,.06,.26,.066,wood);
      m.box(0,.236,.173,w-.13,.31,.024,trim);
    }else if(historicalAsia(finish)){
      m.box(0,1.44,.167,.89,1.12,.027,plaster);
      windowRails(m,0,1.43,.191,.90,1.11,5,4,wood);
      for(const x of [-.29,0,.29]) m.box(x,.42,.171,.222,.58,.023,panel);
    }else{
      for(const x of [-.27,.27])for(const [y,height] of [[1.65,.65],[.945,.43],[.38,.40]]){
        m.box(x,y,.169,.419,height,.026,panel);
        mould(m,x,y,.183,.402,height-.026,.020,trim);
      }
      m.box(.41,.978,.181,.075,.15,.017,trim);
      m.ball(.412,1.012,.226,.038,.038,.033,trim,0);
    }
    m.box(0,h+.056,.105,w+.31,.091,.167,trim);
  }
  function faceTrim(m,x,y,z,w,h,b,tint) {
    const left=x-w/2,right=x+w/2,bottom=y-h/2,top=y+h/2;
    for(const [l,r,lo,hi] of [[left,right,bottom,bottom+b],[left,right,top-b,top],
        [left,left+b,bottom+b,top-b],[right-b,right,bottom+b,top-b]]) {
      rect(m,[l,lo,z],[r,lo,z],[r,hi,z],[l,hi,z],tint);
    }
  }
  function distantOpening(m,x,finish,glazed) {
    const [paint,panel,trim,wood,,light]=finishes[finish];
    const w=glazed?1.85:1.24,lo=glazed?.93:0,hi=glazed?2.38:2.20;
    const fill=glazed?mix(rgb(light),rgb("#91aba0"),.47):rgb(panel);
    const p=(u,v,z,c)=>[[x+u,v,z],c];
    patch(m,p(-w/2,lo,.085,fill),p(w/2,lo,.085,fill),p(w/2,hi,.085,fill),p(-w/2,hi,.085,fill));
    faceTrim(m,x,(hi+lo)/2,.094,w,hi-lo,.068,wood);
    if(glazed){
      for(const k of [-.25,0,.25])rect(m,[x+w*k,lo,.10],[x+w*k+.025,lo,.10],
        [x+w*k+.025,hi,.10],[x+w*k,hi,.10],trim);
      m.box(x,(hi+lo)/2,.106,w,.027,.029,trim);
    }else{
      if(institutional(finish)){
        faceTrim(m,x,1.58,.104,.60,.44,.04,light);
      }else{
        for(const y of [.52,1.53])faceTrim(m,x,y,.103,w-.32,y<1?.59:.84,.026,trim);
      }
      m.box(x+.41,1.0,.126,.058,.14,.045,trim);
    }
  }
  function receptionWall(m,finish,width,height,sideReturns=false) {
    const [basePaint,panel,trim,wood,,ceiling] = finishes[finish];
    const joinDrawingRoom=sideReturns&&finish==="drawing";
    const plaster=joinDrawingRoom?"#4c7066":basePaint;
    const lowBar=joinDrawingRoom?2.02:institutional(finish)?.94:historicalAsia(finish)&&sideReturns?1.45:1.16;
    const cornice=joinDrawingRoom?3.34:2.94;
    const z=0;
    const point=(x,y,shade)=>[[x,y,z],rgb(shade)];
    // Paint fades a little nearer the floor; a darker skirting board seats it.
    patch(m,point(-width/2,0,panel),point(width/2,0,panel),
      point(width/2,height,plaster),point(-width/2,height,plaster));
    rect(m,[-width/2,lowBar,.009],[width/2,lowBar,.009],[width/2,height,.009],[-width/2,height,.009],plaster);
    for(const [y,thick,depth,ink] of [[.062,.124,.064,wood],[lowBar-.047,.069,.071,panel],
        [lowBar+.012,.038,.080,trim],[cornice,.054,.055,trim],[cornice+.075,.085,.085,ceiling]])
      m.box(0,y,.033,width,thick,depth,ink);
    const classic=finish==="drawing"||finish==="museum"||finish==="hall1773";
    const pitch=classic?1.62:2.12;
    const bays=Math.max(1,Math.floor((width-.26)/pitch));
    const spacing=(width-.15)/bays;
    for(let i=0;i<bays;i++){
      const x=(i+.5)*spacing-width*.5+.075;
      if (classic) {
        const frame=sideReturns?mould:faceTrim;
        const panelY=joinDrawingRoom?1.48:.62;
        frame(m,x,panelY,.057,spacing-.20,joinDrawingRoom?.66:.78,.032,trim);
        if(sideReturns && i%2===0){
          mould(m,x,cornice-.62,.036,spacing-.26,.99,.024,trim);
          rosette(m,x,cornice-.64,.057,.102,"#ab9b75");
        }
      }else if(historicalAsia(finish)){
        m.box(x,1.49,.059,.092,2.98,.099,wood);
        m.box(x+.33,.61,.039,.47,.80,.048,panel);
      }else if(institutional(finish)){
        if(i%2===0)m.box(x,.64,.043,.030,.91,.029,panel);
      }else{
        m.box(x,.61,.046,.038,.86,.053,wood);
      }
    }
    // At arm's-length portrait angles the near returns are prominent. Place
    // a different opening in the two bays to avoid a mirrored stage set.
    if(sideReturns){
      repeat(m,item("architectural door/"+finish,b=>doorBay(b,finish)),width*.21,0,.076);
      repeat(m,item("architectural window/"+finish,b=>doorBay(b,finish,true)),-width*.19,0,.074);
    }else{
      for(const x of [-.33,-.10,.15,.36])distantOpening(m,x*width,finish,x>-.15&&x<.26);
    }
  }
  function enclose(m,kind,level) {
    const finish=roomsByFinish[kind];
    if(!finish)return;
    // Largest close camera radius is < 14 metres, including phone portrait,
    // label-distance and maximum zoom. The 16.5-metre perimeter is passive
    // scenery and can never come between the inspecting camera and evidence.
    const span=33, half=span/2, height=11;
    const ceiling=finishes[finish][5];
    const shell = item("perimeter/"+finish,b=>receptionWall(b,finish,span,height));
    repeat(m,shell,0,level,-half);
    repeat(m,shell,0,level,half,1,Math.PI);
    repeat(m,shell,-half,level,0,1,Math.PI/2);
    repeat(m,shell,half,level,0,1,-Math.PI/2);
    m.box(0,level+height+.06,0,span+.1,.12,span+.1,ceiling);
    // Continue the working wall around the side of a portrait subject. These
    // short wall sections are part of the same cutaway group as the centre.
    if(!openBack){
      const inner=kind==="cabinet"?2.73:4.55, width=half-inner;
      const wing=item("return/"+finish+"/"+width,b=>receptionWall(b,finish,width,4.59,true));
      for(const s of [-1,1]){
        repeat(m,wing,s*(inner+width*.5),level,-2.215);
        m.box(s*inner,level+1.65,-2.14,.115,3.30,.14,finishes[finish][3]);
      }
    }
  }
  function groundDetails(m,kind){
    const y=(typeof NarrativeTable!=="undefined"?NarrativeTable.floorLevel?.(kind):null)??groundLevels[kind]??-1.10;
    if(!(kind in groundLevels)&&!roomsByFinish[kind])return;
    floorCells(m,y,kind);
    if(kind==="london")carpet(m,y+.012);
    if(kind==="teaRoom"){
      // Slender bamboo strips and a darker binding under the kettle.
      const cx=.40,cz=.18,w=1.35,d=.76;
      m.box(cx,-.007,cz,w,.014,d,"#766b49");
      for(let i=0;i<27;i++)m.box(cx+w*((i+.5)/27-.5),-.001,cz,w/27-.005,.008,d-.007,
        ["#a68e60","#b29a6b","#b99f6d","#ad9465"][i%4]);
      for(const sign of [-1,1])m.box(cx,.005,cz+sign*d*.412,w,.004,.014,"#766b48");
    }
  }
  const closeSets={teaRoom,london,kyoto,dock:shipping,customs,hall,aftermath,canton,assam,coffeeCherry,cafe:m=>cafeBar(m),
    origin:m=>cafeBar(m,true),office,family,pharmacy,cabinet};
  function dress(mesh,kind,marks={}) {
    // The customs room uses one authored set; the older duplicate rails obscured the clerk.
    if(kind==="customs")return;
    const build=closeSets[kind];if(!build)return;
    const night=kind==="dock"&&!!marks.night;
    const data=item("close/"+kind+"/"+night+"/"+openBack,m=>{groundDetails(m,kind);build(m,night);});
    mesh.appendPacked(data);
    if(kind==="kyoto" && typeof StudioKyotoSet!=="undefined")StudioKyotoSet.draw(mesh);
    if(kind==="cabinet"){
      const order=Array.isArray(marks.objectOrder)&&marks.objectOrder.length===3?marks.objectOrder:["tea","coffee","medical"];
      const active=order.indexOf(marks.selectedObject);
      if(active>=0){
        const x=(active-1)*1.6;
        // Raised brass rail and lit front plaque remain visible as the selected
        // object is turned; the non-selected artifacts retain their own poses.
        const metal="#d8ad66",lit="#f3d89b";
        for(const sign of [-1,1]){
          mesh.box(x+sign*.621,.111,.12,.027,.025,.918,metal);
          mesh.box(x,.111,.12+sign*.449,1.22,.025,.026,metal);
        }
        mesh.box(x,.062,.635,.552,.091,.031,"#8e6940");
        mesh.box(x,.065,.654,.488,.053,.010,lit);
        for(const dx of [-.239,.239])mesh.ball(x+dx,.065,.662,.014,.014,.009,"#6d5a39",0);
      }
    }
    if(!roomsByFinish[kind])return;
    const level=(typeof NarrativeTable!=="undefined"?NarrativeTable.floorLevel?.(kind):null)??groundLevels[kind]??-1.10;
    const room=item("room shell/"+kind+"/"+level+"/"+openBack,m=>enclose(m,kind,level));
    // These remote walls and the ceiling enclose the camera. The local sun
    // map covers the people and table; a distant ceiling would shadow its
    // entire 6 m square and project a false edge of darkness onto the floor.
    mesh.shadowVertices=mesh.vertexCount;
    mesh.appendPacked(room);
  }
  function riverQuay(m) {
    // Factories and hongs line the opposite bank as physical buildings;
    // the horizon continues around both ends of the counting house.
    m.box(12,-.05,-15.9,67,.64,1.35,"#938e77");
    const rand=rng(3343);
    for(let i=0;i<15;i++){
      const x=-18+i*4.16,z=-17.14-.92*rand(),w=3.34+rand()*.67,ht=1.23+.55*rand();
      m.box(x,ht*.51+.1,z,w,ht,1.85,["#c3b597","#b9ae91","#bfb199"][i%3]);
      const roof=(a,side,edge)=>[x+a*w,ht+.08+(edge?0:.49),z+side*(edge?1.08:0)];
      for(const side of [-1,1])rect(m,roof(-.55,side,true),roof(.55,side,true),roof(.55,side,false),roof(-.55,side,false),"#79867b");
      for(let j=0;j<5;j++)m.box(x+w*((j+.5)/5-.5),ht*.62+.08,z+.931,.23,.46,.022,"#919b87");
    }
    const x=9.73,z=-10.50;
    const profile=[[-2.35,.53,.05],[-1.68,.25,.42],[-.38,.11,.61],[1.26,.17,.55],[2.27,.58,.08]];
    for(const side of [-1,1]){
      const p=(row,h)=>[x+row[0],row[1]-.41+h*.46,z+side*row[2]*(.36+.65*h)];
      for(let i=1;i<profile.length;i++){
        rect(m,p(profile[i-1],0),p(profile[i],0),p(profile[i],1),p(profile[i-1],1),"#827052");
        m.beam(p(profile[i-1],1),p(profile[i],1),.034,"#a3916e",5);}
    }
    const mast=x+.18;
    m.beam([mast,.03,z],[mast-.16,3.61,z],.048,"#7a714e",7);
    const sail=(u,v)=>[[mast-1.17+u*(2.01-.36*v)+v*.39, .67+2.49*v+.37*(1-u)*v,
      z+.20*Math.sin(u*Math.PI)*Math.sin(v*Math.PI)],mix(rgb("#a98c62"),rgb("#d7bd85"),.25+.47*u+.15*Math.sin(v*6))];
    surface(m,6,7,sail);
    for(let j=0;j<=6;j++){const v=j/6;
      curve(m,[sail(0,v)[0],sail(.5,v)[0],sail(1,v)[0]],.022,"#93835c",5);}
    curve(m,[[x-1.74,.25,z+.22],[mast-.1,3.41,z],[x+1.68,.24,z+.29]],.013,"#807d65",4);
  }
  function wide(m,kind) {
    if(kind==="london"){
      for(const cx of [4.88,19.18]){
        for(const side of [-1,1])silk(m,cx+side*1.84,4.93,.57,3.42,.81,side);
      }
      for(const xx of [10.57,13.43])acanthus(m,xx,4.35,.63,.58,xx<12?-1:1);
      for(const xx of [1.30,8.45,15.50,22.69])rosette(m,xx,4.48,.19,.20,"#c6a36b");
    }else if(kind==="kyoto"){
      const a=item("shelter foliage",b=>branch(b,0,0,0,1,true,382));
      repeat(m,a,1.96,0,3.18,1.62,-.25);repeat(m,a,6.28,0,2.66,1.27,1.3);
      jar(m,5.78,.26,3.04,.61,false);
      for(let i=0;i<3;i++)reedPanel(m,2.52+i*.65,.05,3.51,.64,.39);
    }else if(kind==="garden"){
      for(const [xx,zz,k] of [[17.35,3.22,.88],[21.61,2.96,1.04]]){jar(m,xx,.013,zz,k,false);branch(m,xx,.52*k,zz,k*.62,true,29);}
      for(const [xx,zz] of [[5.85,8.22],[8.75,7.54],[15.04,6.28]])branch(m,xx,0,zz,.51,false,Math.round(xx*7));
    }else if(kind==="customs"){
      for(const xx of [2.3,21.6]){harbour(m,xx,3.18,.618,2.16,2.49);windowRails(m,xx,3.18,.664,2.16,2.49,3,3,"#8b9079");}
    }else if(kind==="teaRoom"){
      const data=item("tea arch exterior",b=>sluice(b,0,0,0,1.77,1.87));
      for(const xx of [1.68,5.70,18.3,22.3])repeat(m,data,xx,2.72,.62,1.2);
      orchid(m,3.19,1.04,4.09,.80);
    }else if(kind==="assam"){
      for(let i=0;i<9;i++)branch(m,1.31+i*2.65,.13,-.47+.24*Math.sin(i),.80+(i%3)*.15,false,i+62);
    }else if(kind==="canton"){
      riverQuay(m);
    }else if(kind==="cafe"){
      for(const [x,z] of [[20.4,5.32],[20.48,8.52]]){jar(m,x,1.25,z,.59,true);branch(m,x,1.62,z,.39,true,39);}
    }else if(kind==="ward"){
      for(const [xx,yy] of [[5.36,2.78],[5.75,2.97],[6.06,2.83]])paperBird(m,xx,yy,1.67,.32,"#e4c6a0");
    }
  }
  function reedPanel(m,x,y,z,w,h) {
    m.box(x,y+h*.5,z,w,h,.051,"#a29365");
    for(let i=0;i<12;i++){const xx=x+w*((i+.5)/12-.5);m.beam([xx,y,z+.035],[xx,y+h,z+.035],.010,"#b8a579",4);}
    for(const yy of [.11,.85])m.box(x,y+yy*h,z+.054,w,.025,.027,"#877a56");
  }
  return {dress,wide,isRear,setAngle,get openBack(){return openBack;}};
})();
