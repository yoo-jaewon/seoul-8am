"""서울 지하철 시간대 승하차 분석. uv run --with pandas --with scikit-learn python3 분석.py
입력: 지하철_utf8.csv (서울 열린데이터 OA-12252, 이용허락 제한 없음)
출력: 결과.json (영상과 신청서의 숫자는 모두 여기서 읽는다)"""
import json, pandas as pd, numpy as np
from sklearn.cluster import KMeans

d = pd.read_csv("지하철_utf8.csv", thousands=",")
hours = [f"{h:02d}시-{h+1:02d}시" for h in list(range(4, 24)) + [0, 1, 2, 3]]
on = [f"{h} 승차인원" for h in hours]; off = [f"{h} 하차인원" for h in hours]
for c in on + off: d[c] = pd.to_numeric(d[c], errors="coerce").fillna(0)
LAST = int(d["사용월"].max())
m = d[d["사용월"] == LAST].copy()
# 같은 이름 역(환승역)은 합친다
st = m.groupby("지하철역")[on + off].sum()
R = {"기준월": LAST, "역수": int(len(st)), "호선수": int(m["호선명"].nunique())}

tot_on = st[on].sum(); tot_off = st[off].sum()
R["하루평균_전체승차"] = int(tot_on.sum() / 30)
R["시간대별_하차_월합"] = {h: int(v) for h, v in zip(hours, tot_off.values)}
R["시간대별_승차_월합"] = {h: int(v) for h, v in zip(hours, tot_on.values)}
peak_h = hours[int(np.argmax(tot_off.values))]
R["하차_최대시간"] = peak_h
R["08시대_하차비율"] = round(float(tot_off["08시-09시 하차인원"] / tot_off.sum() * 100), 1)
R["07_09_승차비율"] = round(float((tot_on["07시-08시 승차인원"] + tot_on["08시-09시 승차인원"]) / tot_on.sum() * 100), 1)

top_off = st["08시-09시 하차인원"].sort_values(ascending=False).head(15)
R["08시대_하차_상위"] = [{"역": k, "월합": int(v), "하루평균": int(v / 30)} for k, v in top_off.items()]
top_on = st["07시-08시 승차인원"].sort_values(ascending=False).head(15)
R["07시대_승차_상위"] = [{"역": k, "월합": int(v), "하루평균": int(v / 30)} for k, v in top_on.items()]

# 역의 하루 모양: 24시간 승차·하차를 그 역 전체로 나눈 비율
prof = st[on + off].div(st[on + off].sum(axis=1), axis=0).fillna(0)
prof = prof[st[on + off].sum(axis=1) > 30000]
km = KMeans(n_clusters=5, n_init=20, random_state=7).fit(prof.values)
prof["군"] = km.labels_
groups = []
for g in range(5):
    sub = prof[prof["군"] == g]
    c = sub[on + off].mean()
    am_off = c["08시-09시 하차인원"]; am_on = c["07시-08시 승차인원"] + c["08시-09시 승차인원"]
    pm_on = c["18시-19시 승차인원"]; night = c[[f"{h} 승차인원" for h in hours[18:20]]].sum()
    vol = st.loc[sub.index, on + off].sum(axis=1).sort_values(ascending=False)
    groups.append({"군": g, "역수": int(len(sub)), "대표역": list(vol.index[:6]),
                   "아침하차": round(float(am_off), 4), "아침승차": round(float(am_on), 4), "저녁18승차": round(float(pm_on), 4),
                   "모양_승차": [round(float(x), 4) for x in c[on].values], "모양_하차": [round(float(x), 4) for x in c[off].values]})
R["역_무리"] = groups

# 연도별 11월 08시대 하차 합(코로나 전후)
yr = d[d["사용월"] % 100 == 11].groupby("사용월")["08시-09시 하차인원"].sum()
R["해마다_11월_08시대하차"] = {str(k): int(v) for k, v in yr.items()}

# 시차 출근 모의: 상위 20 도착역에서 08시대 하차의 p%가 07시대와 09시대로 반씩 옮기면
top20 = st["08시-09시 하차인원"].sort_values(ascending=False).head(20).index
sim = {}
for p in [10, 20, 30]:
    s = st.loc[top20, off].copy()
    mv = s["08시-09시 하차인원"] * p / 100
    s["08시-09시 하차인원"] -= mv; s["07시-08시 하차인원"] += mv / 2; s["09시-10시 하차인원"] += mv / 2
    before = st.loc[top20, off].max(axis=1).sum(); after = s.max(axis=1).sum()
    sim[str(p)] = {"가장붐비는한시간_전": int(before / 30), "후": int(after / 30), "줄어듦_퍼센트": round(float((before - after) / before * 100), 1)}
R["시차출근_모의_상위20역"] = sim
R["상위20역"] = list(top20)
R["상위20역_08시하차_점유"] = round(float(st.loc[top20, "08시-09시 하차인원"].sum() / st["08시-09시 하차인원"].sum() * 100), 1)
R["상위20역_비율_역수"] = round(20 / len(st) * 100, 1)

# 심사 뒤 더함(12/9): 쏠림의 "몫"이 해마다 어떤가, 군집 비율을 승차만·하차만 기준으로
share = {}
for mon in sorted(d[d["사용월"] % 100 == 11]["사용월"].unique()):
    s = d[d["사용월"] == mon].groupby("지하철역")[on + off].sum()
    t20 = s["08시-09시 하차인원"].sort_values(ascending=False).head(20)
    share[str(int(mon))] = {"상위20역_몫": round(float(t20.sum() / s["08시-09시 하차인원"].sum() * 100), 1),
                            "8시대_하루하차중_몫": round(float(s["08시-09시 하차인원"].sum() / s[off].sum().sum() * 100), 2)}
R["해마다_11월_쏠림몫"] = share
lab = pd.Series(km.labels_, index=prof.index)
for g in groups:
    idx = lab[lab == g["군"]].index; s = st.loc[idx]
    g["아침2시간승차_승차중"] = round(float(((s["07시-08시 승차인원"] + s["08시-09시 승차인원"]) / s[on].sum(axis=1)).mean() * 100), 1)
    g["8시대하차_하차중"] = round(float((s["08시-09시 하차인원"] / s[off].sum(axis=1)).mean() * 100), 1)
    g["8시대하차_서울전체중_몫"] = round(float(s["08시-09시 하차인원"].sum() / st["08시-09시 하차인원"].sum() * 100), 1)
R["역_무리"] = groups
R["여의도_하차_하루"] = {h: int(st.loc["여의도", f"{h} 하차인원"] / 30) for h in ["07시-08시", "08시-09시", "09시-10시"]}
from sklearn.metrics import silhouette_score
R["실루엣_k3부터7"] = {str(k): round(float(silhouette_score(prof[on + off].values, KMeans(n_clusters=k, n_init=20, random_state=7).fit(prof[on + off].values).labels_)), 3) for k in range(3, 8)}
R["하루3만명이상_역수"] = int((st[on + off].sum(axis=1) / 30 > 30000).sum())
json.dump(R, open("결과.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: R[k] for k in ["기준월", "역수", "하루평균_전체승차", "하차_최대시간", "08시대_하차비율", "07_09_승차비율"]}, ensure_ascii=False))
print([ (x["역"], x["하루평균"]) for x in R["08시대_하차_상위"][:8]])
print([ (x["역"], x["하루평균"]) for x in R["07시대_승차_상위"][:8]])
for g in groups: print(g["군"], g["역수"], g["대표역"], g["아침하차"], g["아침승차"])
print(R["해마다_11월_08시대하차"]); print(sim)
