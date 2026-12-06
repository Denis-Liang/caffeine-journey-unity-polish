"""Compare the two reported staging problems using actual triangle crossings."""
import argparse
import csv
import gzip
import json
from pathlib import Path


def pair_summary(survey):
    with gzip.open(survey/"crossings.tsv.gz","rt",encoding="utf8",newline="") as stream:
        rows=list(csv.DictReader(stream,delimiter="\t"))
    def hits(node,action,actors,scenery,garments=None):
        matching=[r for r in rows if r["node"]==node and r["action"]==action and r["kind"]=="scene" and
                  any(s in r["actor"] for s in actors) and any(s in r["otherMesh"] for s in scenery) and
                  (garments is None or any(s in r["mesh"] for s in garments))]
        return {"meshPairs":len(matching),"peakTrianglePairsForOneMeshPair":max((int(r["maximumCrossingPairs"]) for r in matching),default=0),
                "observedMeshes":sorted({r["mesh"] for r in matching})}
    clothes=("Workwear","Garment","Apron","Tailoring","CrossCollar","CanvasApron","BoundCrossing","Felled seam","ClothTie","Inner collar")
    return {"jarDialogueBodyVsWok":hits("jarLeaves","idle",("TeaMakerRoastRig",),("Iron wok",)),
            "jarDialogueBodyVsKiln":hits("jarLeaves","idle",("TeaMakerRoastRig",),("East kiln and jar stand",)),
            "returnDialogueClothingVsTable":hits("returnTea","idle",("TeaInnMerchantRig",),("Edge-joined top","Long apron","Side apron"),clothes),
            "returnDialogueClothingVsKettle":hits("returnTea","idle",("TeaInnMerchantRig",),("Raised body","Linen heat cloth","Hem of folded lifting cloth"),clothes),
            "pouringSleeveVsKettleBody":hits("returnTea","returnLiquor",("TeaInnMerchantRig",),("Raised body",),("Workwear continuous sleeve","CrossCollarWorkJacket"))}


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("before","after","report"):
        ap.add_argument(name,type=Path)
    args=ap.parse_args()
    data={"method":"Counts are observed at sampled native poses. The character at the cooling jar changes from the tea worker to the porter.",
          "before":pair_summary(args.before),"after":pair_summary(args.after)}
    args.report.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
