"""RI 법령 데일리 문제 파일 검사. 문제가 있으면 종료 코드 1.

python3 scripts/ri_check.py
- 형식: [id, 단원, 난이도(하/중/상), 문제, 보기(2 또는 4개), 정답 index, 해설, 근거]
- id 중복, 정답 범위, 보기 중복
- 법령 문제(L): 근거 조문이 원문에 있는지, 정답 보기의 숫자가 근거 조문에 나오는지
  (문제에 '아닌/않은/옳지 않은'이 있으면 숫자 검사 생략)
- 중복 문제: 문제 문장이 거의 같거나(유사도 0.9 이상), 같은 근거·같은 정답 문장인 경우
- 법령 문제의 문제·보기에 조문·별표 번호(제N조·제N항·제N호·별표 N·부표 N·N란)를 쓰지 않음 (근거 칸에만)
- 그림 토큰 [[그림:id]] 은 docs/data/ri-img/id.png 가 있어야 함
"""
import json, re, sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
RULE = json.loads((ROOT / "ri-rule.json").read_text(encoding="utf-8"))["arts"]
Q = json.loads((ROOT / "ri-questions.json").read_text(encoding="utf-8"))
txt = {a["no"]: (a["t"] + " " + " ".join(a["p"])).replace(" ", "") for a in RULE}
ANNEX = {a["no"].replace(" ", ""): (a["t"] + " " + " ".join(a["p"])).replace(" ", "") for a in json.loads((ROOT / "ri-annex.json").read_text(encoding="utf-8"))["annex"]}
NUMREF = re.compile(r"별표|(?<![외내])부표|제\s?\d+\s?(?:조|항|호)|\d+란")
IMG = re.compile(r"\[\[그림:([a-z0-9-]+)\]\]")
UNITS = {"u%d" % i for i in range(1, 11) if i != 2} | {"i60a", "i60b", "i60c", "i60d", "i103a", "i103b", "i103c", "i103d", "i103e", "i103f"}

EXEMPT = {"L114"}  # 단위 환산 문제 등 숫자 검사 예외
err = []
ids = set()
norm = lambda s: re.sub(r"[\s\W_]+", "", s)
for q in Q:
    if not (isinstance(q, list) and len(q) == 8):
        err.append(f"형식 오류: {q!r}"[:120]); continue
    i, u, d, s, o, a, e, src = q
    if i in ids: err.append(f"{i}: id 중복")
    ids.add(i)
    if u not in UNITS: err.append(f"{i}: 단원 {u} 없음")
    if u.startswith("u") and any(4 <= int(n) <= 15 for n in re.findall(r"제(\d+)조", str(q[7]))): err.append(f"{i}: 제2장(제4~15조) 근거는 출제 제외")
    if d not in ("하", "중", "상"): err.append(f"{i}: 난이도 {d}")
    if len(o) not in (2, 4) or not (0 <= a < len(o)): err.append(f"{i}: 보기/정답 범위")
    if len(set(o)) != len(o): err.append(f"{i}: 보기 중복")
    if not e or not src: err.append(f"{i}: 해설·근거 없음")
    if i.startswith("L"):
        arts = re.findall(r"제\d+조(?:의\d+)?", src)
        if not arts or any(x not in txt for x in arts):
            err.append(f"{i}: 근거 조문 없음 ({src})"); continue
        if NUMREF.search(IMG.sub("", s)) or any(NUMREF.search(x) for x in o):
            err.append(f"{i}: 문제·보기에 조문/별표 번호 — 내용으로 바꿔 쓰기 (번호는 근거 칸에만)")
        for im in IMG.findall(s):
            if not (ROOT / "ri-img" / f"{im}.png").exists(): err.append(f"{i}: 그림 {im} 없음")
        if any(IMG.search(x) for x in o + [e]): err.append(f"{i}: 그림 토큰은 문제 문장에만")
        if i not in EXEMPT and not re.search(r"아닌|않은|옳지", s):
            body = "".join(txt[x] for x in arts) + "".join(ANNEX.get("별표" + n, "") for n in re.findall(r"별표\s?(\d+)", src))
            for n in re.findall(r"\d+(?:\.\d+)?", o[a]):
                if n not in body: err.append(f"{i}: 정답 숫자 {n}이 근거 조문에 없음")

# 중복 검사: 같은 근거 묶음 안에서 비교 (전체 비교는 문제 수가 많으면 느림) + 전체 완전 일치
from collections import defaultdict
groups = defaultdict(list)
seen = {}
for q in Q:
    if len(q) != 8: continue
    key = norm(q[3]) + "|" + norm(q[4][q[5]])
    if key in seen: err.append(f"중복: {seen[key]} ~ {q[0]} (문제·정답 동일)")
    seen[key] = q[0]
    g = re.findall(r"제\d+조(?:의\d+)?", q[7])
    groups[g[0] if g else q[7].split(" ")[0] + q[7].split(" ")[1] if len(q[7].split(" "))>1 else q[7]].append(q)
for g, qs in groups.items():
    for x in range(len(qs)):
        for y in range(x + 1, len(qs)):
            A, B = qs[x], qs[y]
            sa, sb = norm(A[3]), norm(B[3])
            ansA, ansB = norm(A[4][A[5]]), norm(B[4][B[5]])
            r = SequenceMatcher(None, sa, sb).ratio()
            ox = len(A[4]) == 2 or len(B[4]) == 2
            if ansA == ansB and r > (0.85 if ox else 0.6):
                err.append(f"중복 의심: {A[0]} ~ {B[0]} (같은 근거·같은 정답·비슷한 문장)")
            elif r > 0.93 and ansA == ansB:
                err.append(f"중복 의심: {A[0]} ~ {B[0]} (문장 거의 같음)")

print(f"문제 {len(Q)}개 검사 — 오류 {len(err)}개")
for m in err: print(" -", m)
sys.exit(1 if err else 0)
