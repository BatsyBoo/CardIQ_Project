import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from data_loader import load_data, get_daily_spend, get_category_spend, get_hourly_spend
from forecaster import forecast_spend, forecast_category, detect_anomalies
from cashback import recommend_card

st.set_page_config(page_title="CardIQ", page_icon="💳", layout="wide")
st.title("💳 CardIQ — Personal Credit Intelligence Dashboard")
st.caption("Powered by Google TimesFM · Know your future spend · Maximize every rupee")

st.sidebar.header("Upload your data")
uploaded_file = st.sidebar.file_uploader(
    "Upload credit_card_transactions.csv", type=["csv"]
)

# View mode toggle
st.sidebar.divider()
view_mode = st.sidebar.radio(
    "View mode",
    ["All Customers (Average)", "Single Customer"],
    index=0
)

if uploaded_file:
    with st.spinner("Loading data..."):
        df_full = load_data(uploaded_file)

    # ── Apply view mode filter ────────────────────────────────
    if view_mode == "Single Customer":
        customer_ids = sorted(df_full["cc_num"].astype(str).unique().tolist())
        selected_customer = st.sidebar.selectbox("Select a customer", customer_ids)
        df = df_full[df_full["cc_num"].astype(str) == selected_customer].copy()
        st.info(f"Showing data for customer: **{selected_customer}**")
        daily = get_daily_spend(df, mode="sum")
    else:
        df = df_full.copy()
        st.info("Showing **average daily spend** across all customers.")
        daily = get_daily_spend(df, mode="average")

    cat_spend = get_category_spend(df)
    hourly    = get_hourly_spend(df)

    st.success(f"Loaded {len(df):,} transactions · "
               f"{df['category'].nunique()} categories · "
               f"{df['date'].nunique()} days of data")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total transactions", f"{len(df):,}")
    col2.metric("Total spend",        f"₹{df['amt'].sum():,.0f}")
    col3.metric("Avg daily spend",    f"₹{daily['y'].mean():,.0f}")
    col4.metric("Top category",
                df.groupby("category")["amt"].sum().idxmax().replace("_"," ").title())

    tab1, tab2, tab3 = st.tabs([
        "📈 Spend Forecast",
        "💰 Cashback Optimizer",
        "🎯 Combined Summary"
    ])

    # ── TAB 1: SPEND FORECAST ─────────────────────────────────
    with tab1:
        st.subheader("Daily spend forecast — next 30 days")
        st.caption("TimesFM forecasts your spending based on historical patterns.")

        with st.spinner("Running TimesFM forecast... (first run loads model ~30 sec)"):
            forecast_df = forecast_spend(daily, horizon=30)
            anomalies   = detect_anomalies(daily)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=daily["ds"], y=daily["y"],
            name="Actual spend", line=dict(color="#378ADD", width=2)
        ))
        fig.add_trace(go.Scatter(
            x=forecast_df["ds"], y=forecast_df["yhat"],
            name="TimesFM forecast",
            line=dict(color="#EF9F27", width=2, dash="dash")
        ))
        fig.add_trace(go.Scatter(
            x=pd.concat([forecast_df["ds"], forecast_df["ds"][::-1]]),
            y=pd.concat([forecast_df["yhat_upper"], forecast_df["yhat_lower"][::-1]]),
            fill="toself", fillcolor="rgba(239,159,39,0.15)",
            line=dict(color="rgba(255,255,255,0)"),
            name="90% confidence interval"
        ))
        anom = anomalies[anomalies["is_anomaly"]]
        if len(anom) > 0:
            fig.add_trace(go.Scatter(
                x=anom["ds"], y=anom["y"], mode="markers",
                name="Unusual spend",
                marker=dict(color="#E24B4A", size=10)
            ))
        fig.update_layout(
            xaxis_title="Date", yaxis_title="Spend (₹)",
            hovermode="x unified", height=420
        )
        st.plotly_chart(fig, use_container_width=True)

        if len(anom) > 0:
            st.warning(f"{len(anom)} day(s) with unusually high spending detected.")
        else:
            st.success("No unusual spending spikes detected.")

        st.divider()
        st.subheader("Spending by hour of day")
        fig2 = px.bar(hourly, x="hour", y="amt",
                      color="amt", color_continuous_scale="Blues",
                      labels={"hour": "Hour (0=midnight)", "amt": "Total spend (₹)"})
        fig2.update_layout(height=300, showlegend=False)
        st.plotly_chart(fig2, use_container_width=True)

    # ── TAB 2: CASHBACK OPTIMIZER ─────────────────────────────
    with tab2:
        st.subheader("Next month spend forecast by category")
        st.caption("TimesFM forecasts spend per category. We match the best card.")

        categories = cat_spend["category"].unique().tolist()
        predicted  = {}

        with st.spinner("Forecasting each category..."):
            for cat in categories:
                series = (cat_spend[cat_spend["category"] == cat]
                          .sort_values("month")["amt"]
                          .reset_index(drop=True))
                try:
                    pred = forecast_category(series, horizon=1)
                    predicted[cat] = max(float(pred[0]), 0)
                except:
                    predicted[cat] = float(series.mean())

        pred_df = pd.DataFrame({
            "Category": [c.replace("_"," ").title() for c in predicted.keys()],
            "Predicted Spend (₹)": [round(v, 2) for v in predicted.values()]
        }).sort_values("Predicted Spend (₹)", ascending=False)

        fig3 = px.bar(pred_df, x="Category", y="Predicted Spend (₹)",
                      color="Predicted Spend (₹)", color_continuous_scale="Teal",
                      title="Predicted spend next month by category")
        fig3.update_layout(height=350)
        st.plotly_chart(fig3, use_container_width=True)

        st.divider()
        st.subheader("Best credit card for next month")
        recommendations = recommend_card(predicted)

        best_card = list(recommendations.keys())[0]
        best_cb   = recommendations[best_card]["total_cashback"]
        worst_cb  = list(recommendations.values())[-1]["total_cashback"]
        savings   = round(best_cb - worst_cb, 2)

        st.success(f"Use **{best_card}** next month → "
                   f"Earn ₹{best_cb:,.0f} cashback "
                   f"(₹{savings:,.0f} more than the worst option)")

        card_df = pd.DataFrame([
            {"Card": card, "Cashback (₹)": data["total_cashback"]}
            for card, data in recommendations.items()
        ])
        fig4 = px.bar(card_df, x="Card", y="Cashback (₹)",
                      color="Cashback (₹)", color_continuous_scale="Greens",
                      title="Estimated cashback by card next month")
        fig4.update_layout(height=350)
        st.plotly_chart(fig4, use_container_width=True)

        st.subheader(f"Cashback breakdown — {best_card}")
        breakdown = recommendations[best_card]["breakdown"]
        bd_df = pd.DataFrame({
            "Category":     [c.replace("_"," ").title() for c in breakdown.keys()],
            "Cashback (₹)": list(breakdown.values())
        }).sort_values("Cashback (₹)", ascending=False)
        st.dataframe(bd_df, use_container_width=True)

    # ── TAB 3: COMBINED SUMMARY ───────────────────────────────
    with tab3:
        st.subheader("Your CardIQ summary")

        total_pred_spend = sum(predicted.values())
        best_card_name   = list(recommendations.keys())[0]
        best_cashback    = recommendations[best_card_name]["total_cashback"]
        top_cat          = max(predicted, key=predicted.get).replace("_"," ").title()

        col1, col2, col3 = st.columns(3)
        col1.metric("Predicted spend next month", f"₹{total_pred_spend:,.0f}")
        col2.metric("Max cashback possible",      f"₹{best_cashback:,.0f}")
        col3.metric("Highest spend category",     top_cat)

        st.divider()
        st.markdown(f"""
        ### Your personalised insights
        - Predicted total spend next month is **₹{total_pred_spend:,.0f}**
        - You spend the most on **{top_cat}**
        - Using **{best_card_name}** will earn you **₹{best_cashback:,.0f}** in cashback
        - You have **{len(anom)} unusual spending day(s)** in your history worth reviewing
        - Your peak spending hour is **{hourly.loc[hourly['amt'].idxmax(), 'hour']}:00**
        - View mode: **{view_mode}**
        """)

else:
    st.info("Upload your credit_card_transactions.csv from the sidebar to get started.")
    st.markdown("""
    **Download the dataset from Kaggle:**
    https://www.kaggle.com/datasets/priyamchoksi/credit-card-transactions-dataset
    """)