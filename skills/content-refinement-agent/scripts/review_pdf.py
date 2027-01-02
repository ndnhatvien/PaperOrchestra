#!/usr/bin/env python3
"""Create a distinct review-copy PDF with verified physical-page notes, not guessed coordinates."""
import argparse
import json
from pathlib import Path
import sys

from pypdf import PdfReader, PdfWriter
from pypdf.annotations import Text
import deep_review  # exposes the local integrity helpers
from integrity_io import digest, load_json, nonempty, scoped


def annotate(root, source, notes, output, sidecar):
    root = Path(root).resolve()
    src = scoped(root, source)
    dest = scoped(root, output, exists=False)
    report = scoped(root, sidecar, exists=False)
    if len({src,dest,report}) != 3 or dest.exists() or report.exists():
        raise ValueError("choose distinct new output/sidecar paths; never overwrite")
    sha = digest(src)
    if notes.get("schema") != 1 or notes["pdf_sha256"] != sha:
        raise ValueError("stale PDF review notes")
    reader = PdfReader(src,strict=True)
    if reader.is_encrypted:
        raise ValueError("encrypted PDF unsupported")
    if not isinstance(notes["notes"],list) or not 1 <= len(notes["notes"]) <= 500:
        raise ValueError("invalid note count")
    writer = PdfWriter(clone_from=reader)
    ids, receipts, page_text, page_counts = set(), [], {}, {}
    for index,n in enumerate(notes["notes"]):
        issue = nonempty(n["id"],"issue ID")
        page = n["page"]
        excerpt = " ".join(nonempty(n["excerpt"],"page excerpt").split())
        note = nonempty(n["note"],"note")
        if issue in ids or len(issue)>80 or len(note)>2000 or len(excerpt)<8 or len(excerpt)>600:
            raise ValueError("invalid or repeated note")
        ids.add(issue)
        if type(page) is not int or not 1 <= page <= len(reader.pages):
            raise ValueError("invalid physical page")
        if page not in page_text:
            page_text[page] = " ".join((reader.pages[page-1].extract_text() or "").split())
        if excerpt not in page_text[page]:
            raise ValueError(f"excerpt not verified on physical page {page}; use OCR/manual review separately")
        p = reader.pages[page-1]
        # Place note icons in the crop-box corner; NOT text highlights.
        x,y = float(p.cropbox.left),float(p.cropbox.bottom)
        top,right = float(p.cropbox.top), float(p.cropbox.right)
        if top-y < 24 or right-x < 24:
            raise ValueError("page too small for note icon")
        slot = page_counts.get(page,0)
        rows = int((top-y-4)//22)
        cols = int((right-x-4)//22)
        if slot >= rows*cols:
            raise ValueError("too many page notes for non-overlapping icon placement")
        page_counts[page] = slot+1
        row,col = slot%rows,slot//rows
        dx,dy = 22*col,22*row
        icon = Text(rect=(right-22-dx,top-22-dy,right-4-dx,top-4-dy),
                    text=f"{issue} | {note}\nVerified excerpt: {excerpt}")
        writer.add_annotation(page_number=page-1,annotation=icon)
        receipts.append({"id":issue,"page":page,"excerpt":excerpt,"placement":"page corner note; not line coordinates"})
    if digest(src) != sha:
        raise ValueError("PDF changed while annotating")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as f:
        writer.write(f)
    result={"schema":1,"source":source,"source_sha256":sha,"copy":output,"copy_sha256":digest(dest),
                "notes":receipts,"scope":"Page text anchoring only; no proof, no exact geometrical location."}
    report.parent.mkdir(parents=True,exist_ok=True)
    with report.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,ensure_ascii=False)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workspace",type=Path,required=True)
    p.add_argument("--pdf",required=True)
    p.add_argument("--notes",required=True)
    p.add_argument("--output",required=True)
    p.add_argument("--sidecar",required=True)
    a=p.parse_args()
    try:
        print(json.dumps(annotate(a.workspace,a.pdf,load_json(scoped(a.workspace,a.notes)),a.output,a.sidecar),indent=2))
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f"BLOCK: {e}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
