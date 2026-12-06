// Exercise the exported offline booklet in a separate headless browser profile.
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const {spawn} = require("node:child_process");
const {pathToFileURL} = require("node:url");
const [page, output, browser] = process.argv.slice(2);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "cj-art-booklet-"));
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
const proc = spawn(browser, ["--headless=new","--disable-gpu","--no-first-run","--disable-background-networking",
    "--remote-debugging-address=127.0.0.1","--remote-debugging-port=0","--user-data-dir="+profile,
    pathToFileURL(path.resolve(page)).href], {windowsHide:true,stdio:"ignore"});
let ws;
async function waitFor(fn, name) {
    for(let attempt=0;attempt<100;attempt++){
        try {const value=await fn();if(value)return value;} catch{}
        await delay(100);
    }
    throw Error("Timed out waiting for "+name);
}
(async()=>{
    const port=await waitFor(()=>fs.readFileSync(path.join(profile,"DevToolsActivePort"),"utf8").split(/\r?\n/)[0],"browser");
    const list=await (await fetch("http://127.0.0.1:"+port+"/json/list")).json();
    const target=list.find(t=>t.type==="page" && t.url.startsWith("file:"));
    ws=new WebSocket(target.webSocketDebuggerUrl);
    await new Promise(resolve=>ws.addEventListener("open",resolve,{once:true}));
    let id=0;const calls=new Map();
    ws.onmessage=msg=>{const value=JSON.parse(msg.data);if(calls.has(value.id)){calls.get(value.id)(value);calls.delete(value.id);}};
    const call=(method,params={})=>new Promise(resolve=>{calls.set(++id,resolve);ws.send(JSON.stringify({id,method,params}));});
    async function evaluate(expression){
        const r=await call("Runtime.evaluate",{expression,awaitPromise:true,returnByValue:true});
        if(r.error || r.result.exceptionDetails)throw Error(JSON.stringify(r.error||r.result.exceptionDetails));
        return r.result.result.value;
    }
    await waitFor(()=>evaluate("document.querySelectorAll('nav button').length >= 11"),"all station controls");
    if(await evaluate("Boolean(document.getElementById('film') && document.getElementById('rooms'))")){
        const report=await require('./CameraReview/verify_drag_review.cjs')(evaluate);
        fs.writeFileSync(output,JSON.stringify(report,null,2));
        console.log('Verified '+report.playableFilms+' 0.3.1 booklet films and '+report.stationStills+' station stills.');
        await call('Browser.close');return;
    }
    if(await evaluate("Boolean(document.getElementById('stations') && document.getElementById('links'))")){
        const report=await require('./CameraReview/verify_offline.cjs')(evaluate);
        fs.writeFileSync(output,JSON.stringify(report,null,2));
        console.log('Verified '+report.playableFilms+' playable local files and '+report.stationStills+' station stills.');
        await call('Browser.close'); return;
    }
    const rows=await evaluate(`(async()=>{
        const results=[];
        const detailLinks=Array.from(document.querySelectorAll('#kyoto-details a'));
        if(detailLinks.length!==4)throw Error('Expected four Kyoto contact frames');
        for(const link of detailLinks){
            const im=new Image();im.src=link.href;await im.decode();
            if(im.naturalWidth!==1920 || im.naturalHeight!==1080)throw Error('Invalid Kyoto contact frame');
        }
        async function ready(test){
            for(let i=0;i<100;i++){if(test())return;await new Promise(r=>setTimeout(r,40));}
            throw Error('Missing local media: '+document.getElementById('place').textContent);
        }
        for(const button of document.querySelectorAll('nav button')){
            button.click();
            const shots=document.getElementById('shot'),sizes=[];
            for(let i=0;i<shots.options.length;i++){
                shots.selectedIndex=i;shots.dispatchEvent(new Event('change'));
                await Promise.all([document.getElementById('before').decode(),document.getElementById('after').decode()]);
                for(const id of ['before','after']){
                    const im=document.getElementById(id);
                    if(im.naturalWidth!==1920 || im.naturalHeight!==1080)throw Error('Unexpected image dimensions');
                }
                sizes.push(shots.value);
            }
            const versions=document.getElementById('vsel'),movies=[];
            for(const opt of versions.options){
                versions.value=opt.value;versions.dispatchEvent(new Event('change'));
                const player=document.getElementById('player');
                await ready(()=>player.readyState>=1 && player.videoWidth===1920 && player.videoHeight===1080 && player.duration>0);
                movies.push({version:opt.value,duration:player.duration});
            }
            const split=document.getElementById('split');split.value=29;split.dispatchEvent(new Event('input'));
            if(document.getElementById('line').style.left!=='29%')throw Error('Comparison slider was not applied');
            results.push({station:button.dataset.key,shots:sizes,movies});
        }
        return results;
    })()`);
    fs.writeFileSync(output,JSON.stringify({passed:true,rows,scope:"11 station buttons, every paired image and four Kyoto contact frames at native size, view slider, both local H.264 files per station loaded through the installed browser."},null,2));
    console.log("Offline booklet loaded "+rows.length+" stations and "+rows.reduce((n,r)=>n+r.shots.length,0)+" matching image pairs.");
    await call("Browser.close");
})().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>{if(ws)ws.close();if(proc.exitCode===null)proc.kill();});

