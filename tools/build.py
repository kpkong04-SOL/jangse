"""장세 신호등 원본 대시보드 데이터 6개 -> 앱판 data.json
쓰는 법: python3 tools/build.py raw폴더 data.json
raw폴더에 summary.json checklist.json fg.json semi.json events.json schedule.json
(각각 {"rows":[...]} 모양이거나 rows 배열만 있어도 됨, meta는 없어도 됨)
계좌·개인 정보는 절대 넣지 않는다(이 보관함은 누구나 볼 수 있음)."""
import json, sys, os, datetime

raw, out = sys.argv[1], sys.argv[2]
def rows(name):
    d = json.load(open(os.path.join(raw, name + ".json"), encoding="utf-8"))
    return d["rows"] if isinstance(d, dict) else d
M = "−"
def sgn(x, nd=1, unit="%"):
    s = f"{abs(x):.{nd}f}{unit}"
    return (M if x < 0 else "+") + s if x != 0 else s

S = rows("summary")[0]
SHORT = {2: "2년물 − 기준금리", 3: "회사 빚 금리(하이일드)", 4: "엔/달러", 6: "삼성·하이닉스 이익 전망",
         7: "200일선 위 종목 비율", 8: "빅테크 7곳 이익 전망", 9: "외국인 코스피 매매",
         10: "미국 근원 물가(CPI)", 11: "빅테크 내년 설비투자"}
F = rows("fg")[0]; X = rows("semi")[0]
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
sched = []
for e in rows("schedule"):
    at = e.get("at")
    if at and datetime.datetime.fromisoformat(at) < now:
        continue
    sched.append({"when": e["when"], "what": e["what"], "stage_note": e.get("stage_note", ""), "_at": at or "9999"})
sched.sort(key=lambda e: e["_at"])
for e in sched: e.pop("_at")

def cut(t, n=110):
    t = str(t)
    if len(t) <= n: return t
    i = t.rfind(".", 0, n)
    if i < 40: i = t.rfind("요", 0, n)
    return t[:i + 1] if i >= 40 else t[:n] + "…"

data = {
 "updated_kst": S.get("updated_kst", ""), "as_of_label": S["as_of_label"],
 "light": S["easy_light"], "title": S["easy_title"], "do": S["easy_do"],
 "watch": S["easy_watch"], "good": S["easy_good"],
 **{k: S[k] for k in ("escape_stage", "escape_name", "recovery_stage", "recovery_name", "worsen_on",
                      "danger_on", "recover_on", "red", "next_escape", "next_recovery", "scenario", "scenario_why")},
 "gauges": [{"name": S[f"g{i}_name"], "now": S[f"g{i}_now"], "note": S[f"g{i}_note"], "pct": S[f"g{i}_pct"]}
            for i in (1, 2, 3) if f"g{i}_name" in S],
 "checklist": [{"no": r["no"], "name": SHORT.get(r["no"], r["name"]), "short": r["short"], "light": r["light"],
                "plain": r["plain"]} for r in rows("checklist")],
 "fg": {"score": F["score"], "label": F["label"], "w1": F.get("w1"), "plain": F["plain"], "note": F.get("note", "")},
 "semi": {"light": X["light"], "title": X["title"], "close": f"{X['close']:,.0f}", "chg": sgn(X["chg"], 2),
          "dd": sgn(X["dd"]), "gap200": sgn(X["gap200"]), "plain": cut(X["plain"], 120),
          "note": "단계 계산에는 넣지 않는 SOXL용 참고 칸이에요"},
 "events": [{"level": e["level"], "status": e["status"], "title": e["title"], "plain": cut(e["plain"])}
            for e in sorted(rows("events"), key=lambda e: e.get("order", 99))[:6]],
 "schedule": sched[:4],
}
BAN = ("soxl_qty", "total_usd", "cash_usd", "계좌", "은퇴가즈아", "평가금액")
txt = json.dumps(data, ensure_ascii=False, indent=1)
assert not any(b in txt for b in BAN[:4] + BAN[4:5]), "계좌 정보가 섞였어요 — 올리지 않음"
open(out, "w", encoding="utf-8").write(txt + "\n")
print(data["as_of_label"], data["light"], f"탈출 {data['escape_stage']} · 회복 {data['recovery_stage']}")
