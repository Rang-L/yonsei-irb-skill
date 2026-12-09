#!/usr/bin/env python3
"""IRB 서류끼리 같은 사실이 같은 값으로 적혔는지 대조한다.

facts.json에 사실마다 기준값(expect), 키워드(keyword), 값을 뽑을 정규식(pattern)을 적는다.
서류마다 키워드 바로 뒤(30글자 안)에 나오는 첫 값을 뽑아 기준값과 다르면 '불일치',
어느 서류에서도 못 찾으면 '?'로 보고한다. '총', '약', 띄어쓰기, 쉼표 차이는 무시한다.

사용:
    python3 consistency.py facts.json 서류1 서류2 ...
    python3 consistency.py facts.json ~/Documents/IRB/제출서식/*

종료 코드: 불일치가 있으면 1, 없으면 0
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doc_text import extract  # noqa: E402


WINDOW = 30  # 키워드 뒤 몇 글자 안에서 값을 찾을지


def norm(s: str) -> str:
    s = re.sub(r"[\s,]", "", s)
    return re.sub(r"^(총|약|최대|최소)", "", s)


def values_after_keyword(line, kw, pat):
    """키워드마다 바로 뒤(WINDOW 글자 안)에 나오는 첫 값만 뽑는다."""
    out = []
    for m in kw.finditer(line):
        v = pat.search(line, m.end(), m.end() + WINDOW)
        if v:
            out.append(v.group(0))
    return out


def check(facts, docs):
    texts = {}
    for d in docs:
        try:
            texts[d] = extract(d).splitlines()
        except Exception as e:  # 읽을 수 없는 파일은 건너뛰고 알린다
            print(f"[건너뜀] {Path(d).name}: {e}")
    problems = 0
    for f in facts:
        kw = re.compile(f["keyword"])
        pat = re.compile(f["pattern"])
        expect = norm(f["expect"])
        found_any = False
        rows = []
        for d, lines in texts.items():
            vals = []
            for ln in lines:
                vals += values_after_keyword(ln, kw, pat)
            if not vals:
                continue
            found_any = True
            bad = sorted({v for v in vals if norm(v) != expect})
            if bad:
                rows.append((Path(d).name, bad))
        name = f["name"]
        if rows:
            problems += 1
            print(f"✗ {name}: 기준 '{f['expect']}'")
            for doc, bad in rows:
                print(f"    {doc}: {', '.join(bad)}")
        elif not found_any:
            print(f"? {name}: 어느 서류에서도 찾지 못함 (키워드 확인)")
        else:
            print(f"✓ {name}: '{f['expect']}'")
        if f.get("note") and rows:
            print(f"    참고: {f['note']}")
    return problems


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    facts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["facts"]
    n = check(facts, sys.argv[2:])
    print(f"\n불일치 {n}건")
    sys.exit(1 if n else 0)
