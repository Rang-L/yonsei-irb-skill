#!/usr/bin/env python3
"""IRB 서류끼리 같은 사실이 같은 값으로 적혔는지 대조한다.

facts.json에 사실마다 기준값(expect), 키워드(keyword), 값을 뽑을 정규식(pattern)을 적는다.
키워드 뒤 window글자(기본 40) 안에서 처음 나오는 값, 그리고 키워드가 바로 뒤에 붙은 값
("…30일까지")을 그 사실의 값으로 본다. 줄이 바뀌어도 찾는다.
기준값과 다르면 '✗ 불일치'로, 앞뒤 문맥과 함께 보여 준다.
어느 서류에서도 못 찾으면 '?'. '총', '약', 띄어쓰기, 쉼표 차이는 무시한다.

facts.json 항목에 쓸 수 있는 키:
    name, expect, keyword, pattern   (필수)
    window   키워드와 값 사이 최대 글자 수 (기본 40)
    ignore   이 정규식에 맞는 값은 무시 (예: 선행연구 인원 "8–15명")
    note     불일치일 때 함께 보여 줄 안내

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

DEFAULT_WINDOW = 40


def norm(s: str) -> str:
    s = re.sub(r"[\s,]", "", s)
    return re.sub(r"^(총|약|최대|최소)", "", s)


def flat(text: str) -> str:
    """줄바꿈과 마크다운 기호를 공백으로 바꿔 한 줄로 만든다."""
    text = re.sub(r"[#*|>`]+", " ", text)
    return re.sub(r"\s+", " ", text)


def find_values(text, kw, pat, window, ignore):
    """(값, 문맥) 목록.

    1) 키워드마다, 그 뒤 window글자 안에서 처음 나오는 값 하나
    2) 값 바로 뒤에 띄어쓰기 없이 키워드가 붙은 값 ("30일까지")
    """
    hits = {}

    def keep(m):
        if ignore and ignore.search(text, max(0, m.start() - 3), m.end() + 3):
            return
        ctx = text[max(0, m.start() - 25) : m.end() + 15].strip()
        hits[m.start()] = (m.group(0), ctx)

    for k in kw.finditer(text):
        m = pat.search(text, k.end())
        if m and m.start() - k.end() <= window:
            keep(m)
    for m in pat.finditer(text):
        if kw.match(text, m.end()):
            keep(m)
    return [hits[p] for p in sorted(hits)]


def check(facts, docs):
    texts = {}
    for d in docs:
        try:
            texts[d] = flat(extract(d))
        except Exception as e:  # 읽을 수 없는 파일은 건너뛰고 알린다
            print(f"[건너뜀] {Path(d).name}: {e}")
    problems = 0
    for f in facts:
        kw = re.compile(f["keyword"])
        pat = re.compile(f["pattern"])
        ignore = re.compile(f["ignore"]) if f.get("ignore") else None
        window = int(f.get("window", DEFAULT_WINDOW))
        expect = norm(f["expect"])
        found_any = False
        rows = []
        for d, text in texts.items():
            vals = find_values(text, kw, pat, window, ignore)
            if not vals:
                continue
            found_any = True
            bad = [(v, c) for v, c in vals if norm(v) != expect]
            if bad:
                rows.append((Path(d).name, bad))
        name = f["name"]
        if rows:
            problems += 1
            print(f"✗ {name}: 기준 '{f['expect']}'")
            for doc, bad in rows:
                seen = set()
                for v, c in bad:
                    if (v, c) in seen:
                        continue
                    seen.add((v, c))
                    print(f"    {doc}: {v}   …{c}…")
            if f.get("note"):
                print(f"    참고: {f['note']}")
        elif not found_any:
            print(f"? {name}: 어느 서류에서도 찾지 못함 (키워드나 window 확인)")
        else:
            print(f"✓ {name}: '{f['expect']}'")
    return problems


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    facts = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["facts"]
    n = check(facts, sys.argv[2:])
    print(f"\n불일치 {n}건 (문맥을 보고 실제로 다른 값인지 확인하세요)")
    sys.exit(1 if n else 0)
