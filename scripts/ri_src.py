"""RI 법령 데일리 — 원문(규칙·시행령)을 읽는 공통 도우미.

- 규칙: docs/data/ri-rule.json  (「방사선 안전관리 등의 기술기준에 관한 규칙」)  근거 예: "제39조 제1항 제2호"
- 시행령: docs/data/ri-decree.json (「원자력안전법 시행령」 제1·5·6·7장)       근거 예: "시행령 제82조의3 제2항 제1호"
  근거 칸에서 "시행령" 뒤에 나오는 조문은 시행령, "규칙" 뒤에 나오는 조문은 규칙으로 읽는다 (기본은 규칙).
  예: "시행령 제2조 제8호, 규칙 제3조 제2항" → ["시행령 제2조", "제3조"]
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
RULE_ARTS = json.loads((ROOT / "ri-rule.json").read_text(encoding="utf-8"))["arts"]
DEC_ARTS = json.loads((ROOT / "ri-decree.json").read_text(encoding="utf-8"))["arts"]

# key → 조문 dict.  규칙은 "제N조", 시행령은 "시행령 제N조"
ARTS = {a["no"]: a for a in RULE_ARTS}
ARTS.update({"시행령 " + a["no"]: a for a in DEC_ARTS})

# (단원 id, 이름, 원문, 시작 조, 끝 조, 목표 문제 수)
UNITS = [
    ("u1", "제1장 총칙", "rule", 1, 3, 300),
    # 규칙 제2장 핵물질의 사용(제4~15조)은 RI 면허와 관련이 없어 출제하지 않음
    ("u3", "제3장 제1절 시설기준", "rule", 16, 34, 950),
    ("u4", "제3장 제2절 취급기준", "rule", 35, 48, 900),
    ("u5", "제3장 제3절 의료분야", "rule", 49, 54, 250),
    ("u6", "제3장 제4절 방사선투과검사", "rule", 55, 58, 400),
    ("u7", "제3장 제5~7절 판매·신고·대형", "rule", 59, 63, 300),
    ("u8", "제4장 방사성폐기물", "rule", 64, 88, 600),
    ("u9", "제5장 포장 및 운반", "rule", 89, 128, 1100),
    ("u10", "제6장 저장용기 + 별표", "rule", 129, 134, 200),
    ("d1", "시행령 제1장 총칙", "dec", 1, 10, 200),
    ("d5", "시행령 제5장 방사성동위원소등 관리", "dec", 79, 95, 400),
    ("d6", "시행령 제6장 폐기 및 운반 등", "dec", 96, 114, 350),
    ("d7", "시행령 제7장 방사선피폭선량의 판독", "dec", 115, 116, 50),
]
GOAL = sum(u[5] for u in UNITS)  # 6,000
UNIT_IDS = {u[0] for u in UNITS} - set()

REF = re.compile(r"(시행령|규칙)|제\d+조(?:의\d+)?")


def refs(src):
    """근거 문자열 → 조문 key 목록 (순서 유지, 중복 제거)."""
    mode, out = "rule", []
    for m in REF.finditer(str(src)):
        if m.group(1):
            mode = "dec" if m.group(1) == "시행령" else "rule"
            continue
        k = ("시행령 " if mode == "dec" else "") + m.group(0)
        if k not in out: out.append(k)
    return out


def key_of(a, src):
    return ("시행령 " if src == "dec" else "") + a["no"]


def art_num(no):
    m = re.search(r"제(\d+)조", no)
    return int(m.group(1)) if m else None


def unit_of_key(key):
    src = "dec" if key.startswith("시행령") else "rule"
    n = art_num(key)
    for u, _, s, a, b, _ in UNITS:
        if s == src and n is not None and a <= n <= b:
            return u
    return None


def all_arts():
    """[(key, 조문, 원문 종류)] — 규칙 다음 시행령."""
    return [(a["no"], a, "rule") for a in RULE_ARTS] + [("시행령 " + a["no"], a, "dec") for a in DEC_ARTS]
