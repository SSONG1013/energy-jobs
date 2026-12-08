"""검수용 묶음 출력: 새로 만든 문제마다 근거 조문 원문을 붙여서 보여 준다.

python3 scripts/ri_review_pack.py new.json
- new.json: 이번 회차에 만든 새 문제 배열 (ri-questions.json 에 합치기 전)
검수자는 이 출력만 보고 각 문제를 판정한다:
  KEEP  — 원문과 일치, 정답 하나, RI 시험에 적절
  FIX   — 고치면 쓸 수 있음 (고친 전체 문제를 JSON으로 제시)
  DROP  — 원문과 다르거나 정답이 둘 이상, 기존 문제와 사실상 같음, 너무 지엽적
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
RULE = {a["no"]: a for a in json.loads((ROOT / "ri-rule.json").read_text(encoding="utf-8"))["arts"]}
ANNEX = {a["no"].replace(" ", ""): a for a in json.loads((ROOT / "ri-annex.json").read_text(encoding="utf-8"))["annex"]}
OLD = json.loads((ROOT / "ri-questions.json").read_text(encoding="utf-8"))
NEW = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))

by_art = {}
for q in OLD:
    for no in re.findall(r"제\d+조(?:의\d+)?", q[7]):
        by_art.setdefault(no, []).append(q)

for q in NEW:
    arts = re.findall(r"제\d+조(?:의\d+)?", q[7])
    print("=" * 70)
    print(f"{q[0]} [{q[1]} · {q[2]}] {q[3]}")
    for k, o in enumerate(q[4]):
        print(f"   {'★' if k == q[5] else ' '} {k+1}. {o}")
    print(f"   해설: {q[6]}")
    print(f"   근거: {q[7]}")
    for no in arts:
        a = RULE.get(no)
        print(f"--- 원문 {no}" + (f" ({a['t']})" if a else " (원문 없음!)"))
        if a: print("\n".join(a["p"]))
        same = [x for x in by_art.get(no, [])]
        if same:
            print(f"--- 같은 조문의 기존 문제 {len(same)}개")
            for x in same: print(f"   {x[0]}: {x[3]} → {x[4][x[5]]}")
    for n in dict.fromkeys(re.findall(r"별표\s?(\d+)", q[7])):
        a = ANNEX.get("별표" + n)
        print(f"--- 별표 {n}" + (f" ({a['t']})" if a else " (별표 없음!)"))
        if a:
            print("\n".join(a["p"]))
            for im, cap in a.get("img", []): print(f"   그림 [[그림:{im}]] = {cap}")
