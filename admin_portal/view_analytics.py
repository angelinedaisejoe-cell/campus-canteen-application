"""Sales analytics: which canteen sells more, which dishes sell fastest."""

import html

import pandas as pd
import streamlit as st

import data_store as ds
import ui

PERIODS = {"Last 7 days": 7, "Last 30 days": 30, "All time": None}


def _change_label(recent, previous):
    if previous <= 0:
        return "New this week" if recent > 0 else "-"
    pct = (recent - previous) / previous * 100
    return f"{pct:+.0f}%"


def _delta_class(label):
    if label.startswith("+") or label == "New this week":
        return "up"
    if label.startswith("-") and len(label) > 1:
        return "down"
    return "flat"


def _trend_card(rank, name, shop, units, label):
    return f"""
    <div class="trend-card">
      <div class="trend-rank">#{rank} trending</div>
      <div class="trend-name">{html.escape(str(name))}</div>
      <div class="trend-shop">{html.escape(str(shop))}</div>
      <div class="trend-units"><b>{units}</b>units this week</div>
      <span class="trend-delta {_delta_class(label)}">{html.escape(label)} vs last week</span>
    </div>
    """


def render():
    ui.page_header("Sales analytics", "See which canteens and dishes are selling best.")

    shops = ds.load_shops()
    sales = ds.load_sales()

    if sales.empty:
        st.info(
            "No sales recorded yet. Open **Record sales** to add numbers, or use its "
            "Demo tools to generate sample data.",
            icon=":material/info:",
        )
        return

    names = dict(zip(shops["shop_id"], shops["shop_name"]))
    sales = sales.assign(shop_name=sales["shop_id"].map(names).fillna("Removed canteen"))

    period = st.radio("Period", list(PERIODS), horizontal=True)
    days = PERIODS[period]
    df = sales if days is None else sales[
        sales["sold_at"] >= pd.Timestamp.now() - pd.Timedelta(days=days)
    ]
    if df.empty:
        st.info("No sales in this period.")
        return

    by_shop = (
        df.groupby("shop_name")
        .agg(units=("quantity", "sum"), revenue=("amount", "sum"))
        .sort_values("revenue", ascending=False)
    )
    by_item = (
        df.groupby(["food_id", "food_name", "shop_name"], as_index=False)["quantity"]
        .sum()
        .sort_values("quantity", ascending=False)
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Units sold", f"{int(df['quantity'].sum()):,}")
    m2.metric("Revenue", f"₹{df['amount'].sum():,.0f}")
    m3.metric("Top canteen", by_shop.index[0])
    m4.metric("Top dish", by_item.iloc[0]["food_name"])

    # ---- What students see ----
    st.subheader("Trending now")
    st.caption(
        "The 4 dishes with the most units sold in the last 7 days. This is exactly what "
        "students see in the Trending section on their Home page."
    )
    now = pd.Timestamp.now()
    top = ds.trending(days=7, top_n=4)
    if top.empty:
        st.caption("Nothing has sold in the last 7 days, so students see no trending dishes.")
    else:
        previous = ds.units_sold(
            sales, now - pd.Timedelta(days=14), now - pd.Timedelta(days=7)
        ).reindex(top.index).fillna(0)
        info = sales.drop_duplicates("food_id", keep="last").set_index("food_id")
        cols = st.columns(4)
        for rank, (col, food_id) in enumerate(zip(cols, top.index), start=1):
            label = _change_label(top[food_id], previous[food_id])
            col.html(
                _trend_card(
                    rank, info.loc[food_id, "food_name"], info.loc[food_id, "shop_name"],
                    int(top[food_id]), label,
                )
            )

    left, right = st.columns(2)

    with left:
        st.subheader("Canteen ranking")
        st.bar_chart(by_shop["revenue"], y_label="Revenue (₹)", color=ui.PALETTE[0])
        ranking = by_shop.reset_index()
        ranking.insert(0, "rank", range(1, len(ranking) + 1))
        st.dataframe(
            ranking,
            hide_index=True,
            width="stretch",
            column_config={
                "rank": "#",
                "shop_name": "Canteen",
                "units": st.column_config.NumberColumn("Units", format="%d"),
                "revenue": st.column_config.NumberColumn("Revenue (₹)", format="%.0f"),
            },
        )

    with right:
        st.subheader("Top selling dishes")
        top_items = by_item.head(10).assign(
            label=lambda t: t["food_name"] + " (" + t["shop_name"] + ")"
        )
        st.bar_chart(top_items.set_index("label")["quantity"], y_label="Units sold", color=ui.PALETTE[1])
        st.dataframe(
            top_items[["food_name", "shop_name", "quantity"]],
            hide_index=True,
            width="stretch",
            column_config={
                "food_name": "Dish",
                "shop_name": "Canteen",
                "quantity": st.column_config.NumberColumn("Units", format="%d"),
            },
        )

    st.subheader("Daily units sold by canteen")
    daily = df.assign(day=df["sold_at"].dt.normalize()).pivot_table(
        index="day", columns="shop_name", values="quantity", aggfunc="sum", fill_value=0
    )
    n = daily.shape[1]
    st.line_chart(daily, y_label="Units sold", color=ui.PALETTE[:n] if n <= len(ui.PALETTE) else None)

    st.subheader("Best seller in each canteen")
    best = (
        df.groupby(["shop_name", "food_name"], as_index=False)["quantity"].sum()
        .sort_values("quantity", ascending=False)
        .drop_duplicates("shop_name")
        .sort_values("shop_name")
    )
    st.dataframe(
        best,
        hide_index=True,
        width="stretch",
        column_config={
            "shop_name": "Canteen",
            "food_name": "Best-selling dish",
            "quantity": st.column_config.NumberColumn("Units", format="%d"),
        },
    )
