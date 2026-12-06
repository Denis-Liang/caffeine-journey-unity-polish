"""Store each intermediate video-only MP4 as a byte-exact delta against its retained, muxed Windows recording."""
import argparse
import hashlib
import json
import mmap
import os
import struct
import tempfile
import zlib
from pathlib import Path

ENTRY=struct.Struct("<BQI")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def compact(path):
    base=path.with_name("game.mp4");delta=path.with_name("picture-exact.delta")
    if not base.is_file() or delta.exists():
        return None
    cursor=0; instructions=[];payload=bytearray()
    def add(which,where,size):
        if instructions and instructions[-1][0]==which and instructions[-1][1]+instructions[-1][2]==where:
            instructions[-1][2]+=size
        else:instructions.append([which,where,size])
    with path.open("rb") as source, base.open("rb") as reference, mmap.mmap(reference.fileno(),0,access=mmap.ACCESS_READ) as data:
        def encode(block):
            nonlocal cursor
            size=len(block)
            idx=data.find(block,max(0,cursor-64),min(len(data),cursor+262144+size))
            if idx>=0:
                add(0,idx,size);cursor=idx+size
            elif size>256:
                mid=size//2;encode(block[:mid]);encode(block[mid:])
            else:
                add(1,len(payload),size);payload.extend(block)
        while block:=source.read(16384):
            encode(block)
    packed=zlib.compress(struct.pack("<I",len(instructions))+b"".join(ENTRY.pack(*entry) for entry in instructions)+payload,3)
    if len(packed)>path.stat().st_size*.45:
        return None
    tmp=delta.with_suffix(".partial")
    tmp.write_bytes(packed)
    expected=digest(path);actual=rebuild(base,tmp)
    if expected!=actual:raise ValueError(("Temporary capture differs on reconstruction",path))
    os.replace(tmp,delta)
    info=dict(original=path.name,originalBytes=path.stat().st_size,originalSHA256=expected,retainedVideo=base.name,
              retainedSHA256=digest(base),delta=delta.name,deltaBytes=len(packed),reconstructedSHA256=actual)
    path.with_name("picture-exact.json").write_text(json.dumps(info,indent=2))
    path.unlink()
    return info


def rebuild(base,delta,output=None):
    unpacked=zlib.decompress(delta.read_bytes())
    count=struct.unpack_from("<I",unpacked)[0]
    records=memoryview(unpacked)[4:4+count*ENTRY.size]
    literal=memoryview(unpacked)[4+count*ENTRY.size:]
    result=hashlib.sha256()
    with base.open("rb") as stream, mmap.mmap(stream.fileno(),0,access=mmap.ACCESS_READ) as data:
        for origin,offset,size in ENTRY.iter_unpack(records):
            fragment=data[offset:offset+size] if origin==0 else literal[offset:offset+size]
            if len(fragment)!=size:raise EOFError("Incomplete retained template")
            result.update(fragment)
            if output is not None:output.write(fragment)
    return result.hexdigest()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("location",type=Path)
    parser.add_argument("--restore",action="store_true",help="Restore one picture-exact.json into its original picture.mp4")
    a=parser.parse_args();root=a.location.resolve()
    if a.restore:
        info=json.loads(root.read_text());base=root.parent/info["retainedVideo"];delta=root.parent/info["delta"]
        if digest(base)!=info["retainedSHA256"]:raise ValueError("Wrong retained video")
        dest=root.parent/info["original"]
        with dest.open("xb") as out:
            if rebuild(base,delta,out)!=info["originalSHA256"]:raise ValueError(dest)
    else:
        safe=("cj034-ordinary-published-H","cj034-ordinary-published-J","cj034-ordinary-published-K","cj034-ordinary-published-M","cj034-final-foreground-M","cj034-final-ordinary-F")
        if root.parent!=Path(tempfile.gettempdir()).resolve() or root.name not in safe:raise ValueError(root)
        total=0
        for path in root.rglob("Window/picture.mp4"):
            if path.is_symlink() or not path.resolve().is_relative_to(root):raise ValueError(path)
            info=compact(path)
            if info:
                total+=info["originalBytes"]-info["deltaBytes"];print(path.parent.parent.name,info["originalBytes"],info["deltaBytes"],flush=True)
        print("Byte-exact temporary picture tracks recovered bytes",total,flush=True)

