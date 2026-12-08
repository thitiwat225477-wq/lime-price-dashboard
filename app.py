import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="แดชบอร์ดราคามะนาว", page_icon="🍋", layout="wide")

GREEN, TEAL, LIGHT = "#1B8F72", "#40917F", "#8DBFB0"
MONTHS_TH = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]

st.markdown(
    f"""<style>
    h1, h2, h3 {{ color: {TEAL}; }}
    [data-testid="stMetric"] {{ background: rgba(64,145,127,0.15); border-left: 6px solid {GREEN};
        padding: 12px 16px; border-radius: 8px; }}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_data
def load():
    df = pd.read_csv("lime_price_clean.csv", parse_dates=["date"])
    monthly = pd.read_csv("lime_price_monthly.csv", index_col=0, parse_dates=True)
    try:
        fc = pd.read_csv("lime_price_forecast.csv", index_col=0, parse_dates=True)
    except FileNotFoundError:
        fc = None
    return df, monthly, fc


df, monthly, fc = load()
df["year_be"] = df["date"].dt.year + 543
df["month"] = df["date"].dt.month
df["month_th"] = df["month"].map(lambda m: MONTHS_TH[m - 1])

# ---------- แถบตัวกรองด้านข้าง ----------
years = sorted(df["year_be"].unique())
PRESETS = {
    "ทุกเดือน": MONTHS_TH,
    "ช่วงแพง (มี.ค.–พ.ค.)": ["มี.ค.", "เม.ย.", "พ.ค."],
    "ช่วงถูก (มิ.ย.–ส.ค.)": ["มิ.ย.", "ก.ค.", "ส.ค."],
    "เลือกเอง": None,
}


def reset_filters():
    st.session_state["yr"] = (years[0], years[-1])
    st.session_state["preset"] = "ทุกเดือน"
    st.session_state["pr"] = "เฉลี่ย"
    st.session_state["ma"] = 30


with st.sidebar:
    st.header("🔎 ตัวกรองข้อมูล")
    st.button("↺ ล้างตัวกรองทั้งหมด", on_click=reset_filters, width="stretch")
    st.divider()

    st.markdown("**📅 ช่วงปี (พ.ศ.)**")
    y1, y2 = st.select_slider("ช่วงปี", options=years, value=(years[0], years[-1]),
                              key="yr", label_visibility="collapsed")

    st.markdown("**🗓️ ช่วงเดือน**")
    preset = st.radio("ช่วงเดือน", list(PRESETS), key="preset", label_visibility="collapsed")
    if preset == "เลือกเอง":
        sel_months = st.multiselect("เลือกเดือนที่ต้องการ", MONTHS_TH, default=["มี.ค.", "เม.ย.", "พ.ค."],
                                    key="months_custom")
    else:
        sel_months = PRESETS[preset]

    st.markdown("**💰 ประเภทราคา**")
    pr_choice = st.radio("ประเภทราคา", ["เฉลี่ย", "ต่ำสุด", "สูงสุด"], horizontal=True, key="pr",
                         label_visibility="collapsed")
    price_label = "ราคา" + pr_choice
    col = {"เฉลี่ย": "price_avg", "ต่ำสุด": "price_min", "สูงสุด": "price_max"}[pr_choice]

    st.markdown("**📈 เส้นแนวโน้ม**")
    ma = st.select_slider("ค่าเฉลี่ยเคลื่อนที่", options=[1, 7, 14, 30, 60, 90], value=30, key="ma",
                          format_func=lambda d: "ไม่แสดง" if d == 1 else f"{d} วัน",
                          help="เส้นที่เฉลี่ยราคาย้อนหลังหลายวัน ช่วยให้เห็นแนวโน้มชัดขึ้น ค่ามากเส้นยิ่งเรียบ")

f = df[(df["year_be"].between(y1, y2)) & df["month_th"].isin(sel_months)].copy()

with st.sidebar:
    st.divider()
    st.caption(f"กำลังแสดง **{len(f):,} วัน** · ปี {y1}–{y2} · {len(sel_months)} เดือน")
    st.caption("ที่มาข้อมูล: กรมการค้าภายใน กระทรวงพาณิชย์ (ราคาขายส่งมะนาว เบอร์ 1-2)")

st.title("🍋 แดชบอร์ดราคามะนาวขายส่ง")
st.caption("สำหรับร้านอาหาร แม่ค้า และเกษตรกร เพื่อวางแผนซื้อขายมะนาว")

if f.empty:
    st.warning("ไม่มีข้อมูลตามตัวกรองที่เลือก กรุณาปรับตัวกรองด้านซ้าย")
    st.stop()

# ---------- ตัวชี้วัดหลัก ----------
latest = df.iloc[-1]
mx, mn = f.loc[f[col].idxmax()], f.loc[f[col].idxmin()]
k1, k2, k3, k4 = st.columns(4)
k1.metric("ราคาล่าสุด (เฉลี่ย)", f"{latest['price_avg']:.2f} บาท/ผล", latest["date"].strftime("%d/%m/%Y"), delta_color="off")
k2.metric(f"{price_label}ในช่วงที่เลือก", f"{f[col].mean():.2f} บาท/ผล")
k3.metric("แพงที่สุด", f"{mx[col]:.2f} บาท/ผล", mx["date"].strftime("%d/%m/%Y"), delta_color="off")
k4.metric("ถูกที่สุด", f"{mn[col]:.2f} บาท/ผล", mn["date"].strftime("%d/%m/%Y"), delta_color="off")

tab1, tab2, tab3, tab4 = st.tabs(["แนวโน้มราคา", "ฤดูกาลและรายปี", "พยากรณ์ 12 เดือน", "ข้อมูลดิบ"])

# ---------- แท็บ 1 ----------
with tab1:
    s = f.set_index("date")[col]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.index, y=s.values, name=price_label, line=dict(color=LIGHT, width=1.5)))
    if ma > 1:
        fig.add_trace(go.Scatter(x=s.index, y=s.rolling(ma, min_periods=1).mean(),
                                 name=f"ค่าเฉลี่ยเคลื่อนที่ {ma} วัน", line=dict(color=GREEN, width=3)))
    fig.update_layout(title=f"{price_label}รายวัน (บาท/ผล)", template="plotly_white", height=430,
                      yaxis_title="บาท/ผล", legend=dict(orientation="h", y=-0.2))
    st.plotly_chart(fig, width="stretch")

# ---------- แท็บ 2 ----------
with tab2:
    c1, c2 = st.columns(2)
    yr = f.groupby("year_be")[col].mean().reset_index()
    fig = px.bar(yr, x="year_be", y=col, text=yr[col].round(2), color_discrete_sequence=[TEAL],
                 labels={"year_be": "ปี พ.ศ.", col: "บาท/ผล"}, title=f"{price_label}รายปี")
    fig.update_traces(textposition="outside")
    fig.update_layout(template="plotly_white", height=400, xaxis=dict(type="category"))
    c1.plotly_chart(fig, width="stretch")

    fig = px.box(f, x="month_th", y=col, category_orders={"month_th": MONTHS_TH},
                 color_discrete_sequence=[GREEN], labels={"month_th": "เดือน", col: "บาท/ผล"},
                 title="การกระจายของราคาตามเดือน")
    fig.update_layout(template="plotly_white", height=400)
    c2.plotly_chart(fig, width="stretch")

    pv = f.pivot_table(index="year_be", columns="month", values=col, aggfunc="mean")
    pv.columns = [MONTHS_TH[m - 1] for m in pv.columns]
    fig = px.imshow(pv.round(2), text_auto=True, aspect="auto", color_continuous_scale="Greens",
                    labels=dict(x="เดือน", y="ปี พ.ศ.", color="บาท/ผล"), title="ราคาเฉลี่ยแยกตามปีและเดือน")
    fig.update_layout(template="plotly_white", height=380, yaxis=dict(type="category"))
    st.plotly_chart(fig, width="stretch")

# ---------- แท็บ 3 ----------
with tab3:
    if fc is None:
        st.info("ยังไม่พบไฟล์ lime_price_forecast.csv")
    else:
        m = monthly.iloc[:, 0]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=m.index, y=m.values, name="ราคาจริงรายเดือน", line=dict(color=GREEN, width=2)))
        fig.add_trace(go.Scatter(x=fc.index, y=fc["upper"], line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=fc.index, y=fc["lower"], fill="tonexty", fillcolor="rgba(64,145,127,0.25)",
                                 line=dict(width=0), name="ช่วงความเชื่อมั่น 95%"))
        fig.add_trace(go.Scatter(x=fc.index, y=fc["forecast"], name="ค่าพยากรณ์",
                                 line=dict(color=TEAL, width=3, dash="dash")))
        fig.update_layout(title="พยากรณ์ราคาเฉลี่ยรายเดือนล่วงหน้า 12 เดือน (บาท/ผล)", template="plotly_white",
                          height=430, yaxis_title="บาท/ผล", legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch")

        cheap, dear = fc["forecast"].idxmin(), fc["forecast"].idxmax()
        a, b = st.columns(2)
        a.success(f"**เดือนที่คาดว่าถูกที่สุด:** {MONTHS_TH[cheap.month - 1]} {cheap.year + 543} "
                  f"(ประมาณ {fc.loc[cheap, 'forecast']:.2f} บาท/ผล) เหมาะซื้อเก็บหรือแปรรูป")
        b.error(f"**เดือนที่คาดว่าแพงที่สุด:** {MONTHS_TH[dear.month - 1]} {dear.year + 543} "
                f"(ประมาณ {fc.loc[dear, 'forecast']:.2f} บาท/ผล) ควรเตรียมต้นทุนเผื่อไว้")
        st.caption("แบบจำลอง SARIMA ฝึกจากราคาอดีตเท่านั้น ค่าคลาดเคลื่อนเฉลี่ยในชุดทดสอบราว 0.44 บาท/ผล "
                   "และมักประเมินช่วงราคาพุ่งต่ำกว่าจริง ใช้เป็นแนวทางวางแผน ไม่ใช่ราคาแน่นอน")
        show = fc.copy()
        show.index = [f"{MONTHS_TH[d.month - 1]} {d.year + 543}" for d in show.index]
        show.columns = ["ค่าพยากรณ์", "ขอบล่าง 95%", "ขอบบน 95%"]
        st.dataframe(show.round(2), width="stretch")

# ---------- แท็บ 4 ----------
with tab4:
    out = f[["date", "price_min", "price_max", "price_avg"]].rename(
        columns={"date": "วันที่", "price_min": "ราคาต่ำสุด", "price_max": "ราคาสูงสุด", "price_avg": "ราคาเฉลี่ย"})
    st.dataframe(out.sort_values("วันที่", ascending=False), width="stretch", height=420)
    st.download_button("ดาวน์โหลดข้อมูลที่กรองแล้ว (csv)", out.to_csv(index=False).encode("utf-8-sig"),
                       "lime_price_filtered.csv", "text/csv")

