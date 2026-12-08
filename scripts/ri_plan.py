"""RI 법령 데일리 — 다음 출제 대상 조문을 고르는 도우미.

사용법: python3 scripts/ri_plan.py [출제할 문제 수, 기본 100]
- 단원별 현재 문제 수 / 목표(5,000문제 배분)를 보여 주고
- 목표 대비 가장 부족한 조문을 골라, 그 조문 원문과 이미 있는 문제를 출력한다.
  (새 문제는 이미 있는 문제와 다른 내용·다른 각도로 만들어야 한다)
"""
import json, re, sys, signal
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
RULE = json.loads((ROOT / "ri-rule.json").read_text(encoding="utf-8"))["arts"]
Q = json.loads((ROOT / "ri-questions.json").read_text(encoding="utf-8"))

UNITS = [  # (단원 id, 이름, 시작 조, 끝 조, 목표 문제 수)
    ("u1", "제1장 총칙", 1, 3, 300),
    # 제2장 핵물질의 사용(제4~15조)은 RI 면허와 관련이 없어 출제하지 않음
    ("u3", "제3장 제1절 시설기준", 16, 34, 950),
    ("u4", "제3장 제2절 취급기준", 35, 48, 900),
    ("u5", "제3장 제3절 의료분야", 49, 54, 250),
    ("u6", "제3장 제4절 방사선투과검사", 55, 58, 400),
    ("u7", "제3장 제5~7절 판매·신고·대형", 59, 63, 300),
    ("u8", "제4장 방사성폐기물", 64, 88, 600),
    ("u9", "제5장 포장 및 운반", 89, 128, 1100),
    ("u10", "제6장 저장용기 + 별표", 129, 134, 200),
]

def art_num(no):
    m = re.match(r"제(\d+)조", no)
    return int(m.group(1)) if m else None

def unit_of(no):
    n = art_num(no)
    for u, _, a, b, _ in UNITS:
        if n is not None and a <= n <= b:
            return u
    return None

arts = [a for a in RULE if a["no"] != "부칙"]
law_q = [q for q in Q if q[0].startswith("L")]
# 기본 문제(ri-law.html 안 L1~L28)는 여기 없으므로 대략 보정하지 않는다.
per_art = {a["no"]: [] for a in arts}
for q in law_q:
    for no in re.findall(r"제\d+조(?:의\d+)?", q[7]):
        if no in per_art:
            per_art[no].append(q)

want = int(sys.argv[1]) if len(sys.argv) > 1 else 100
print(f"법령 문제(데이터 파일): {len(law_q)}  + 앱 내장 28  = 약 {len(law_q)+28} / 목표 5,000")
print("다음 ID는", "L%d" % (max(int(q[0][1:]) for q in law_q) + 1))
print()
print("단원 | 현재 | 목표")
for u, name, a, b, goal in UNITS:
    print(f"{u:4} {name:24} {sum(1 for q in law_q if q[1]==u):5} / {goal}")

# 조문별 목표 = 단원 목표 / 단원 조문 수, 부족분이 큰 조문부터
need = []
for u, name, a, b, goal in UNITS:
    ua = [x for x in arts if unit_of(x["no"]) == u]
    size = {x["no"]: len(" ".join(x["p"])) for x in ua}
    tot = sum(size.values()) or 1
    for x in ua:
        per = goal * size[x["no"]] / tot  # 조문 길이에 비례한 목표
        need.append((per - len(per_art[x["no"]]), x, u))
need.sort(key=lambda t: -t[0])
pick, total = [], 0
for gap, x, u in need:
    if total >= want:
        break
    n = max(2, min(8, round(gap / 4)))  # 한 번에 조문당 2~8문제
    pick.append((x, u, n)); total += n

print(f"\n이번 회차 출제 대상 (약 {total}문제)")
for x, u, n in pick:
    print("=" * 70)
    print(f"[{u}] {x['no']} ({x['t']}) → {n}문제 만들기 / 기존 {len(per_art[x['no']])}문제")
    print("--- 원문")
    print("\n".join(x["p"]))
    if per_art[x["no"]]:
        print("--- 이미 있는 문제 (같은 내용 금지)")
        for q in per_art[x["no"]]:
            print(f"  {q[0]}: {q[3]}  → 정답: {q[4][q[5]]}")
