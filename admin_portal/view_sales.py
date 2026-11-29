"""Record sales. This data drives the analytics and the students' Trending section."""

import random
from datetime import date, datetime, time, timedelta

import pandas as pd
import streamlit as st

import data_store as ds
import ui


def _generate_demo(foods):
    """Sample sales for the last 14 days. Some dishes get a recent surge, so they trend."""
    rng = random.Random()
    now = datetime.now()
    rows = []
    for food in foods.to_dict("records"):
        base = rng.uniform(0.5, 6)      # overall popularity of this dish
        surge = rng.uniform(0.5, 2.0)   # momentum in the last 7 days
        price = 0.0 if pd.isna(food["price"]) else float(food["price"])
        for days_ago in range(14):
            qty = int(base * (surge if days_ago < 7 else 1) * rng.uniform(0.4, 1.6))
            if qty <= 0:
                continue
            when = (now - timedelta(days=days_ago)).replace(
                hour=rng.randint(9, 16), minute=rng.randint(0, 59), second=0, microsecond=0
            )
            rows.append(
                {
                    "sold_at": min(when, now),
                    "shop_id": food["shop_id"],
                    "food_id": food["food_id"],
                    "food_name": food["food_name"],
                    "quantity": qty,
                    "unit_price": price,
                    "amount": qty * price,
                }
            )
    return ds.append_sales(rows)


def render():
    ui.page_header("Record sales", "Log what each canteen sold. This powers analytics and Trending.")
    ui.show_flash()

    shops = ds.load_shops()
    foods = ds.load_foods()
    if shops.empty or foods.empty:
        st.info("Add canteens and dishes first.", icon=":material/info:")
        return

    st.caption(
        "Enter how many of each dish a canteen sold. Only rows with a quantity above 0 "
        "are saved. These numbers decide the Trending dishes students see."
    )

    shop_ids = shops["shop_id"].tolist()
    names = dict(zip(shops["shop_id"], shops["shop_name"]))
    c1, c2 = st.columns(2)
    shop_id = c1.selectbox(
        "Canteen", shop_ids, format_func=lambda s: names[s], key="sales_shop"
    )
    day = c2.date_input(
        "Sales date", value=date.today(), max_value=date.today(), key="sales_day"
    )

    menu = foods.loc[foods["shop_id"] == shop_id, ["food_id", "food_name", "price"]].copy()
    if menu.empty:
        st.info("This canteen has no dishes yet.")
    else:
        menu["quantity"] = 0
        version = st.session_state.get("sales_version", 0)
        edited = st.data_editor(
            menu,
            hide_index=True,
            width="stretch",
            key=f"sales_editor_{shop_id}_{version}",
            disabled=["food_id", "food_name", "price"],
            column_order=["food_name", "price", "quantity"],
            column_config={
                "food_name": "Dish",
                "price": st.column_config.NumberColumn("Price (₹)", format="%.0f"),
                "quantity": st.column_config.NumberColumn(
                    "Units sold", min_value=0, step=1, format="%d"
                ),
            },
        )

        if st.button("Save sales", type="primary", icon=":material/save:"):
            sold = edited[edited["quantity"].fillna(0) > 0]
            if sold.empty:
                st.warning("Enter a quantity for at least one dish.")
            else:
                when = (
                    datetime.now() if day == date.today()
                    else datetime.combine(day, time(12, 0))
                )
                rows = []
                for r in sold.to_dict("records"):
                    qty = int(r["quantity"])
                    price = 0.0 if pd.isna(r["price"]) else float(r["price"])
                    rows.append(
                        {
                            "sold_at": when,
                            "shop_id": shop_id,
                            "food_id": r["food_id"],
                            "food_name": r["food_name"],
                            "quantity": qty,
                            "unit_price": price,
                            "amount": qty * price,
                        }
                    )
                ds.append_sales(rows)
                st.session_state["sales_version"] = version + 1  # clears the table
                ui.flash(f"Saved {len(rows)} sales entries for {names[shop_id]}.")
                st.rerun()

    with st.expander("Recent entries"):
        recent = ds.load_sales().sort_values("sold_at", ascending=False).head(20)
        if recent.empty:
            st.caption("No sales recorded yet.")
        else:
            st.dataframe(
                recent[["sale_id", "sold_at", "shop_id", "food_name", "quantity", "amount"]],
                hide_index=True,
                width="stretch",
            )
            remove_id = st.selectbox(
                "Remove a mistaken entry (sale ID)",
                recent["sale_id"].astype(str).tolist(),
                key="remove_sale",
            )
            if st.button("Remove entry", icon=":material/delete:"):
                ds.delete_sales([remove_id])
                ui.flash(f"Removed sale {remove_id}.")
                st.rerun()

    with st.expander("Demo tools"):
        st.caption(
            "Generate sample sales for the last 14 days to test the analytics and the "
            "students' Trending section. Delete them before real use."
        )
        if st.button("Generate 14 days of sample sales"):
            count = _generate_demo(foods)
            ui.flash(f"Generated {count} sample sales entries.")
            st.rerun()

        st.divider()
        confirm = st.checkbox("I understand this deletes ALL sales records", key="confirm_clear")
        if st.button("Delete all sales records", disabled=not confirm, icon=":material/delete_forever:"):
            ds.clear_sales()
            ui.flash("All sales records deleted.")
            st.rerun()
