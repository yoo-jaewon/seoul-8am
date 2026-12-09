"""웹 지도용 data.json 을 만든다. 숫자는 분석.py·분석2.py 결과와 같은 원자료에서 읽는다.
uv run --with pandas python3 지도데이터.py  (지하철_utf8.csv 가 같은 폴더에 있어야 한다)"""
import json, pandas as pd
d = pd.read_csv("지하철_utf8.csv", thousands=",")
hours = [f"{h:02d}시-{h+1:02d}시" for h in list(range(4, 24)) + [0, 1, 2, 3]]
off = [f"{h} 하차인원" for h in hours]; on = [f"{h} 승차인원" for h in hours]
for c in on + off: d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
LAST = int(d["사용월"].max()); m = d[d["사용월"] == LAST]
st = m.groupby("지하철역")[on + off].sum()
R = json.load(open("결과.json")); R2 = json.load(open("결과2.json")); C = json.load(open("역좌표.json"))
NAME = {0: "주거형", 1: "업무지구형", 2: "주거·환승 혼합형", 3: "종일형", 4: "양방향형"}
# 이름이 무리 크기와 맞는지 확인(153·55·170·72·63)
assert [g["역수"] for g in R["역_무리"]] == [153, 55, 170, 72, 63]
top = {r["역"]: r for r in R2["상위20역_권장방향"]}
rank = {r["역"]: i + 1 for i, r in enumerate(R["08시대_하차_상위"])}
out = []
for p in C["점"]:
    s = p["역"]
    if s not in st.index: continue
    row = st.loc[s]
    o = {"역": s, "유형": NAME[p["군"]], "x": round(p["x"], 5), "y": round(p["y"], 5),
         "하차24": [int(round(row[c] / 30)) for c in off], "승차24": [int(round(row[c] / 30)) for c in on]}
    if s in top: o["권장"] = top[s]
    out.append(o)
meta = {"기준월": LAST, "역수": len(out), "출처": "서울 열린데이터광장 지하철 호선별 역별 시간대별 승하차 인원(OA-12252), 좌표 Wikidata",
        "시간": [h[:3] for h in hours]}
json.dump({"meta": meta, "역": out}, open("../docs/data.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), sum("권장" in o for o in out))
