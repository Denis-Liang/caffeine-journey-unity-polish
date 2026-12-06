"""File the exact release and baseline native pose surveys with their collision tables."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("run","survey","catalog","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--package",type=Path)
    args=parser.parse_args()
    run,survey,out=args.run.resolve(),args.survey.resolve(),args.output.resolve()
    read=lambda path: json.loads(path.read_text(encoding="utf-8-sig"))
    observed=read(run/"native-result.json")
    recorded=read(survey/"survey.json")
    session=read(run/"session.json")
    if observed["status"]!="pass" or session["exitCode"] or recorded["nodes"]!=101:
        raise ValueError("Incomplete route evidence")
    if recorded["poseCaptureSHA256"]!=digest(run/"poses.bin.gz") or recorded["unityMeshCatalogSHA256"]!=digest(args.catalog):
        raise ValueError("Survey was reconstructed from different inputs")
    outfile=Path(session["player"])
    assembly=outfile.parent/(outfile.stem+"_Data/Managed/Assembly-CSharp.dll")
    stamp={"player":str(outfile),"assemblySHA256":digest(assembly),"catalogSHA256":digest(args.catalog),
           "posesSHA256":recorded["poseCaptureSHA256"],"inputTraceSHA256":digest(run/"input-trace.tsv"),
           "recordedNativePoses":len((run/"coverage.tsv").read_text(encoding="utf-8-sig").splitlines())-1,
           "evaluatedPoses":recorded["checkedPoseCount"],"nativeSceneNodes":recorded["nodes"]}
    if args.package:
        zip_receipt=read(args.package)
        if stamp["assemblySHA256"]!=zip_receipt["assembly"]:raise ValueError("Player assembly mismatch")
        stamp["windowsZipSHA256"]=zip_receipt["sha256"]
    out.mkdir(parents=True,exist_ok=True)
    for name in ("survey.json","samples.tsv.gz","crossings.tsv.gz"):
        shutil.copyfile(survey/name,out/name)
    shutil.copyfile(run/"poses.bin.gz",out/"poses.bin.gz")
    with (run/"coverage.tsv").open("rb") as src,gzip.open(out/"all-sampled-frames.tsv.gz","wb") as dest:
        shutil.copyfileobj(src,dest)
    for suffix in (".statics.tsv",".joints.tsv"):
        sidecar=Path(str(args.catalog)+suffix)
        if sidecar.is_file():
            with sidecar.open("rb") as src,gzip.open(out/("catalog"+suffix+".gz"),"wb") as dest:
                shutil.copyfileobj(src,dest)
    (out/"proof.json").write_text(json.dumps(stamp,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    subprocess.run([sys.executable,str(Path(__file__).with_name("report_coverage.py")),str(out),str(out/"Stations.md")],check=True)


if __name__=="__main__":
    main()
