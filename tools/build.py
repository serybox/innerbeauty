#!/usr/bin/env python3
"""Inner Beauty Intelligence 공개 페이지용 데이터 파일을 만든다.

사용법:
  python3 -I tools/build.py <articles.jsonl> <digests.jsonl> <meta 파일 또는 -> <저장소 폴더>

- articles/digests 파일은 아티팩트 DB를 as_file로 받은 것(한 줄에 JSON 하나, id·data 포함).
- meta 파일은 db_get(meta/status, as_file) 결과. 없으면 '-'.
- 사진은 <저장소>/img/<자산id>.jpg 가 있을 때만 연결한다. 없으면 페이지가 색 박스로 대신한다.
"""
import json
import os
import re
import sys

BLOB = re.compile(r"^/_blob/([0-9a-f]{16,64})$")
FIELDS = ("country", "pub", "added", "title", "orig", "source", "url",
          "summary", "cat", "note", "imgCredit")


def records(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            i = line.find("{")
            if i < 0:
                continue
            try:
                o = json.loads(line[i:])
            except ValueError:
                continue
            if isinstance(o, dict):
                out.append(o)
    return out


def text(v):
    return v if isinstance(v, str) else None


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    art_path, dig_path, meta_path, repo = sys.argv[1:]
    img_dir = os.path.join(repo, "img")
    data_dir = os.path.join(repo, "data")
    os.makedirs(data_dir, exist_ok=True)

    arts, missing = [], []
    for o in records(art_path):
        d, aid = o.get("data"), o.get("id")
        if not isinstance(d, dict) or not isinstance(aid, str):
            continue
        url = text(d.get("url"))
        if not url or not url.startswith("https://"):
            continue
        r = {"id": aid}
        for k in FIELDS:
            v = text(d.get(k))
            if v:
                r[k] = v
        m = BLOB.match(text(d.get("img")) or "")
        if m:
            if os.path.isfile(os.path.join(img_dir, m.group(1) + ".jpg")):
                r["img"] = "img/%s.jpg" % m.group(1)
            else:
                r.pop("imgCredit", None)
                missing.append(m.group(1))
        else:
            r.pop("imgCredit", None)
        arts.append(r)
    arts.sort(key=lambda r: (r.get("added", ""), r.get("pub", "")), reverse=True)

    digs = []
    for o in records(dig_path):
        d = o.get("data")
        if isinstance(d, dict) and isinstance(d.get("date"), str):
            digs.append(d)
    digs.sort(key=lambda d: d["date"], reverse=True)
    digs = digs[:90]

    meta = None
    if meta_path != "-":
        rs = records(meta_path)
        if rs:
            m = rs[0].get("data", rs[0])
            if isinstance(m, dict):
                meta = {k: m[k] for k in ("lastRun", "slot", "note", "counts") if k in m}

    def dump(name, obj):
        with open(os.path.join(data_dir, name), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))

    dump("articles.json", arts)
    dump("digests.json", digs)
    if meta is not None:
        dump("meta.json", meta)
    with open(os.path.join(repo, "missing_images.txt"), "w") as f:
        f.write("\n".join(sorted(set(missing))) + ("\n" if missing else ""))
    print(json.dumps({"articles": len(arts), "digests": len(digs),
                      "with_image": sum(1 for a in arts if "img" in a),
                      "missing_images": len(set(missing))}, ensure_ascii=False))


if __name__ == "__main__":
    main()
