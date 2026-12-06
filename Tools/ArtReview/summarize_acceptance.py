"""Summarize two real packaged-player art reviews and verify the reported input/media/performance evidence."""
import argparse
import json
from pathlib import Path

from publish_stations import RANGES


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def summarize(root, media):
    identity = read(root / 'player-identity.json')
    route = read(root / 'Route/route-result.json')
    if route['status'] != 'pass' or route['completedSteps'] != 121 or len(route['recordTabs']) != 32:
        raise ValueError((root, 'Incomplete personal campaign'))
    ranges = read(root / 'Route/clip-times.json')
    if set(ranges) != set(RANGES):
        raise ValueError((root, 'Incomplete set of historical and scientific scenes'))
    films = read(root / 'Route/media-decoding.json')
    expected = {'Kyoto-continuous-1080p.mp4', *(row['filename'] for row in ranges.values())}
    if {r['file'] for r in films} != expected or {p.name for p in media.glob('*.mp4')} != expected:
        raise ValueError((media, 'Clip list differs from captured scenes'))
    for row in films:
        if row['resolution'] != [1920, 1080] or row['framesPerSecond'] != 30 or row['blackFrames']:
            raise ValueError((root, 'Decode check failed', row))
        if abs(row['seconds'] - row['audioSeconds']) > .12:
            raise ValueError((root, 'Audio and video duration differs', row))
    result = dict(playerTree=identity['treeSHA256'], routeSteps=route['completedSteps'], routeNodes=len(route['visited']),
                  archiveTabs=len(route['recordTabs']), pointerActions=route['pointerActions'], saveReloads=route['saveReloads'],
                  clips=len(films), decodedFrames=sum(f['decodedFrames'] for f in films), films=films, performance={})
    for lane in ('Kyoto','Historical'):
        folder = root / 'Performance' / lane
        session = read(folder / 'session.json')
        if session['exitCode'] or session['assemblySHA256'].lower() != identity['assemblySHA256'].lower():
            raise ValueError((folder, 'Unfinished performance run or different player code'))
        if lane == 'Kyoto' and session.get('physicalEnd') != 'kyotoRevisitEnd/archive':
            raise ValueError((folder, 'Kyoto archive was not observed'))
        if lane == 'Historical' and session.get('route') != 'pass':
            raise ValueError((folder, 'Personal campaign did not reach its acceptance condition'))
        frame = read(folder / 'frame-summary.json')
        timing = read(folder / 'chapter-timing.json')
        result['performance'][lane] = dict(frame['overall'], configuration=frame['configuration'],
                                           changes=timing.get('entry_interval_distribution'), worstMs=timing['all']['worst_ms'],
                                           peakDedicatedMiB=round(session['peak']['dedicatedBytes']/1048576,2),
                                           peakSharedMiB=round(session['peak']['sharedBytes']/1048576,2),
                                           peakResidentMiB=round(session['peak']['workingSetBytes']/1048576,2),
                                           startupToFrameTraceMs=session['startupToFirstFrameTraceMs'], processId=session['processId'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('comparison_media', type=Path)
    parser.add_argument('json_output', type=Path)
    args = parser.parse_args()
    data = {tag:summarize(args.evidence/tag,args.comparison_media/tag) for tag in ('0.1.0','0.2.0')}
    args.json_output.parent.mkdir(parents=True,exist_ok=True)
    args.json_output.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
