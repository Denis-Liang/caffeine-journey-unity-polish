// Check the v3.3 release HTML in an isolated, headless Chromium profile for source comparison only.
const fs=require("node:fs"),path=require("node:path"),os=require("node:os"),crypto=require("node:crypto"),cp=require("node:child_process");
const {pathToFileURL}=require("node:url");
const html=path.resolve(process.argv[2]),browser=process.argv[3];
const sha=crypto.createHash("sha256").update(fs.readFileSync(html)).digest("hex");
if(sha!=="47c49c75f7079cc2f2304e704b4ba5f8176cfe2ba34fb1f94b37dacf14cf5000")throw Error("Different HTML release");
const profile=fs.mkdtempSync(path.join(os.tmpdir(),"cj-v33-browser-"));
const proc=cp.spawn(browser,["--headless=new","--no-first-run","--disable-extensions","--disable-background-networking",
  "--remote-debugging-port=0","--user-data-dir="+profile,"--window-size=960,720","about:blank"],{stdio:"ignore",windowsHide:true});
const wait=t=>new Promise(resolve=>setTimeout(resolve,t));
async function until(test,msg) {let last;for(let i=0;i<100;i++){try{last=await test();if(last)return last;}catch{}await wait(200);}throw Error(msg);}
(async()=>{
 const port=await until(()=>fs.readFileSync(path.join(profile,"DevToolsActivePort"),"utf8").split(/\r?\n/)[0],"DevTools");
 const targets=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
 const ws=new WebSocket(targets.find(t=>t.type==="page").webSocketDebuggerUrl);
 await new Promise(resolve=>ws.addEventListener("open",resolve,{once:true}));
 let n=0;const pending=new Map();
 ws.onmessage=e=>{const v=JSON.parse(e.data);if(v.id&&pending.has(v.id)){pending.get(v.id)(v);pending.delete(v.id);}};
 const cmd=(method,params={})=>new Promise(resolve=>{const id=++n;pending.set(id,resolve);ws.send(JSON.stringify({id,method,params}));});
 async function evaluate(expression){let r=await cmd("Runtime.evaluate",{expression,returnByValue:true});if(r.result?.exceptionDetails)throw Error(JSON.stringify(r.result.exceptionDetails));return r.result?.result?.value;}
 await cmd("Page.navigate",{url:pathToFileURL(html).href});
 await until(()=>evaluate("document.querySelectorAll('#starts button').length===3"),"Cover failed");
 const version=await evaluate("document.querySelector('meta[name=application-version]').content");
 const entries=await evaluate("Array.from(document.querySelectorAll('#starts button'), e=>e.dataset.id)");
 const langs=async l=>await evaluate("document.querySelector('#app [data-language="+l+"]').click()");
 await langs("en");const thesisEn=await evaluate("document.querySelector('#thesis').innerText");
 await langs("zh");const thesisZh=await evaluate("document.querySelector('#thesis').innerText");
 const graph=JSON.parse(fs.readFileSync(path.join(__dirname,"../UnityRemake/Assets/Resources/JourneyGraph.json"),"utf8"));
 if(thesisEn!==graph.thesis.en||thesisZh!==graph.thesis.zh)throw Error("Thesis mismatch");
 const click=async key=>await evaluate("document.querySelector('[data-id="+key+"]').click()");
 await click("personal");
 const controls=()=>evaluate("Array.from(document.querySelectorAll('#actions button'),e=>e.dataset.id)");
 await until(async()=>(await controls()).includes("touchO"),"Personal start");
 const start=await controls();
 await click("touchO");await until(async()=>(await controls()).includes("revealBud"),"O");
 const oxygen=await evaluate("document.querySelector('#line').innerText");
 await click("touchN");await until(async()=>(await controls()).includes("touchO"),"N");
 const nitrogen=await evaluate("document.querySelector('#line').innerText");
 if(oxygen!==graph.nodes.find(n=>n.id==="carbonylStudy").line[0].zh ||nitrogen!==graph.nodes.find(n=>n.id==="nitrogenStudy").line[0].zh)throw Error("Atom notes mismatch");
 const out=path.join(__dirname,"../Evidence/Content/original-browser.json");
 fs.writeFileSync(out,JSON.stringify({source:"humanistic-studio-v3.3",releaseAssetId:826213402,sha256:sha,bytes:fs.statSync(html).size,
   version,entries,entryActions:start,checked:["cover:en","cover:zh","personal:molecule","touchO:carbonylStudy","touchN:nitrogenStudy"],browser:await evaluate("navigator.userAgent"),
   thesisEn,thesisZh,oxygen,nitrogen},null,2)+"\n");
 console.log("Original release cover, three mode entries, bilingual thesis and two atom observations matched.");
 await cmd("Browser.close");ws.close();
})().catch(err=>{console.error(err);process.exitCode=1;}).finally(()=>{if(proc.exitCode===null)proc.kill();});

