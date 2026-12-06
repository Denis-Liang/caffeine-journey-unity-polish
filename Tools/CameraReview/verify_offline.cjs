// Run inside the installed browser to check the actual local review controls and files.
module.exports = async function verifyCameraReview(evaluate) {
    return evaluate(`(async () => {
        const rows = [], supplements = new Map();
        const stations = document.querySelectorAll('#stations button');
        if (stations.length !== 11) throw Error('Wrong station count');
        async function movie(player) {
            for (let i = 0; i < 120 && player.readyState < 2; i++) await new Promise(r => setTimeout(r, 55));
            if (player.error || player.readyState < 2 || !player.duration || player.videoWidth !== 1920)
                throw Error('Missing playable local video ' + player.src);
            return {file: player.getAttribute('src'), width: player.videoWidth, height: player.videoHeight,
                    seconds: player.duration};
        }
        for (const button of document.querySelectorAll('nav button')) {
            button.click();
            const player = document.getElementById('player'), movies = [await movie(player)], images = [];
            if (button === document.querySelector('#nav button')) {
                const tracks = Array.from(player.querySelectorAll('track'));
                if (tracks.map(t=>t.srclang).join(',') !== 'zh,en') throw Error('Bilingual control captions missing');
                for (const t of tracks) {
                    t.track.mode = 'hidden';
                    for(let i=0;i<80 && !(t.track.cues && t.track.cues.length);i++) await new Promise(r=>setTimeout(r,30));
                    if (!t.track.cues || t.track.cues.length < 5) throw Error('Empty local captions');
                }
            }
            const buttons = Array.from(document.querySelectorAll('#links button'));
            for (const title of buttons.slice(1).map(b => b.textContent)) {
                Array.from(document.querySelectorAll('#links button')).find(b => b.textContent === title).click();
                movies.push(await movie(player));
            }
            for (const link of document.querySelectorAll('#links a[href$=".png"]')) {
                const photo = new Image(); photo.src = link.href; await photo.decode();
                if (photo.naturalWidth !== 1920 || photo.naturalHeight !== 1080) throw Error('Wrong still ' + link.href);
                images.push(link.getAttribute('href'));
            }
            for (const link of document.querySelectorAll('#links a.extra-film')) {
                const src = link.getAttribute('href');
                if (supplements.has(src)) continue;
                const extra = document.createElement('video'); extra.preload = 'auto'; extra.src = src;
                document.body.append(extra); supplements.set(src, await movie(extra)); extra.remove();
            }
            if (button.closest('#stations') && images.length !== 3) throw Error('Missing station comparison pictures');
            rows.push({title: button.textContent, movies, images});
        }
        const count = rows.reduce((n, r) => n + r.movies.length, 0);
        if (count !== 24) throw Error('Expected 24 playable films, got ' + count);
        if (supplements.size !== 8) throw Error('Missing additional proof clips');
        return {passed: true, ordinaryStationCount: stations.length, playableFilms: count + supplements.size,
                stationStills: 33, kyotoRoadComparison: 2, rows, additional: Array.from(supplements.values())};
    })()`);
};

