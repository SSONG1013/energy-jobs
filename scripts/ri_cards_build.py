"""RI 법령 데일리 — 조문 카드·숫자 카드 만들기 (원문에서 자동 생성).

python3 scripts/ri_cards_build.py
- 입력: docs/data/ri-rule.json (규칙 원문)
- 출력: docs/data/ri-cards.json  {"cards": [[단원, 제목, 본문, 꼭 외울 것], ...],
                                   "nums":  [[빈칸 문장, 답, 근거], ...]}
- 조문 카드: 조문을 항(①②…) 단위로 나누고, 길면 호 단위로 다시 나눔. 원문 문장을 그대로 씀.
- 숫자 카드: 원문에서 단위가 붙은 수치(거리·선량·방사능·기간·배수·인원 등)를 빈칸으로 바꿈.
- 제2장 핵물질의 사용(제4~15조)과 부칙은 제외. 원문을 바꾸지 않으므로 내용은 원문과 항상 같다.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs" / "data"
RULE = json.loads((ROOT / "ri-rule.json").read_text(encoding="utf-8"))["arts"]

UNITS = [("u1", 1, 3), ("u3", 16, 34), ("u4", 35, 48), ("u5", 49, 54), ("u6", 55, 58),
         ("u7", 59, 63), ("u8", 64, 88), ("u9", 89, 128), ("u10", 129, 134)]

def unit_of(no):
    m = re.match(r"제(\d+)조", no)
    if not m: return None
    n = int(m.group(1))
    for u, a, b in UNITS:
        if a <= n <= b: return u
    return None

UNIT_WORDS = ("마이크로시버트|밀리시버트|시버트|마이크로그레이|밀리그레이|그레이|테라베크렐|기가베크렐|메가베크렐|킬로베크렐|베크렐|"
              "제곱센티미터|세제곱미터|제곱미터|센티미터|밀리미터|킬로미터|미터|킬로그램|그램|톤|킬로파스칼|메가파스칼|파스칼|기압|리터|"
              "와트|퍼센트|%|시간|개월|주일|주간|주|년|일|분|초|배|인|대|회|층|℃|"
              "mSv|μSv|Sv|TBq|GBq|MBq|kBq|Bq|mm|cm|km|m|kg|kPa|MPa|W|L")
NUM = r"\d+(?:[.,]\d+)*"
PAT = re.compile(
    rf"(?<![제\d.,])({NUM}분의\s?{NUM}|{NUM}\s?(?:천|만|백)?\s?(?:{UNIT_WORDS})(?:/(?:{UNIT_WORDS}))?"
    rf"|(?<=(?:지수는|지수가|합계가) ){NUM}(?=[을를] 초과))"
)
SKIP_AFTER = re.compile(r"^(?:호|항|목|조|란|장|절|\.|의\d)")
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮"
MAX = 420


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def chunks(lines):
    """줄 목록을 MAX 글자 이하 묶음으로 (항·호 경계에서 자름)."""
    out, cur = [], []
    for ln in lines:
        if cur and len(" ".join(cur)) + len(ln) > MAX:
            out.append(cur); cur = []
        cur.append(ln)
    if cur: out.append(cur)
    return out


def num_facts(text):
    return [m.group(1) for m in PAT.finditer(text) if not SKIP_AFTER.match(text[m.end():])]


cards, nums = [], []
seen_num = set()
for a in RULE:
    u = unit_of(a["no"])
    if not u or a["no"] == "제134조": continue  # 제134조 재검토기한은 시험과 무관
    head = f'{a["no"]} {a["t"]}'
    # 항 단위로 나누기
    groups, cur = [], []
    for ln in a["p"]:
        ln = clean(ln)
        if not ln: continue
        if ln[0] in CIRC and cur:
            groups.append(cur); cur = []
        cur.append(ln)
    if cur: groups.append(cur)
    for g in groups:
        para = g[0][0] if g[0][0] in CIRC else ""
        parts = chunks(g)
        for k, part in enumerate(parts):
            title = head + (f" {para}" if para else "") + (f" ({k+1}/{len(parts)})" if len(parts) > 1 else "")
            body = "\n".join(part)
            facts = []
            for f in num_facts(body):
                if f not in facts: facts.append(f)
            refs = sum(len(x) for x in re.findall(r"제\s?\d+조(?:의\s?\d+)?(?:제\d+[항호])*,?", body))
            if refs > 0.25 * len(body): continue  # 다른 조문 번호만 늘어놓은 준용·적용범위 문단은 뺌
            cards.append([u, title, body, " · ".join(facts[:6])])
    # 숫자 카드: 각 줄의 수치를 빈칸으로
    cnt = {}
    for ln in a["p"]:
        for m in PAT.finditer(clean(ln)):
            cnt[m.group(1)] = cnt.get(m.group(1), 0) + 1
    for ln in a["p"]:
        ln = clean(ln)
        for m in PAT.finditer(ln):
            if SKIP_AFTER.match(ln[m.end():]): continue
            ans = m.group(1)
            if re.fullmatch(r"\d{4}\s?년", ans): continue  # 연도 제외
            s, e = m.start(1), m.end(1)
            lo, hi = max(0, s - 70), min(len(ln), e + 50)
            ctx = ("…" if lo else "") + ln[lo:s] + "( ? )" + ln[e:hi] + ("…" if hi < len(ln) else "")
            ctx = re.sub(r"^[" + CIRC + r"]\s*|^\d+\.\s*|^[가-하]\.\s*", "", ctx)
            key = (a["no"], ctx)
            if key in seen_num: continue
            seen_num.add(key)
            nums.append([f'[{a["t"]}] {ctx}', ans, a["no"]])
            # 거꾸로 카드: 수치를 보여 주고 무엇의 기준인지 떠올리기 (답은 원문 문장)
            full = re.sub(r"^[" + CIRC + r"]\s*|^\d+\.\s*|^[가-하]\.\s*", "", ln)
            rkey = (a["no"], "R", ans, full)
            trivial = re.fullmatch(r"\d+", ans) or re.fullmatch(r"1\s?(?:주|일|대|인|회|개월|년)", ans)
            if rkey not in seen_num and len(full) <= 260 and not trivial and cnt.get(ans) == 1:  # 같은 조문에 같은 값이 여러 번 나오면 답이 모호하므로 뺌
                seen_num.add(rkey)
                nums.append([f'[{a["t"]}] 「{ans}」은(는) 무엇의 기준일까요?', full, a["no"], 1])

(ROOT / "ri-cards.json").write_text(
    json.dumps({"cards": cards, "nums": nums}, ensure_ascii=False, indent=0), encoding="utf-8")
print(f"조문 카드 {len(cards)}장 · 숫자 카드 {len(nums)}장")
