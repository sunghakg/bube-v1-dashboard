# -*- coding: utf-8 -*-
"""🔴 라이브 계좌 화면 — Tq1-B50(TQQQ). 자료 = data/live/tq1b50_status.json
(bube-v1-trader의 tq1b50_report.py가 매 거래일 마감 뒤 만들어 넣는다. API 키 불필요).
이 파일이 없으면(= 라이브가 V1이면) app.py가 예전 V1 라이브 화면을 그대로 보여준다."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

STATUS = Path(__file__).parent / "data" / "live" / "tq1b50_status.json"
SIDE = {"BUY": "매수", "SELL": "매도"}
TYPE = {"MOO": "개장 시장가", "LOO": "개장 지정가", "MOC": "종가 시장가", "LOC": "종가 지정가"}
RED, BLUE = "#E07A84", "#88C0D0"


def load():
    try:
        return json.loads(STATUS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def render(s, ledger, seed, section):
    import altair as alt
    start = pd.Timestamp(s["start"])
    section("🔴", "라이브 실거래 계좌 — Tq1-B50 (TQQQ)",
            f"{s['start']}부터 V1(SOXL) 대신 Tq1-B50으로 운용 · 기준 {s['asof']} 종가 · 갱신 {s.get('updated_at', '')}",
            accent="#BF616A")
    if not s["started"]:
        st.info(f"{s['start']} 개장 때 V1이 남긴 SOXL을 정리하고 Tq1-B50을 시작합니다. 아래는 첫 주문 예정입니다.")
    for n in s["notes"]:
        st.warning(n)

    eq = s["equity"]
    prev = ledger[ledger["date"] < pd.Timestamp(s["asof"])] if ledger is not None else []
    day = None
    if eq and len(prev):
        p = float(prev.iloc[-1]["equity"])
        day = f"{eq - p:+,.2f} ({(eq / p - 1) * 100:+.2f}%) 하루"
    c = st.columns(4)
    c[0].metric("총자산", f"${eq:,.2f}" if eq else "—", day)
    c[1].metric("전환 뒤 수익률", "—" if s["live_since"] is None else f"{s['live_since']:+.2f}%",
                None if s["live_since"] is None else f"{s['live_since'] - s['rule_since']:+.2f}%p 규칙 대비",
                help="전환 첫날 종가를 0%로 놓고 잰 값. 첫날의 SOXL 정리 손익은 빠집니다.")
    c[2].metric("투자 비중", "—" if s["live_weight"] is None else f"{s['live_weight']:.0f}%")
    c[2].caption(f"규칙상 {s['rule_weight']:.0f}%")
    c[3].metric("계좌 전체 수익률", f"{(eq / seed - 1) * 100:+.2f}%" if eq else "—",
                help="V1으로 운용한 기간의 손익이 포함된 값입니다.")
    c[3].caption(f"2026-06-29 \\${seed:,.0f}로 시작")

    left, right = st.columns(2)
    with left:
        st.markdown("##### 지금 상태")
        if s["mode"] == "H":
            st.markdown("**홀딩 모드** — TQQQ 보유" + (" (쏠림 신호로 절반만)" if s["trimmed"] else ""))
        else:
            st.markdown(f"**방어 모드** — {s['slots']}칸 중 {len(s['tiers'])}칸 사용")
            if s["tiers"]:
                st.dataframe(pd.DataFrame([{
                    "칸": f"{t['slot']}번", "매수일": t["date"], "매수가": f"${t['price']:.2f}",
                    "손익": f"{t['pnl_pct']:+.1f}%", "보유": f"{t['held']}/{s['hold_days']}거래일"}
                    for t in s["tiers"]]), hide_index=True, use_container_width=True)
        st.markdown(
            f"- TQQQ \\${s['close']:.2f}, 200일선 \\${s['ma200']:.2f} 대비 **{s['gap_pct']:+.1f}%**\n"
            f"- 200일선은 {'오르는' if s['slope'] > 0 else '내리는'} 중\n"
            f"- 쏠림 신호 {'**켜짐**' if s['crowd_on'] else '꺼짐'} (백분위 {s['crowd_pct']:.0f}%, 20% 미만이면 켜짐)")
    with right:
        st.markdown(f"##### 다음 거래일 주문 ({s['order_date']})")
        if s["next_orders"]:
            st.dataframe(pd.DataFrame([{
                "구분": SIDE[o["side"]], "수량": f"{o['qty']}주", "방식": TYPE[o["type"]],
                "지정가": f"${o['price']:.2f}" if o["price"] is not None else "시장가"}
                for o in s["next_orders"]]), hide_index=True, use_container_width=True)
            for o in s["next_orders"]:
                st.caption(f"{SIDE[o['side']]}: {o['why']}".replace("$", "\\$"))
        else:
            st.markdown("주문 없음")
        for n in s["next_notes"]:
            st.caption(n.replace("$", "\\$"))

    if len(s["series"]) >= 2:
        st.markdown("##### 전환 뒤 수익률 — 실제와 규칙")
        d = pd.DataFrame(s["series"])
        d["date"] = pd.to_datetime(d["date"])
        d = d.rename(columns={"live": "실제 계좌", "rule": "규칙"}).melt("date", var_name="구분", value_name="수익률")
        st.altair_chart(alt.Chart(d).mark_line(strokeWidth=2.5).encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format="%m/%d")),
            y=alt.Y("수익률:Q", title="수익률 (%)"),
            color=alt.Color("구분:N", title=None, scale=alt.Scale(domain=["실제 계좌", "규칙"], range=[RED, BLUE]),
                            legend=alt.Legend(orient="top")),
            strokeDash=alt.StrokeDash("구분:N", legend=None,
                                      scale=alt.Scale(domain=["실제 계좌", "규칙"], range=[[1, 0], [5, 4]])),
            tooltip=[alt.Tooltip("date:T", title="날짜", format="%Y-%m-%d"), "구분:N",
                     alt.Tooltip("수익률:Q", format="+.2f")]).properties(height=240), use_container_width=True)

    if ledger is not None and len(ledger) >= 2:
        st.markdown("##### 계좌 총자산 — V1 기간 포함")
        base = alt.Chart(ledger[["date", "equity"]]).mark_line(strokeWidth=2.5, color=RED).encode(
            x=alt.X("date:T", title=None, axis=alt.Axis(format="%m/%d")),
            y=alt.Y("equity:Q", title="총자산 ($)", scale=alt.Scale(zero=False), axis=alt.Axis(format="$,.0f")),
            tooltip=[alt.Tooltip("date:T", title="날짜", format="%Y-%m-%d"),
                     alt.Tooltip("equity:Q", title="총자산", format="$,.2f")])
        mark = pd.DataFrame({"date": [start], "t": ["Tq1-B50 전환"]})
        rule = alt.Chart(mark).mark_rule(color="#EBCB8B", strokeDash=[4, 4]).encode(x="date:T")
        text = alt.Chart(mark).mark_text(align="right", dx=-6, color="#EBCB8B", fontSize=12).encode(
            x="date:T", y=alt.value(12), text="t:N")
        st.altair_chart((base + rule + text).properties(height=240), use_container_width=True)
        with st.expander("📋 일별 정산 내역"):
            e = ledger.sort_values("date").reset_index(drop=True)
            show = pd.DataFrame({
                "날짜": e["date"].dt.strftime("%Y-%m-%d"),
                "매매법": ["Tq1-B50" if x >= start else "V1" for x in e["date"]],
                "총자산": e["equity"].map("${:,.2f}".format), "현금": e["cash"].map("${:,.2f}".format),
                "하루 손익": e["equity"].diff().map(lambda x: f"${x:+,.2f}" if pd.notna(x) else "—"),
                "하루 수익률": (e["equity"].pct_change() * 100).map(lambda x: f"{x:+.2f}%" if pd.notna(x) else "—")})
            st.dataframe(show.iloc[::-1], hide_index=True, use_container_width=True)
