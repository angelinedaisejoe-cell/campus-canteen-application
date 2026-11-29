"""Canteens: view, add, edit, delete."""

import streamlit as st

import data_store as ds
import ui


def _blank(series):
    return series.isna() | series.astype(str).str.strip().eq("")


def render():
    ui.page_header("Canteens", "Manage the outlets that appear in the student app.")
    ui.show_flash()

    shops = ds.load_shops()
    foods = ds.load_foods()

    st.caption(
        "Edit cells directly, add a row at the bottom for a new canteen, or select a row "
        "and press Delete. A canteen that still has dishes cannot be removed."
    )
    st.caption(f"Next free canteen ID: **{ds.next_id(shops['shop_id'])}**")

    edited = st.data_editor(
        shops,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        key="shop_editor",
        column_config={
            "shop_id": st.column_config.TextColumn("ID", required=True),
            "shop_name": st.column_config.TextColumn("Canteen name", required=True),
            "building": "Building",
            "floor": "Floor",
            "location_description": "How to find it",
        },
    )

    if st.button("Save canteens", type="primary", icon=":material/save:"):
        data = edited.dropna(how="all").copy()
        data["shop_id"] = data["shop_id"].astype(str).str.strip()

        problems = []
        if _blank(data["shop_id"]).any():
            problems.append("Every canteen needs an ID.")
        if data["shop_id"].duplicated().any():
            problems.append("Canteen IDs must be unique.")
        if _blank(data["shop_name"]).any():
            problems.append("Every canteen needs a name.")

        orphaned = set(foods["shop_id"]) - set(data["shop_id"])
        if orphaned:
            problems.append(
                "These canteens still have dishes, so they cannot be removed: "
                + ", ".join(sorted(orphaned))
            )

        if problems:
            for message in problems:
                st.error(message)
        else:
            ds.save_shops(data)
            ui.flash(f"Saved. {len(data)} canteens.")
            st.rerun()
