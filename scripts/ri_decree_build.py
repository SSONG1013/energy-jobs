"""원자력안전법 시행령 PDF → docs/data/ri-decree.json (제1장·제5장·제6장·제7장만)

python3 scripts/ri_decree_build.py 시행령.pdf
- pdftotext -layout 으로 글자를 뽑고, 쪽 머리말·꼬리말과 개정 표시(<개정 …>, [본조신설 …])를 지운다.
- 줄바꿈으로 끊긴 낱말은 앞줄 끝 글자로 이어 붙일지 띄울지 정한다 (조사·어미로 끝나면 띄움).
  그래서 띄어쓰기가 원본과 조금 다를 수 있다. 문제 검사(ri_check.py)는 공백을 빼고 비교한다.
- 출력 형식은 ri-rule.json 과 같다: {"title", "meta", "arts": [{no, t, ch, se, gw, p}]}
"""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
KEEP_CH = {1, 5, 6, 7}

txt = subprocess.run(["pdftotext", "-layout", sys.argv[1], "-"], capture_output=True, text=True, check=True).stdout
meta = re.search(r"\[시행 ([^\]]+)\]\s*\[(대통령령 [^\]]+)\]", txt)
txt = re.sub(r"\s*<(?:개정|신설|전문개정|타법개정)[^>]*>", "", txt)  # 줄이 바뀐 개정 표시도 지움
lines = []
for ln in txt.splitlines():
    s = ln.strip()
    if not s or re.match(r"^법제처\s+\d+\s+국가법령정보센터$", s) or s == "원자력안전법 시행령":
        continue
    lines.append(ln.rstrip())

SPACE_END = set("을를은는이가의에서로와과고며면여도다및등한된할될인적른운든던함록어아게지니라")
START = re.compile(r"^(?:[①-⑳]|\[)")
ITEM = re.compile(r"^(?:\d+\.\s|[가나다라마바사아자차카타파하]\.\s|\d+\)\s)")
TAG = re.compile(r"\s*<(?:개정|신설|전문개정|타법개정)[^>]*>")

arts, cur, ch, se, chn = [], None, "", "", 0
def join(a, b):
    if not a: return b
    if b.startswith("ㆍ") or a.endswith("ㆍ") or (a.endswith("제") and b[:1].isdigit()): return a + b
    if re.match(r"^[가-힣][.,]", b): return a + b  # "…받아야 한" + "다." 처럼 끊긴 어미
    if re.search(r"[\u4e00-\u9fff]$", a) and re.match(r"^[\u4e00-\u9fff]", b): return a + b
    if re.search(r"[가-힣]$", a) and re.match(r"^[가-힣]", b) and a[-1] not in SPACE_END:
        return a + b
    return a + " " + b
for ln in lines:
    s = ln.strip()
    m = re.match(r"^제(\d+)장\s+(.+)", s)
    if m and ln.startswith(" "):
        chn = int(m.group(1)); ch = "제%s장 %s" % (m.group(1), TAG.sub("", m.group(2)).strip()); se = ""; cur = None; continue
    m = re.match(r"^제(\d+)절\s+(.+)", s)
    if m and ln.startswith(" "):
        se = "제%s절 %s" % (m.group(1), TAG.sub("", m.group(2)).strip()); continue
    if s.startswith("부칙"):
        chn = 0; cur = None; continue
    m = re.match(r"^(제\d+조(?:의\d+)?)\(([^)]*)\)\s*(.*)$", ln)
    if m:
        cur = {"no": m.group(1), "t": m.group(2), "ch": ch, "se": se, "gw": "", "p": [m.group(3)], "keep": chn in KEEP_CH}
        arts.append(cur); continue
    m = re.match(r"^(제\d+조(?:의\d+)?)\s+삭제", s)
    if m:
        cur = None; continue
    if cur is None: continue
    ind = len(ln) - len(ln.lstrip())
    dm = re.match(r"^(\d+)\.\s", s)
    last = next((int(m.group(1)) for t in reversed(cur["p"]) for m in [re.match(r"^(\d+)\.\s", t)] if m), 0)
    prev_end = re.search(r"[.:]$|다$", cur["p"][-1])
    item = (dm and (ind <= 3 or int(dm.group(1)) == last + 1 or (dm.group(1) == "1" and prev_end))) or (re.match(r"^[가나다라마바사아자차카타파하]\.\s", s) and ind >= 3) or (re.match(r"^\d+\)\s", s) and ind >= 4)
    if START.match(s) or item: cur["p"].append(s)
    else: cur["p"][-1] = join(cur["p"][-1], s)

out = []
for a in arts:
    if not a.pop("keep"): continue
    p = []
    for t in a["p"]:
        t = TAG.sub("", t).strip()
        if not t or t.startswith("["): continue  # [본조신설 …], [종전 …] 표시
        p.append(t)
    if not p or p == ["삭제"]: continue
    out.append(a | {"p": p})
data = {"title": "원자력안전법 시행령", "meta": ["%s 시행 · %s" % (meta.group(1), meta.group(2)) if meta else "", "제1장 총칙, 제5장, 제6장, 제7장만 수록"], "arts": out}
(ROOT / "ri-decree.json").write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
print(len(out), "개 조문", sorted({a["ch"] for a in out}))
