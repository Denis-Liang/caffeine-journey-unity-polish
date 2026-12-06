"""Attach tested data and readable notes to the offline side-by-side collection."""
from pathlib import Path
import argparse
import shutil

p=argparse.ArgumentParser()
p.add_argument("distribution",type=Path)
a=p.parse_args()
root=Path(__file__).resolve().parents[1]
evidence=root/"Evidence/ArtRework"
reports=a.distribution/"Comparison/Reports"
reports.mkdir(parents=True,exist_ok=True)
for v in ("0.1.0","0.2.0"):
    for route in ("Kyoto","Historical"):
        src=evidence/v/"Performance"/route
        dst=reports/"Samples"/v/route
        dst.mkdir(parents=True,exist_ok=True)
        for name in ("session.json","frame-summary.json","chapter-timing.json","memory.csv","frames.csv.gz"):
            shutil.copy2(src/name,dst/name)
for name in ("frozen-build.json","embedded-content.json","windows-package.json","seattle-archive-transition.jpg"):
    shutil.copy2(evidence/"Release"/name,reports/name)
shutil.copy2(evidence/"Release/offline-booklet.json",reports/"offline-booklet.json")
native=evidence/"0.2.0"
capture_notes=(native/"音画与性能.md").read_text(encoding="utf-8")
capture_notes=capture_notes.replace("(Performance/Historical/","(Samples/0.2.0/Historical/")
for src,dest in {
    "windows-zip-verification.json":"windows-zip-verification.json",
    "../两版实测.json":"both-versions.json", "Route/media-decoding.json":"media-decoding.json",
    "Route/audio-verification.json":"audio-verification.json", "Route/clip-times.json":"clip-times.json",
    "Route/seattle-transition-review.jpg":"seattle-transition-review.jpg", "Route/route-input.tsv":"first-route-input.tsv",
    "../Pairs/读我.md":"pairing-notes.md", "../Pairs/integrity.json":"image-pairs-integrity.json",
}.items():
    shutil.copy2(native/src,reports/dest)
    capture_notes=capture_notes.replace("("+src+")","("+dest+")")
(reports/"Captures.md").write_text(capture_notes,encoding="utf-8")
for name in ("native-result.json","input-trace.tsv","verified-routes.json","evidence-summary.json","log-review.json"):
    shutil.copy2(evidence/"Release/NativeRoutes"/name,reports/name)
shutil.copy2(evidence/"Release/CleanImport/clean-checkout.json",reports/"clean-checkout.json")
shutil.copy2(evidence/"Release/CleanImport/clean-managed-code.json",reports/"clean-managed-code.json")
source_docs=root/"Documentation"
perf=(source_docs/"ArtRework-Performance.md").read_text(encoding="utf-8")
for v in ("0.1.0","0.2.0"):
    perf=perf.replace("../Evidence/ArtRework/"+v+"/Performance/","Samples/"+v+"/")
(reports/"Performance.md").write_text(perf,encoding="utf-8")
notes=(source_docs/"ArtRework-KnownIssues.md").read_text(encoding="utf-8")
notes=notes.replace("../Evidence/ArtRework/All06Gate/TeaRoom/03-return-pot-grips.png","../Stills/0.2.0/TeaRoom/04-return-contact.png")
notes=notes.replace("../Evidence/ArtRework/0.2.0/Huishan/03-brush-contact.png","../Stills/0.2.0/Huishan/03-brush-contact.png")
notes=notes.replace("../Evidence/ArtRework/0.2.0/Route/media-decoding.json","media-decoding.json")
notes=notes.replace("../Evidence/ArtRework/Release/seattle-archive-transition.jpg","seattle-archive-transition.jpg")
(reports/"KnownIssues.md").write_text(notes,encoding="utf-8")
print("Packed comparative frame traces, GPU memory, seven playthroughs and the clean build.")

