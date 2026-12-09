#!/usr/bin/env python3
"""IRB 서류에서 글자만 뽑는다.

지원 형식: .txt .md .docx .hwpx .hwp(HWP5)
- .hwp는 olefile이 필요하다: pip install olefile
- .pdf는 지원하지 않는다. pdftotext 등으로 먼저 txt로 바꾼다.

사용:
    python3 doc_text.py 파일 [파일 ...]
    python3 doc_text.py "1. 연구계획 심의의뢰서.hwp" > 1.txt
"""
import re
import struct
import sys
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree


def _xml_text(data: bytes, para_tags: tuple) -> str:
    root = ElementTree.fromstring(data)
    out, buf = [], []
    for el in root.iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag in ("t",) and el.text:
            buf.append(el.text)
        if tag in ("tab",):
            buf.append("\t")
        if tag in para_tags:
            # 문단이 끝날 때가 아니라 시작할 때 비워 순서를 유지한다
            if buf:
                out.append("".join(buf))
                buf = []
    if buf:
        out.append("".join(buf))
    return "\n".join(out)


def docx_text(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        return _xml_text(z.read("word/document.xml"), ("p",))


def hwpx_text(path: Path) -> str:
    parts = []
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if re.match(r"Contents/section\d+\.xml$", n))
        for n in names:
            parts.append(_xml_text(z.read(n), ("p",)))
    return "\n".join(parts)


def hwp_text(path: Path) -> str:
    try:
        import olefile
    except ImportError:
        sys.exit("hwp를 읽으려면 olefile이 필요합니다: pip install olefile")
    ole = olefile.OleFileIO(str(path))
    header = ole.openstream("FileHeader").read()
    compressed = bool(header[36] & 1)
    sections = sorted(
        (e for e in ole.listdir() if e[0] == "BodyText"),
        key=lambda e: int(e[1].replace("Section", "")),
    )
    paras = []
    for entry in sections:
        data = ole.openstream(entry).read()
        if compressed:
            data = zlib.decompress(data, -15)
        i = 0
        while i + 4 <= len(data):
            rec = struct.unpack_from("<I", data, i)[0]
            tag, size = rec & 0x3FF, (rec >> 20) & 0xFFF
            i += 4
            if size == 0xFFF:
                size = struct.unpack_from("<I", data, i)[0]
                i += 4
            body = data[i : i + size]
            i += size
            if tag != 67:  # HWPTAG_PARA_TEXT
                continue
            chars, j = [], 0
            while j + 2 <= len(body):
                c = struct.unpack_from("<H", body, j)[0]
                if c < 32:
                    # 확장 컨트롤은 16바이트, 나머지 컨트롤 문자는 2바이트
                    if c in (1, 2, 3, 11, 12, 14, 15, 16, 17, 18, 21, 22, 23):
                        j += 16
                        continue
                    if c == 9:
                        chars.append("\t")
                    elif c in (10, 13):
                        chars.append("\n")
                    j += 2
                    continue
                chars.append(chr(c))
                j += 2
            paras.append("".join(chars).rstrip("\n"))
    return "\n".join(paras)


def extract(path) -> str:
    path = Path(path)
    ext = path.suffix.lower()
    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore")
    if ext == ".docx":
        return docx_text(path)
    if ext == ".hwpx":
        return hwpx_text(path)
    if ext == ".hwp":
        return hwp_text(path)
    raise ValueError(f"지원하지 않는 형식: {path.name} (pdf는 txt로 바꿔서 넣으세요)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        if len(sys.argv) > 2:
            print(f"===== {p}")
        print(extract(p))
