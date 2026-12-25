import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Prenatal & Women's Health Care Data Warehouse",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Design System (Light Mode, Burgundy & Teal)
st.markdown("""
<style>
    .stApp { background-color: #F8FAFC; color: #0F172A; }
    header[data-testid="stHeader"] { background: transparent; }
    section[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
    .hero-card {
        background: linear-gradient(135deg, #FFFFFF 0%, #FFF5F7 100%);
        border: 1px solid #E2E8F0; border-left: 6px solid #8B1E3F;
        border-radius: 14px; padding: 22px 26px; margin-bottom: 18px;
        box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    }
    .hero-title { font-size: 1.75rem; font-weight: 700; color: #0F172A; margin: 0 0 6px 0; }
    .hero-subtitle { font-size: 0.96rem; color: #475569; margin: 0; }
    .badge-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
    .badge {
        display: inline-block; padding: 4px 10px; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600; background: #F1F5F9;
        color: #334155; border: 1px solid #E2E8F0;
    }
    .badge-accent { background: #FFF1F2; color: #881337; border-color: #FECDD3; }
    .badge-teal { background: #F0FDFA; color: #115E59; border-color: #CCFBF1; }
    [data-testid="stMetric"] {
        background: #FFFFFF; border: 1px solid #E2E8F0;
        border-top: 3px solid #8B1E3F; border-radius: 12px; padding: 16px 18px;
        box-shadow: 0 1px 6px rgba(15, 23, 42, 0.03);
    }
    [data-testid="stMetricLabel"] { font-size: 0.84rem; color: #475569; font-weight: 600; }
    [data-testid="stMetricValue"] { font-size: 1.7rem; color: #0F172A; font-weight: 700; }
    .stTabs [data-baseweb="tab-list"] { gap: 8px; border-bottom: 1px solid #E2E8F0; padding-bottom: 4px; }
    .stTabs [data-baseweb="tab"] { border-radius: 8px 8px 0 0; padding: 8px 16px; font-weight: 600; color: #475569; }
    .stTabs [aria-selected="true"] {
        color: #8B1E3F !important; background-color: #FFF5F7 !important;
        border-bottom: 2px solid #8B1E3F !important;
    }
    .footer-note {
        font-size: 0.8rem; color: #64748B; text-align: center;
        margin-top: 24px; padding-top: 12px; border-top: 1px solid #E2E8F0;
    }
</style>
""", unsafe_allow_html=True)

PALETTE = ["#8B1E3F", "#2E7D82", "#C05621", "#64748B", "#0F766E", "#A21CAF"]

@st.cache_data
def load_warehouse():
    conn = sqlite3.connect("data/prenatal_dw.sqlite")
    df = pd.read_sql("""
        SELECT f.Appointment_Key, u.User_Key, u.Age_Group, u.Region_Group,
               u.Reminder_Opt_In, u.Follow_Up_Status, d.Full_Date, d.Month, d.Quarter, d.Year,
               s.Service_Type, s.Service_Category, s.Care_Domain, p.Trimester,
               f.Completed_Count, f.Missed_Count, f.Cancelled_Count, f.Rescheduled_Count,
               f.Delay_Days, f.Reminder_Sent_Count, st.Status_Name AS Appointment_Status
        FROM Fact_Healthcare_Utilization f
        JOIN Dim_User u ON f.User_Key = u.User_Key
        JOIN Dim_Date d ON f.Date_Key = d.Date_Key
        JOIN Dim_Healthcare_Service s ON f.Service_Key = s.Service_Key
        JOIN Dim_Pregnancy_Stage p ON f.Stage_Key = p.Stage_Key
        JOIN Dim_Appointment_Status st ON f.Status_Key = st.Status_Key
    """, conn)
    conn.close()
    return df

@st.cache_data
def load_raw_stats():
    raw = pd.read_csv("data/synthetic_appointments_raw.csv")
    return {
        "raw_rows": len(raw),
        "duplicates": int(raw.duplicated().sum()),
        "missing_age": int(raw["Age_Group"].isna().sum()),
        "missing_region": int(raw["Region_Group"].isna().sum()),
    }

df = load_warehouse()
raw_stats = load_raw_stats()

st.markdown("""
<div class="hero-card">
    <h1 class="hero-title">Prenatal &amp; Women's Health Care Data Warehouse</h1>
    <p class="hero-subtitle">OSTİM Technical University • SENG 312 • Star Schema Analytics, ETL Quality &amp; Interpretable Classification</p>
    <div class="badge-row">
        <span class="badge badge-accent">Synthetic Dataset</span>
        <span class="badge badge-teal">Privacy-by-Design (KVKK)</span>
        <span class="badge">Non-Clinical Analytics</span>
        <span class="badge">Star Schema • SQLite</span>
    </div>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("### Filters")
domains = st.sidebar.multiselect("Care Domain", sorted(df["Care_Domain"].unique()), default=sorted(df["Care_Domain"].unique()))
regions = st.sidebar.multiselect("Region Group", sorted(df["Region_Group"].unique()), default=sorted(df["Region_Group"].unique()))
ages = st.sidebar.multiselect("Age Group", sorted(df["Age_Group"].unique()), default=sorted(df["Age_Group"].unique()))
trimesters = st.sidebar.multiselect("Trimester", sorted(df["Trimester"].unique()), default=sorted(df["Trimester"].unique()))

st.sidebar.divider()
st.sidebar.info("All records are artificially generated for academic analytics. No identifiable personal data is stored or displayed.")

fdf = df[
    df["Care_Domain"].isin(domains)
    & df["Region_Group"].isin(regions)
    & df["Age_Group"].isin(ages)
    & df["Trimester"].isin(trimesters)
]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Appointments", f"{len(fdf):,}")
k2.metric("Active Follow-Up Users (Q1)", f"{fdf[fdf['Follow_Up_Status'] == 'Active']['User_Key'].nunique():,}")
comp_rate = (fdf["Completed_Count"].sum() / len(fdf) * 100) if len(fdf) else 0.0
k3.metric("Completion Rate (Q3)", f"{comp_rate:.1f}%")
k4.metric("Missed Appointments", f"{int(fdf['Missed_Count'].sum()):,}")

def style_fig(fig, height=340):
    fig.update_layout(
        height=height, plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        margin=dict(l=20, r=20, t=48, b=20),
        font=dict(color="#1E293B"), title_font=dict(size=15, color="#0F172A"),
        legend_title_text="",
    )
    return fig

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview (Q1–Q8)",
    "Trends & Demographics",
    "Women's Health & Privacy (Q9–Q11)",
    "ETL & Data Mining (J48)",
    "Data Explorer",
])

with tab1:
    if len(fdf) == 0:
        st.info("No records match the selected filters.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st_df = fdf["Appointment_Status"].value_counts().reset_index()
            st_df.columns = ["Status", "Count"]
            fig1 = px.bar(st_df, x="Status", y="Count", color="Status", title="Q2: Appointment Outcomes",
                          color_discrete_sequence=["#8B1E3F", "#2E7D82", "#C05621", "#64748B"], text="Count")
            fig1.update_traces(textposition="outside")
            st.plotly_chart(style_fig(fig1), use_container_width=True)
        with c2:
            rem = fdf.groupby("Reminder_Opt_In").agg(Appointments=("Appointment_Key", "count"), Completion_Rate=("Completed_Count", "mean")).reset_index()
            rem["Completion_Rate"] = (rem["Completion_Rate"] * 100).round(1)
            fig2 = px.bar(rem, x="Reminder_Opt_In", y="Completion_Rate", color="Reminder_Opt_In",
                          title="Q8: Completion Rate by Reminder Opt-In (%)", color_discrete_sequence=["#2E7D82", "#8B1E3F"], text="Completion_Rate")
            fig2.update_traces(texttemplate="%{text}%", textposition="outside")
            fig2.update_yaxes(range=[0, 100])
            st.plotly_chart(style_fig(fig2), use_container_width=True)

        c3, c4 = st.columns(2)
        with c3:
            svc = fdf["Service_Type"].value_counts().reset_index()
            svc.columns = ["Service Type", "Count"]
            fig3 = px.pie(svc, names="Service Type", values="Count", hole=0.45, title="Q4: Healthcare Service Distribution", color_discrete_sequence=PALETTE)
            st.plotly_chart(style_fig(fig3), use_container_width=True)
        with c4:
            tri = fdf.groupby("Trimester")[["Completed_Count", "Missed_Count"]].sum().reset_index()
            tri_melt = tri.melt(id_vars="Trimester", var_name="Outcome", value_name="Count")
            tri_melt["Outcome"] = tri_melt["Outcome"].replace({"Completed_Count": "Completed", "Missed_Count": "Missed"})
            fig4 = px.bar(tri_melt, x="Trimester", y="Count", color="Outcome", barmode="group",
                          title="Q5: Outcomes by Pregnancy Stage", color_discrete_sequence=["#8B1E3F", "#2E7D82"])
            st.plotly_chart(style_fig(fig4), use_container_width=True)

with tab2:
    if len(fdf) == 0:
        st.info("No records match the selected filters.")
    else:
        monthly = fdf.groupby(["Year", "Month"]).agg(Appointments=("Appointment_Key", "count"), Completion_Rate=("Completed_Count", "mean")).reset_index()
        monthly["Period"] = monthly["Year"].astype(str) + "-" + monthly["Month"].astype(str).str.zfill(2)
        monthly["Completion_Rate"] = (monthly["Completion_Rate"] * 100).round(1)
        fig_m = px.line(monthly, x="Period", y="Completion_Rate", markers=True, title="Q3: Monthly Completion Rate Trend (%)", color_discrete_sequence=["#8B1E3F"])
        fig_m.update_yaxes(range=[0, 100])
        st.plotly_chart(style_fig(fig_m, height=320), use_container_width=True)

        c_age, c_reg = st.columns(2)
        with c_age:
            age_df = fdf.groupby(["Age_Group", "Appointment_Status"]).size().reset_index(name="Count")
            fig_a = px.bar(age_df, x="Age_Group", y="Count", color="Appointment_Status", barmode="group",
                           title="Q6: Appointment Outcomes by Age Group", color_discrete_sequence=["#8B1E3F", "#2E7D82", "#C05621", "#64748B"])
            st.plotly_chart(style_fig(fig_a), use_container_width=True)
        with c_reg:
            reg_df = fdf.groupby("Region_Group").agg(Appointments=("Appointment_Key", "count"), Completion_Rate=("Completed_Count", "mean")).reset_index()
            if (reg_df["Appointments"] < 15).any():
                st.warning("Small-group notice: at least one region has fewer than 15 records.")
            reg_df["Completion_Rate"] = (reg_df["Completion_Rate"] * 100).round(1)
            fig_r = px.bar(reg_df, x="Region_Group", y="Appointments", color="Completion_Rate",
                           title="Q7: Regional Volume & Completion Rate (%)", color_continuous_scale=["#CCFBF1", "#2E7D82", "#8B1E3F"])
            st.plotly_chart(style_fig(fig_r), use_container_width=True)

with tab3:
    if len(fdf) == 0:
        st.info("No records match the selected filters.")
    else:
        dom_df = fdf.groupby("Care_Domain").agg(Appointments=("Appointment_Key", "count"), Completion_Rate=("Completed_Count", "mean")).reset_index()
        dom_df["Completion_Rate"] = (dom_df["Completion_Rate"] * 100).round(1)
        fig_d = px.bar(dom_df, x="Care_Domain", y="Completion_Rate", text="Completion_Rate", color="Care_Domain",
                       title="Q9: Completion Rate Across Care Domains (%)", color_discrete_sequence=PALETTE)
        fig_d.update_traces(texttemplate="%{text}%", textposition="outside")
        fig_d.update_yaxes(range=[0, 100])
        st.plotly_chart(style_fig(fig_d, height=340), use_container_width=True)

        st.subheader("Q11: Privacy-Preserving Cross-Tab (Age Group × Care Domain)")
        cross = fdf.groupby(["Care_Domain", "Age_Group"]).size().reset_index(name="Records")
        cross["Published_Count"] = cross["Records"].apply(lambda x: "Suppressed (<10)" if x < 10 else str(x))
        if (cross["Records"] < 10).any():
            st.warning("Cells with fewer than 10 records are suppressed to reduce re-identification risk.")
        st.dataframe(cross[["Care_Domain", "Age_Group", "Published_Count"]].rename(columns={"Care_Domain": "Care Domain", "Age_Group": "Age Group", "Published_Count": "Count"}), use_container_width=True, hide_index=True)

        agg_export = fdf.groupby(["Care_Domain", "Region_Group", "Age_Group"]).agg(Appointments=("Appointment_Key", "count"), Completed=("Completed_Count", "sum")).reset_index()
        agg_export = agg_export[agg_export["Appointments"] >= 10]
        st.download_button("Download Masked Aggregated CSV", agg_export.to_csv(index=False), "public_agg_womens_health.csv", "text/csv")

with tab4:
    st.subheader("ETL & Data Quality Summary")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric("Raw Source Rows", raw_stats["raw_rows"])
    q2.metric("Duplicates Removed", raw_stats["duplicates"])
    q3.metric("Missing Age Group", raw_stats["missing_age"])
    q4.metric("Missing Region Group", raw_stats["missing_region"])
    st.divider()
    st.subheader("Reference Weka J48 Results (10-Fold Cross-Validation)")
    m1, m2, m3 = st.columns(3)
    m1.metric("Accuracy", "79.8%")
    m2.metric("Kappa Statistic", "0.659")
    m3.metric("Majority Baseline", "55.0%")
    cm = pd.DataFrame(
        [[471, 3, 59, 17], [11, 47, 0, 0], [70, 4, 212, 13], [16, 0, 9, 68]],
        index=["Actual: Completed", "Actual: Rescheduled", "Actual: Missed", "Actual: Cancelled"],
        columns=["Pred: Completed", "Pred: Rescheduled", "Pred: Missed", "Pred: Cancelled"],
    )
    st.dataframe(cm, use_container_width=True)

with tab5:
    st.subheader("Warehouse Record Explorer")
    default_cols = ["Appointment_Key", "Care_Domain", "Service_Type", "Age_Group", "Region_Group", "Trimester", "Reminder_Opt_In", "Follow_Up_Status", "Appointment_Status"]
    show_all = st.checkbox("Show all columns (including dates and Delay_Days)")
    st.dataframe((fdf if show_all else fdf[default_cols]).head(200), use_container_width=True, hide_index=True)
    st.download_button("Export Filtered Dataset (CSV)", fdf.to_csv(index=False), "filtered_prenatal_womens_health_dw.csv", "text/csv")

st.markdown('<div class="footer-note">Prenatal &amp; Women\'s Health Care Data Warehouse • OSTİM Technical University • SENG 312 • Synthetic Data Analytics</div>', unsafe_allow_html=True)
