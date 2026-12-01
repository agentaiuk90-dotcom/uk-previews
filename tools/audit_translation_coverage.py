#!/usr/bin/env python3
"""Measure catalog translation coverage. --strict blocks releases with incomplete packs."""
import argparse, json, re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads(path.read_text(encoding="utf-8"))
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--strict",action="store_true")
    args=parser.parse_args()
    base=ROOT/"locales"
    manifest=read(base/"manifest.json")
    src=read(base/"templates"/"source.json")
    reference=read(base/"en-gb.json")
    required=[k for k in reference if k!="_meta"]
    failed=[]
    for row in manifest["locales"]:
        code=row["code"]
        dictionary=read(base/(code+".json"))
        missing=[k for k in required if not isinstance(dictionary.get(k),str) or not dictionary[k].strip()]
        if code.startswith("en-"):
            print(f"{code}: base English content; store keys missing {len(missing)}")
            if missing:failed.append(code)
            continue
        path=base/"templates"/(code+".json")
        target=read(path) if path.is_file() else []
        count=sum(isinstance(t,str) and bool(t.strip()) for t in target[:len(src)])
        mismatch=len(target)!=len(src)
        print(f"{code}: {count}/{len(src)} ({count/len(src):.1%}); storefront missing {len(missing)}; pack length mismatch={mismatch}")
        if missing or count!=len(src) or mismatch:failed.append(code)
    print(f"Incomplete locales: {len(failed)}; {', '.join(failed)}")
    print("Coverage is structural only; human linguistic and country-specific review remains mandatory.")
    return int(bool(failed) and args.strict)
if __name__=="__main__":raise SystemExit(main())
