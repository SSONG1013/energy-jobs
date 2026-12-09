"""RI 법령 데일리 — 다음 출제 대상 조문을 고르는 도우미.

사용법: python3 scripts/ri_plan.py [출제할 문제 수, 기본 100]
- 단원별 현재 문제 수 / 목표(규칙 5,000 + 시행령 1,000 = 6,000문제 배분)를 보여 주고
- 목표 대비 가장 부족한 조문을 골라, 그 조문 원문과 이미 있는 문제를 출력한다.
  (새 문제는 이미 있는 문제와 다른 내용·다른 각도로 만들어야 한다)
- 이미 문제가 빽빽한 조문(원문 35자당 1문제 이상)은 새 각도가 거의 없어 고르지 않는다.
- 원문: 규칙(ri-rule.json)과 시행령(ri-decree.json, 제1·5·6·7장). 시행령 문제의 근거는 "시행령 제N조 …"로 쓴다.
"""
import json, sys, signal
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
from ri_src import ROOT, UNITS, GOAL, all_arts, refs, unit_of_key

Q = json.loads((ROOT / "ri-questions.json").read_text(encoding="utf-8"))
arts = [(k, a, s) for k, a, s in all_arts() if a["no"] != "부칙"]
law_q = [q for q in Q if q[0].startswith("L")]
# 기본 문제(ri-law.html 안 L1~L28)는 여기 없으므로 대략 보정하지 않는다.
per_art = {k: [] for k, _, _ in arts}
for q in law_q:
    for k in refs(q[7]):
        if k in per_art:
            per_art[k].append(q)

want = int(sys.argv[1]) if len(sys.argv) > 1 else 100
print(f"법령 문제(데이터 파일): {len(law_q)}  + 앱 내장 28  = 약 {len(law_q)+28} / 목표 {GOAL:,}")
print("다음 ID는", "L%d" % (max(int(q[0][1:]) for q in law_q) + 1))
print()
print("단원 | 현재 | 목표")
for u, name, s, a, b, goal in UNITS:
    print(f"{u:4} {name:24} {sum(1 for q in law_q if q[1]==u):5} / {goal}")

# 조문별 목표 = 단원 목표 × 조문 길이 비율, 부족분이 큰 조문부터
need = []
for u, name, s, a, b, goal in UNITS:
    ua = [(k, x) for k, x, src in arts if unit_of_key(k) == u]
    size = {k: len(" ".join(x["p"])) for k, x in ua}
    tot = sum(size.values()) or 1
    for k, x in ua:
        if len(per_art[k]) >= size[k] / 35:
            continue  # 이미 빽빽함
        per = goal * size[k] / tot  # 조문 길이에 비례한 목표
        need.append((per - len(per_art[k]), k, x, u))
need.sort(key=lambda t: -t[0])
pick, total = [], 0
for gap, k, x, u in need:
    if total >= want:
        break
    if gap < 1:
        continue
    n = max(2, min(8, round(gap / 4)))  # 한 번에 조문당 2~8문제
    pick.append((k, x, u, n)); total += n

print(f"\n이번 회차 출제 대상 (약 {total}문제)")
for k, x, u, n in pick:
    print("=" * 70)
    print(f"[{u}] {k} ({x['t']}) → {n}문제 만들기 / 기존 {len(per_art[k])}문제  (근거 칸: \"{k} …\")")
    print("--- 원문")
    print("\n".join(x["p"]))
    if per_art[k]:
        print("--- 이미 있는 문제 (같은 내용 금지)")
        for q in per_art[k]:
            print(f"  {q[0]}: {q[3]}  → 정답: {q[4][q[5]]}")
