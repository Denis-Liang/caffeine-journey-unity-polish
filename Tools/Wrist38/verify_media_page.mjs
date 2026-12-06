import {spawn} from "node:child_process";
import {createHash} from "node:crypto";
import {mkdtemp, mkdir, readFile, realpath, rm, writeFile} from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import {pathToFileURL} from "node:url";
import {setTimeout as sleep} from "node:timers/promises";

const [pagePath, output, browserPath, expectedButtons="36"] = process.argv.slice(2);
if (!browserPath) throw new Error("Expected index.html, output JSON and path to a Chromium executable");
if (!/^[1-9]\d*$/.test(expectedButtons)) throw new Error("Expected a positive bookmark count");
const page = await realpath(pagePath);
const tempDir = await realpath(os.tmpdir());
const profile = await mkdtemp(path.join(tempDir, "cj-wrist-review-"));
const browser = spawn(browserPath, ["--headless=new", "--disable-gpu", "--mute-audio",
  "--no-first-run", "--disable-background-networking", "--remote-debugging-port=0",
  "--user-data-dir=" + profile, pathToFileURL(page).href], {stdio:"ignore", windowsHide:true});
const closed = new Promise(resolve => browser.once("exit", resolve));
let socket;
try {
  let target;
  for (let i=0; i<100 && !target; i++) {
    try {
      const port = (await readFile(path.join(profile,"DevToolsActivePort"),"utf8")).split("\n")[0].trim();
      const pages = await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
      target = pages.find(p=>p.type==="page" && p.url===pathToFileURL(page).href);
    } catch { /* Chromium writes its port file before opening the tab. */ }
    if (!target) await sleep(100);
  }
  if (!target) throw new Error("Offline review did not open");
  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.addEventListener("open",resolve,{once:true});socket.addEventListener("error",reject,{once:true});});
  const callbacks = new Map();let id=0;
  socket.addEventListener("message",event=>{
    const response=JSON.parse(event.data);
    if (callbacks.has(response.id)) {callbacks.get(response.id)(response);callbacks.delete(response.id);}
  });
  function rpc(method,params={}) {
    return new Promise(resolve=>{const token=++id;callbacks.set(token,resolve);socket.send(JSON.stringify({id:token,method,params}));});
  }
  const inspect = async (count) => {
    const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
    const poll=async test=>{for(let i=0;i<220;i++){if(test())return;await sleep(25);}throw Error("Media seek timed out");};
    await poll(()=>document.querySelectorAll("button[data-seek]").length===count);
    const cameras=[...document.querySelectorAll("nav a")].map(a=>a.hash.slice(1));
    const rows=[];
    for (const camera of cameras) {
      if (!document.getElementById(camera)) throw Error(camera);
      const film=document.getElementById("film-"+camera);
      await poll(()=>film.readyState>=1||film.error);
      if (film.error || !film.duration) throw Error(camera+" could not decode H.264");
      for (const button of document.querySelectorAll('[data-film="film-'+camera+'"]')) {
        button.click();
        const wanted=Number(button.dataset.seek);
        await poll(()=>!film.seeking && film.readyState>=2 && Math.abs(film.currentTime-wanted)<.011);
        rows.push({camera,label:button.innerText,requested:wanted,reached:film.currentTime});
      }
    }
    return {title:document.title,userAgent:navigator.userAgent,cameras,bookmarks:rows};
  };
  let reply;
  for(let attempt=0;attempt<4;attempt++){
    reply=await rpc("Runtime.evaluate",{expression:"("+inspect.toString()+")("+Number(expectedButtons)+")",awaitPromise:true,returnByValue:true});
    // Chromium can expose the target while it is still replacing its initial blank document.
    if(!reply.error || !/context was destroyed|cannot find context/i.test(reply.error.message))break;
    await sleep(150);
  }
  if (reply.error||reply.result.exceptionDetails) throw Error(JSON.stringify(reply.error||reply.result.exceptionDetails));
  const result=reply.result.result.value;
  result.htmlSHA256=createHash("sha256").update(await readFile(page)).digest("hex");
  await mkdir(path.dirname(path.resolve(output)),{recursive:true});
  await writeFile(output,JSON.stringify(result,null,2)+"\n");
  console.log(result.cameras.length+" videos / "+result.bookmarks.length+" real seek positions");
  socket.send(JSON.stringify({id:++id,method:"Browser.close"}));
} finally {
  if(socket) socket.close();
  await Promise.race([closed,sleep(2000)]);
  if(browser.exitCode===null){browser.kill();await Promise.race([closed,sleep(2000)]);}
  const resolved=await realpath(profile);
  if (path.dirname(resolved)!==tempDir || !path.basename(resolved).startsWith("cj-wrist-review-")) throw Error(resolved);
  await rm(resolved,{recursive:true,force:true,maxRetries:3,retryDelay:150});
}
