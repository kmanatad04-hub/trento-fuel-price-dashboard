import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(
    page_title="Trento Fuel Price Dashboard",
    page_icon="⛽",
    layout="wide"
)

DATA_FILE = Path(__file__).parent / "trento_fuel_prices_december_2026.csv"

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_FILE)
    data["Date"] = pd.to_datetime(data["Date"], errors="coerce")
    data["Pump_Price_PHP_per_Liter"] = pd.to_numeric(
        data["Pump_Price_PHP_per_Liter"], errors="coerce"
    )
    data["LOCQPay_Price_PHP_per_Liter"] = pd.to_numeric(
        data["LOCQPay_Price_PHP_per_Liter"], errors="coerce"
    )
    data = data.dropna(subset=[
        "Date", "Fuel_Type", "Pump_Price_PHP_per_Liter",
        "LOCQPay_Price_PHP_per_Liter"
    ])
    return data.sort_values("Date")

st.title("⛽ Fuel Price Trends Dashboard")
st.caption(
    "Descriptive Analysis | SEAOIL Trento, Agusan del Sur | "
    "December 2026"
)

df = load_data()

# Sidebar filters
st.sidebar.header("Dashboard Filters")
fuel_options = sorted(df["Fuel_Type"].dropna().unique().tolist())
selected_fuels = st.sidebar.multiselect(
    "Select fuel type",
    options=fuel_options,
    default=fuel_options
)

date_min = df["Date"].min().date()
date_max = df["Date"].max().date()
selected_dates = st.sidebar.date_input(
    "Select date range",
    value=(date_min, date_max),
    min_value=date_min,
    max_value=date_max
)

filtered = df[df["Fuel_Type"].isin(selected_fuels)].copy()

if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
    start_date, end_date = selected_dates
    filtered = filtered[
        (filtered["Date"].dt.date >= start_date) &
        (filtered["Date"].dt.date <= end_date)
    ]

if filtered.empty:
    st.warning("No records match the selected filters. Please change your filters.")
    st.stop()

# Summary metrics
avg_pump = filtered["Pump_Price_PHP_per_Liter"].mean()
avg_locq = filtered["LOCQPay_Price_PHP_per_Liter"].mean()
avg_savings = (
    filtered["Pump_Price_PHP_per_Liter"] -
    filtered["LOCQPay_Price_PHP_per_Liter"]
).mean()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Recorded Observations", f"{len(filtered):,}")
m2.metric("Average Pump Price", f"₱{avg_pump:,.2f}/L")
m3.metric("Average LOCQPay Price", f"₱{avg_locq:,.2f}/L")
m4.metric("Average Price Difference", f"₱{avg_savings:,.2f}/L")

st.divider()

# Trend chart
st.subheader("1. Fuel Price Trends Over Time")
trend_metric = st.radio(
    "Choose price series",
    ["Pump Price", "LOCQPay Price"],
    horizontal=True
)
price_column = (
    "Pump_Price_PHP_per_Liter"
    if trend_metric == "Pump Price"
    else "LOCQPay_Price_PHP_per_Liter"
)
trend = filtered.copy()
trend["Price per Liter (PHP)"] = trend[price_column]

fig_trend = px.line(
    trend,
    x="Date",
    y="Price per Liter (PHP)",
    color="Fuel_Type",
    markers=True,
    title=f"{trend_metric} by Fuel Type"
)
fig_trend.update_layout(
    xaxis_title="Recorded Date",
    yaxis_title="Price (PHP per Liter)",
    legend_title="Fuel Type"
)
st.plotly_chart(fig_trend, use_container_width=True)

# Price comparison
left, right = st.columns(2)

with left:
    st.subheader("2. Average Price by Fuel Type")
    average_prices = (
        filtered.groupby("Fuel_Type", as_index=False)
        .agg(
            Pump_Price=("Pump_Price_PHP_per_Liter", "mean"),
            LOCQPay_Price=("LOCQPay_Price_PHP_per_Liter", "mean")
        )
    )
    average_long = average_prices.melt(
        id_vars="Fuel_Type",
        value_vars=["Pump_Price", "LOCQPay_Price"],
        var_name="Price Type",
        value_name="Average Price (PHP/L)"
    )
    average_long["Price Type"] = average_long["Price Type"].replace({
        "Pump_Price": "Pump Price",
        "LOCQPay_Price": "LOCQPay Price"
    })
    fig_avg = px.bar(
        average_long,
        x="Fuel_Type",
        y="Average Price (PHP/L)",
        color="Price Type",
        barmode="group"
    )
    st.plotly_chart(fig_avg, use_container_width=True)

with right:
    st.subheader("3. Price Difference by Fuel Type")
    differences = filtered.copy()
    differences["Price Difference (PHP/L)"] = (
        differences["Pump_Price_PHP_per_Liter"] -
        differences["LOCQPay_Price_PHP_per_Liter"]
    )
    diff_summary = (
        differences.groupby("Fuel_Type", as_index=False)
        ["Price Difference (PHP/L)"].mean()
    )
    fig_diff = px.bar(
        diff_summary,
        x="Fuel_Type",
        y="Price Difference (PHP/L)",
        labels={"Fuel_Type": "Fuel Type"}
    )
    st.plotly_chart(fig_diff, use_container_width=True)

# Summary table
st.subheader("4. Descriptive Summary")
summary = (
    filtered.groupby("Fuel_Type")
    .agg(
        Observations=("Date", "count"),
        Average_Pump_Price=("Pump_Price_PHP_per_Liter", "mean"),
        Minimum_Pump_Price=("Pump_Price_PHP_per_Liter", "min"),
        Maximum_Pump_Price=("Pump_Price_PHP_per_Liter", "max"),
        Average_LOCQPay_Price=("LOCQPay_Price_PHP_per_Liter", "mean")
    )
    .reset_index()
)
st.dataframe(
    summary.style.format({
        "Average_Pump_Price": "₱{:.2f}",
        "Minimum_Pump_Price": "₱{:.2f}",
        "Maximum_Pump_Price": "₱{:.2f}",
        "Average_LOCQPay_Price": "₱{:.2f}"
    }),
    use_container_width=True,
    hide_index=True
)

with st.expander("View filtered source records"):
    display_data = filtered.copy()
    display_data["Date"] = display_data["Date"].dt.strftime("%Y-%m-%d")
    st.dataframe(display_data, use_container_width=True, hide_index=True)

st.caption(
    "Data coverage: available recorded observations from December 3–15, 2026. "
    "The records are not a complete daily series for every date in the period. "
    "This dashboard presents descriptive summaries and does not forecast future prices."
)
