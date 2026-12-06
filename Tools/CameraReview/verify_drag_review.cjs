// Exercise the actual offline file page through the shared Chromium verification host.
module.exports = evaluate => evaluate(`(async () => {
    const sections=Array.from(document.querySelectorAll('nav button')), results=[];
    if(sections.length!==15 || document.querySelectorAll('#rooms button').length!==11)
        throw Error('Wrong number of guided and station sections');
    async function waitFor(test,message) {
        for(let i=0;i<160;i++){if(test())return;await new Promise(resolve=>setTimeout(resolve,35))}
        throw Error(message);
    }
    for(const tab of sections) {
        tab.click();const player=document.getElementById('film');
        const keys=Array.from(document.querySelectorAll('#choices button'),b=>b.textContent),movies=[],pictures=[];
        for(const key of keys) {
            Array.from(document.querySelectorAll('#choices button')).find(b=>b.textContent===key).click();
            await waitFor(()=>!player.error && player.readyState>=2 && player.videoWidth===1920 && player.duration>0,'Cannot play '+player.src);
            const src=player.getAttribute('src'),matched=src.endsWith('Matched.mp4');
            if(player.videoHeight!==(matched?614:1080))throw Error('Unexpected dimensions for '+src);
            const tracks=[];
            for(const t of player.querySelectorAll('track')){
                t.track.mode='hidden';await waitFor(()=>t.track.cues?.length>3,'Captions missing');
                tracks.push({language:t.srclang,cues:t.track.cues.length});
            }
            if(src.endsWith('Controls/drag-controls-1080p30.mp4') && tracks.map(t=>t.language).join(',')!=='zh,en')
                throw Error('Both caption tracks are required');
            movies.push({file:src,seconds:player.duration,width:player.videoWidth,height:player.videoHeight,tracks});
        }
        for(const a of document.querySelectorAll('#stills a')){
            const image=new Image();image.src=a.href;await image.decode();
            if(image.naturalWidth!==1920||image.naturalHeight!==1080)throw Error('Invalid still '+a.href);
            pictures.push(a.getAttribute('href'));
        }
        if(tab.closest('#rooms') && pictures.length!==3)throw Error('Missing source station images');
        results.push({section:tab.textContent,movies,pictures});
    }
    const total=results.reduce((a,r)=>a+r.movies.length,0), photos=results.reduce((a,r)=>a+r.pictures.length,0);
    if(total!==26 || photos!==33)throw Error('Incomplete review media '+total+'/'+photos);
    return {passed:true,playableFilms:total,stationStills:photos,rows:results};
})()`);

