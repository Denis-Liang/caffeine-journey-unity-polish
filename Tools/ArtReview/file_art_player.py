"""Identify every byte in the ordinary art-review player, including its mesh, texture and scene data."""
import argparse,hashlib,json
from pathlib import Path
def fingerprint(folder,output):
    if not (folder/'Caffeine Journey.exe').is_file():raise FileNotFoundError(folder)
    output.mkdir(parents=True,exist_ok=True)
    records={};total=0
    for path in sorted(folder.rglob('*')):
        relative=path.relative_to(folder)
        if not path.is_file() or any(p.endswith(('_DoNotShip','_BackUpThisFolder_ButDontShipItWithYourGame')) for p in relative.parts):continue
        before=path.stat()
        with path.open('rb') as data:digest=hashlib.file_digest(data,'sha256').hexdigest()
        after=path.stat()
        if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):raise RuntimeError('Player changed during hashing: '+str(relative))
        name=relative.as_posix();records[name]=digest;total+=before.st_size
    tree=hashlib.sha256()
    for name,digest in sorted(records.items()):tree.update(name.encode('utf8')+b'\x00'+bytes.fromhex(digest))
    lines=''.join(digest+'  '+name+'\n' for name,digest in sorted(records.items()))
    result=dict(fingerprintMethod='SHA-256 of sorted UTF-8 relative name, NUL, binary file SHA-256 for every distributable player file',treeSHA256=tree.hexdigest(),assetContainerSHA256=records['Caffeine Journey_Data/resources.assets'],assemblySHA256=records['Caffeine Journey_Data/Managed/Assembly-CSharp.dll'],fileCount=len(records),bytes=total)
    manifest=output/'player-files.sha256'
    if manifest.exists() and manifest.read_text(encoding='utf8')!=lines:raise RuntimeError('The reviewed player has changed since the retained manifest')
    manifest.write_text(lines,encoding='utf8')
    (output/'player-identity.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(str(folder.name),result['fileCount'],result['treeSHA256'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('player_directory',type=Path);p.add_argument('evidence',type=Path);a=p.parse_args();fingerprint(a.player_directory.resolve(),a.evidence.resolve())
