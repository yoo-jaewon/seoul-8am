"""추가 분석: 가산 하루, 저녁 18시, 호선별 8시대 몰림, 역별 모의. 결과2.json"""
import json, pandas as pd
d = pd.read_csv("지하철_utf8.csv", thousands=",")
hours = [f"{h:02d}시-{h+1:02d}시" for h in list(range(4, 24)) + [0, 1, 2, 3]]
on = [f"{h} 승차인원" for h in hours]; off = [f"{h} 하차인원" for h in hours]
for c in on + off: d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
m = d[d["사용월"] == d["사용월"].max()]
st = m.groupby("지하철역")[on + off].sum()
R = {}
g = st.loc["가산디지털단지"]
R["가산_하차_하루"] = {h: int(g[f"{h} 하차인원"] / 30) for h in hours}
R["가산_승차_하루"] = {h: int(g[f"{h} 승차인원"] / 30) for h in hours}
R["가산_8시대하차_하루비율"] = round(float(g["08시-09시 하차인원"] / g[off].sum() * 100), 1)
top18 = st["18시-19시 승차인원"].sort_values(ascending=False).head(10)
R["18시대_승차_상위"] = [{"역": k, "하루평균": int(v / 30)} for k, v in top18.items()]
tot_on = st[on].sum(); tot_off = st[off].sum()
R["8시대하차_대_18시대승차"] = [int(tot_off["08시-09시 하차인원"]), int(tot_on["18시-19시 승차인원"])]
# 퍼짐: 가장 붐비는 한 시간이 아침(6-10시)/저녁(16-20시), 같은 네 시간 묶음에서 차지하는 비율
am = tot_off[[f"{h:02d}시-{h+1:02d}시 하차인원" for h in range(6, 10)]]
pm = tot_on[[f"{h:02d}시-{h+1:02d}시 승차인원" for h in range(16, 20)]]
R["아침4시간중_8시대비율"] = round(float(am.max() / am.sum() * 100), 1)
R["저녁4시간중_18시대비율"] = round(float(pm.max() / pm.sum() * 100), 1)
ln = m.groupby("호선명")[off].sum()
ln["합"] = ln[off].sum(axis=1)
ln["비"] = ln["08시-09시 하차인원"] / ln["합"] * 100
ln = ln[ln["합"] > 5_000_000].sort_values("08시-09시 하차인원", ascending=False)
R["호선별_8시대하차"] = [{"호선": k, "하루평균": int(r["08시-09시 하차인원"] / 30), "하루중비율": round(float(r["비"]), 1)} for k, r in ln.head(8).iterrows()]
top5 = st["08시-09시 하차인원"].sort_values(ascending=False).head(5).index
sim = []
for s in top5:
    o = st.loc[s, off].astype(float); a = o.copy(); mv = a["08시-09시 하차인원"] * 0.2
    a["08시-09시 하차인원"] -= mv; a["07시-08시 하차인원"] += mv / 2; a["09시-10시 하차인원"] += mv / 2
    sim.append({"역": s, "전": int(o.max() / 30), "후": int(a.max() / 30), "줄어듦": round(float((o.max() - a.max()) / o.max() * 100), 1)})
R["역별_20퍼센트모의"] = sim
# 여의도: 20%가 모두 9시대로 옮기면
o = st.loc["여의도", off].astype(float); a = o.copy(); mv = a["08시-09시 하차인원"] * 0.2
a["08시-09시 하차인원"] -= mv; a["09시-10시 하차인원"] += mv
R["여의도_20퍼센트_모두9시대"] = round(float((o.max() - a.max()) / o.max() * 100), 1)
# 상위 20개 역마다 이동 방향별 효과: 8시대 하차의 20%를 앞(7시대)/뒤(9시대)/반반으로 옮길 때 하차 최대 한 시간이 줄어드는 몫
top20 = st["08시-09시 하차인원"].sort_values(ascending=False).head(20).index
dirs = []
for s in top20:
    o = st.loc[s, off].astype(float); r = {}
    for nm, f7, f9 in [("앞", 1.0, 0.0), ("뒤", 0.0, 1.0), ("반반", 0.5, 0.5)]:
        a = o.copy(); mv = a["08시-09시 하차인원"] * 0.2
        a["08시-09시 하차인원"] -= mv; a["07시-08시 하차인원"] += mv * f7; a["09시-10시 하차인원"] += mv * f9
        r[nm] = round(float((o.max() - a.max()) / o.max() * 100), 1)
    peak = o.idxmax().split(" ")[0]; best = max(r.values())
    if peak != "08시-09시": kind = "8시대가 정점 아님"
    elif all(v >= best - 0.05 for v in r.values()): kind = "어느 쪽이든"
    else:
        win = [k for k, v in r.items() if v >= best - 0.05]
        kind = "앞으로" if "앞" in win else ("뒤로" if "뒤" in win else "반반")
    dirs.append({"역": s, "정점": peak, "앞": r["앞"], "뒤": r["뒤"], "반반": r["반반"], "판정": kind})
R["상위20역_권장방향"] = dirs
json.dump(R, open("결과2.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: R[k] for k in R if k not in ("가산_하차_하루", "가산_승차_하루")}, ensure_ascii=False, indent=0))
print({h: R["가산_하차_하루"][h] for h in hours[2:8]}, {h: R["가산_승차_하루"][h] for h in hours[13:17]})
