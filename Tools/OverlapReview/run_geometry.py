"""Run the Blender triangle audit in bounded workers and file the station/actor evidence."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("blender", "catalog", "poses", "out"):
        parser.add_argument(label, type=Path)
    parser.add_argument("--workers", type=int, default=2, choices=range(1,9))
    parser.add_argument("--phases", type=int, default=5)
    parser.add_argument("--nodes", nargs="+")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    audit = Path(__file__).with_name("mesh_survey.py")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    def run(shard):
        log = args.out / f"worker{shard:02}.log"
        command = [str(args.blender), "-b", "-t", "1", "--python-exit-code", "1",
                   "-P", str(audit), "--", str(args.catalog), str(args.poses), str(args.out),
                   "--phases", str(args.phases), "--shard", str(shard), "--shards", str(args.workers)]
        if args.nodes:
            command.extend(["--nodes", *args.nodes])
        with log.open("w", encoding="utf8") as stream:
            subprocess.run(command, check=True, stdout=stream, stderr=subprocess.STDOUT, env=env)
    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(run, range(args.workers)))
    stats = [json.loads((args.out / f"part{i:02}.json").read_bytes()) for i in range(args.workers)]
    coverage = Counter()
    node_actions = defaultdict(set)
    for kind in ("samples","crossings"):
        with gzip.open(args.out / (kind+".tsv.gz"), "wt", encoding="utf8", newline="") as output:
            writer = None
            for i in range(args.workers):
                with (args.out / f"part{i:02}-{kind}.tsv").open(encoding="utf8", newline="") as stream:
                    reader=csv.DictReader(stream, delimiter="\t")
                    if writer is None:
                        writer=csv.DictWriter(output, reader.fieldnames, delimiter="\t")
                        writer.writeheader()
                    for row in reader:
                        writer.writerow(row)
                        if kind=="samples":
                            node_actions[row["node"]].add(row["action"])
                        else:
                            coverage[row["kind"]] += 1
    broad=Counter()
    for s in stats:
        broad.update(s["broadPhasePairsChecked"])
    report = {"poseCaptureSHA256":sha(args.poses), "unityMeshCatalogSHA256":sha(args.catalog),
              "auditorSHA256":sha(audit), "phasesPerAction":args.phases,
              "checkedPoseCount":sum(s["samples"] for s in stats), "nodes":len(node_actions),
              "actorPaths":sorted({a for s in stats for a in s["actorPaths"]}),
              "triangulatedBroadPhasePairs":dict(broad),
              "crossingGroupsByKind":dict(coverage),
              "unmappedRenderers":sorted({a for s in stats for a in s["unmappedRenderers"]}),
              "ambiguousMeshSources":sorted({a for s in stats for a in s["ambiguousMeshSources"]}),
              "nodeActions":{n:sorted(actions) for n,actions in sorted(node_actions.items())}}
    report["catalogSidecars"]={suffix:sha(Path(str(args.catalog)+suffix)) for suffix in (".joints.tsv",".statics.tsv")
                               if Path(str(args.catalog)+suffix).is_file()}
    (args.out/"survey.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(args.out, report["nodes"], "nodes,", report["checkedPoseCount"], "poses,",len(report["actorPaths"]), "actors")


if __name__=="__main__":
    main()
