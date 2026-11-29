"""Food items.

A browsable list of dishes. Add / Edit / Delete are buttons that open their own
screen (and a Back button returns to the list). Tick dishes in the list to mark
them as New, or change their status, in bulk.
"""

import html

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps

import data_store as ds
import ui

PAGE_SIZE = 10
ROW_WIDTHS = [0.35, 0.75, 3.0, 0.9, 1.6, 1.0, 1.15]
STATUS_COLORS = {"Available": "green", "Limited": "orange", "Sold Out": "red"}


# ==================================================
# Navigation between screens ("slides")
# ==================================================

def _go(mode, target=None):
    st.session_state["food_mode"] = mode
    st.session_state["food_target"] = target


def _set_page(number):
    st.session_state["food_page"] = number


def _back_button():
    st.button(
        "Back to all dishes", icon=":material/arrow_back:", key="back_btn",
        on_click=_go, args=("list",),
    )


# ==================================================
# Selection + bulk actions (run as button callbacks)
# ==================================================

def _select_all(ids):
    for food_id in ids:
        st.session_state[f"sel_{food_id}"] = True


def _clear_selection():
    for key in [k for k in st.session_state if str(k).startswith("sel_")]:
        st.session_state[key] = False


def _bulk_update(ids, changes, message):
    ds.update_foods(ids, changes)
    _clear_selection()
    ui.flash(f"{message}: {len(ids)} dish(es) updated.")


def _bulk_availability(ids):
    status = st.session_state.get("bulk_avail", "Available")
    _bulk_update(ids, {"availability": status}, f"Status set to {status}")


# ==================================================
# Small helpers
# ==================================================

def _categories(foods):
    existing = set(foods["category"].dropna().astype(str)) - {""}
    return sorted(set(ds.DEFAULT_CATEGORIES) | existing)


@st.cache_data(show_spinner=False)
def _thumb(path, size):
    with Image.open(path) as img:
        return ImageOps.fit(ImageOps.exif_transpose(img).convert("RGB"), (size, size))


def _photo(food):
    rel = food["image_path"]
    if not rel:
        return None
    path = ds.ROOT / rel
    return str(path) if path.exists() else None


def _placeholder(name, big=False):
    letter = html.escape((str(name) or "?")[:1].upper())
    return f'<div class="thumb-ph{" big" if big else ""}">{letter}</div>'


def _name_taken(foods, shop_id, name, ignore_id=None):
    same = foods[
        (foods["shop_id"] == shop_id)
        & (foods["food_name"].astype(str).str.lower() == name.lower())
    ]
    if ignore_id is not None:
        same = same[same["food_id"] != ignore_id]
    return not same.empty


def _food_fields(shops, categories, key, current=None, photo_label="Photo (optional)"):
    """The form fields shared by Add and Edit. Must be called inside st.form."""
    cur = current or {}
    shop_ids = shops["shop_id"].tolist()
    shop_names = dict(zip(shops["shop_id"], shops["shop_name"]))

    shop_index = shop_ids.index(cur["shop_id"]) if cur.get("shop_id") in shop_ids else 0
    shop_id = st.selectbox(
        "Canteen", shop_ids, index=shop_index,
        format_func=lambda s: shop_names[s], key=f"{key}_shop",
    )
    name = st.text_input("Food name", value=cur.get("food_name", ""), key=f"{key}_name")

    c1, c2 = st.columns(2)
    cat_index = categories.index(cur["category"]) if cur.get("category") in categories else 0
    category = c1.selectbox("Category", categories, index=cat_index, key=f"{key}_cat")

    price_now = cur.get("price")
    price_now = 50.0 if price_now is None or pd.isna(price_now) else float(price_now)
    price = c2.number_input(
        "Price (₹)", min_value=0.0, step=5.0, value=price_now, key=f"{key}_price"
    )

    c3, c4 = st.columns(2)
    avail_index = (
        ds.AVAILABILITY.index(cur["availability"])
        if cur.get("availability") in ds.AVAILABILITY else 0
    )
    availability = c3.selectbox(
        "Availability", ds.AVAILABILITY, index=avail_index, key=f"{key}_avail"
    )
    c4.write("")
    is_new = c4.checkbox(
        "Show the New badge to students",
        value=bool(cur.get("is_new", True)), key=f"{key}_new",
    )

    photo = st.file_uploader(photo_label, type=["jpg", "jpeg", "png"], key=f"{key}_photo")
    return {
        "shop_id": shop_id,
        "food_name": name.strip(),
        "category": category,
        "price": price,
        "availability": availability,
        "is_new": is_new,
        "photo": photo,
    }


def _photo_card(food, shop_names):
    """Side card with the dish photo (used on the Edit and Delete screens)."""
    with st.container(border=True):
        photo = _photo(food)
        if photo:
            st.image(_thumb(photo, 420), width="stretch")
        else:
            st.html(_placeholder(food["food_name"], big=True))
        st.markdown(f"**{food['food_name']}**")
        st.caption(
            f"{shop_names.get(food['shop_id'], 'Unknown canteen')}  ·  "
            f"{food['category']}  ·  ID {food['food_id']}"
        )
        st.badge(
            food["availability"], color=STATUS_COLORS.get(food["availability"], "gray")
        )


# ==================================================
# Screen: list
# ==================================================

def _dish_row(food, shop_name):
    food_id = food["food_id"]
    with st.container(border=True, key=f"row_{food_id}"):
        c_sel, c_img, c_info, c_price, c_status, c_edit, c_del = st.columns(
            ROW_WIDTHS, vertical_alignment="center"
        )

        c_sel.checkbox("Select", key=f"sel_{food_id}", label_visibility="collapsed")

        photo = _photo(food)
        if photo:
            c_img.image(_thumb(photo, 112), width=56)
        else:
            c_img.html(_placeholder(food["food_name"]))

        c_info.markdown(f"**{food['food_name']}**")
        c_info.caption(f"{shop_name}  ·  {food['category']}")

        if pd.notna(food["price"]):
            c_price.markdown(f"**₹{food['price']:.0f}**")

        c_status.badge(
            food["availability"], color=STATUS_COLORS.get(food["availability"], "gray")
        )
        if food["is_new"]:
            c_status.badge("New", icon=":material/auto_awesome:", color="violet")

        c_edit.button(
            "Edit", key=f"edit_{food_id}", icon=":material/edit:",
            on_click=_go, args=("edit", food_id), width="stretch",
        )
        c_del.button(
            "Delete", key=f"delete_{food_id}", icon=":material/delete:",
            on_click=_go, args=("delete", food_id), width="stretch",
        )


def _list_screen(shops, foods, categories):
    names = dict(zip(shops["shop_id"], shops["shop_name"]))
    data = foods.assign(shop_name=foods["shop_id"].map(names).fillna("Unknown canteen"))

    # ---- summary + Add button ----
    left, right = st.columns([3, 1], vertical_alignment="center")
    left.markdown(
        f"**{len(foods)}** dishes across **{len(shops)}** canteens"
        f"  ·  **{int(foods['is_new'].sum())}** marked as new"
    )
    right.button(
        "Add new dish", type="primary", icon=":material/add:", key="add_new_btn",
        on_click=_go, args=("add",), width="stretch",
    )

    # ---- filters ----
    with st.container(border=True, key="toolbar"):
        f1, f2, f3, f4, f5 = st.columns([2, 1.4, 1.2, 1.2, 1.1], vertical_alignment="bottom")
        query = f1.text_input("Search", placeholder="Search dishes by name", key="f_search")
        shop = f2.selectbox("Canteen", ["All"] + sorted(names.values()), key="f_shop")
        category = f3.selectbox("Category", ["All"] + categories, key="f_cat")
        status = f4.selectbox("Status", ["All"] + ds.AVAILABILITY, key="f_avail")
        new_only = f5.toggle("New only", key="f_new")

    view = data
    if query:
        view = view[view["food_name"].astype(str).str.contains(query, case=False, regex=False)]
    if shop != "All":
        view = view[view["shop_name"] == shop]
    if category != "All":
        view = view[view["category"] == category]
    if status != "All":
        view = view[view["availability"] == status]
    if new_only:
        view = view[view["is_new"]]
    view = view.iloc[::-1]  # most recently added first

    if view.empty:
        st.info("No dishes match these filters.", icon=":material/search_off:")
        return

    # ---- pagination ----
    signature = (query, shop, category, status, new_only)
    if st.session_state.get("_food_sig") != signature:
        st.session_state["_food_sig"] = signature
        st.session_state["food_page"] = 1
    pages = max(1, -(-len(view) // PAGE_SIZE))
    page_no = min(max(st.session_state.get("food_page", 1), 1), pages)
    start = (page_no - 1) * PAGE_SIZE
    visible = view.iloc[start:start + PAGE_SIZE]
    ids = visible["food_id"].tolist()

    # ---- bulk selection bar ----
    selected = [i for i in ids if st.session_state.get(f"sel_{i}")]
    with st.container(border=True, key="bulk_bar"):
        if selected:
            b0, b1, b2, b3, b4, b5 = st.columns(
                [1.1, 1.3, 1.6, 1.4, 0.9, 0.9], vertical_alignment="center"
            )
            b0.markdown(f"**{len(selected)}** selected")
            b1.button(
                "Mark as new", icon=":material/auto_awesome:", key="bulk_new", type="primary",
                on_click=_bulk_update, args=(selected, {"is_new": True}, "Marked as new"),
                width="stretch",
            )
            b2.button(
                "Remove New tag", icon=":material/label_off:", key="bulk_unnew",
                on_click=_bulk_update, args=(selected, {"is_new": False}, "New tag removed"),
                width="stretch",
            )
            b3.selectbox(
                "Set status", ds.AVAILABILITY, key="bulk_avail", label_visibility="collapsed"
            )
            b4.button(
                "Apply", key="bulk_apply", on_click=_bulk_availability, args=(selected,),
                width="stretch",
            )
            b5.button("Clear", key="bulk_clear", on_click=_clear_selection, width="stretch")
        else:
            h0, h1 = st.columns([3, 1], vertical_alignment="center")
            h0.caption(
                "Tick dishes below to mark them as New or change their status in bulk."
            )
            h1.button(
                "Select all on page", icon=":material/select_all:", key="bulk_all",
                on_click=_select_all, args=(ids,), width="stretch",
            )

    # ---- rows ----
    heads = st.columns(ROW_WIDTHS)
    for col, label in zip(heads, ["", "", "Dish", "Price", "Status", "", ""]):
        if label:
            col.html(f'<span class="col-head">{label}</span>')

    for _, food in visible.iterrows():
        _dish_row(food, food["shop_name"])

    # ---- pager ----
    st.caption(f"Showing {start + 1}-{start + len(visible)} of {len(view)} dishes")
    if pages > 1:
        p1, p2, p3 = st.columns([1, 2, 1], vertical_alignment="center")
        p1.button(
            "Previous", icon=":material/navigate_before:", key="pg_prev",
            disabled=page_no <= 1, on_click=_set_page, args=(page_no - 1,), width="stretch",
        )
        p2.html(f'<div style="text-align:center;color:#7D6859">Page {page_no} of {pages}</div>')
        p3.button(
            "Next", icon=":material/navigate_next:", key="pg_next",
            disabled=page_no >= pages, on_click=_set_page, args=(page_no + 1,), width="stretch",
        )


# ==================================================
# Screen: add
# ==================================================

def _add_screen(shops, foods, categories):
    _back_button()
    st.subheader("Add a new dish")

    form_col, side_col = st.columns([1.6, 1], gap="large")
    with form_col:
        with st.form("add_food_form", border=True):
            values = _food_fields(shops, categories, key="add")
            submitted = st.form_submit_button(
                "Add dish", type="primary", icon=":material/add:", key="add_submit"
            )
    with side_col:
        with st.container(border=True):
            st.markdown("**Tips**")
            st.caption(
                "Keep **Show the New badge** ticked so students see this dish under "
                "What's New. A clear square photo looks best."
            )

    if not submitted:
        return

    if not values["food_name"]:
        st.error("Please enter a food name.")
        return
    if _name_taken(foods, values["shop_id"], values["food_name"]):
        st.error("That canteen already has a dish with this name. Edit the existing one instead.")
        return

    new_id = ds.next_id(foods["food_id"])
    image_path = ""
    if values["photo"] is not None:
        image_path = ds.save_image(values["photo"], values["food_name"], new_id)

    ds.add_food(
        {
            "food_id": new_id,
            "shop_id": values["shop_id"],
            "food_name": values["food_name"],
            "category": values["category"],
            "price": values["price"],
            "availability": values["availability"],
            "is_new": values["is_new"],
            "image_path": image_path,
        }
    )
    _go("list")
    ui.flash(f"Added {values['food_name']} (ID {new_id}).")
    st.rerun()


# ==================================================
# Screen: edit
# ==================================================

def _edit_screen(shops, foods, categories, food_id):
    _back_button()
    current = foods[foods["food_id"] == food_id].iloc[0]
    shop_names = dict(zip(shops["shop_id"], shops["shop_name"]))
    st.subheader(f"Edit {current['food_name']}")

    form_col, side_col = st.columns([1.6, 1], gap="large")
    with form_col:
        with st.form(f"edit_food_form_{food_id}", border=True):
            values = _food_fields(
                shops, categories, key=f"edit_{food_id}",
                current=current.to_dict(), photo_label="Replace photo (optional)",
            )
            submitted = st.form_submit_button(
                "Save changes", type="primary", icon=":material/save:",
                key=f"edit_submit_{food_id}",
            )
    with side_col:
        _photo_card(current, shop_names)

    if not submitted:
        return

    if not values["food_name"]:
        st.error("Please enter a food name.")
        return
    if _name_taken(foods, values["shop_id"], values["food_name"], ignore_id=food_id):
        st.error("That canteen already has another dish with this name.")
        return

    changes = {
        col: values[col]
        for col in ["shop_id", "food_name", "category", "price", "availability", "is_new"]
    }
    if values["photo"] is not None:
        changes["image_path"] = ds.save_image(values["photo"], values["food_name"], food_id)
    ds.update_food(food_id, changes)

    _go("list")
    ui.flash(f"Updated {values['food_name']}.")
    st.rerun()


# ==================================================
# Screen: delete
# ==================================================

def _delete_screen(shops, foods, food_id):
    _back_button()
    row = foods[foods["food_id"] == food_id].iloc[0]
    shop_names = dict(zip(shops["shop_id"], shops["shop_name"]))
    st.subheader("Delete this dish?")

    left, right = st.columns([1, 1.6], gap="large")
    with left:
        _photo_card(row, shop_names)
    with right:
        st.warning(
            f"**{row['food_name']}** will be removed from the menu and from the student "
            "app. Its past sales records are kept for your reports.",
            icon=":material/warning:",
        )
        c1, c2 = st.columns(2)
        if c1.button(
            "Yes, delete dish", key="confirm_delete_btn", icon=":material/delete:",
            width="stretch",
        ):
            ds.delete_food(food_id)
            _go("list")
            ui.flash(f"Deleted {row['food_name']}.")
            st.rerun()
        c2.button("Cancel", key="cancel_delete_btn", on_click=_go, args=("list",), width="stretch")


# ==================================================
# Page
# ==================================================

def render():
    ui.page_header("Food items", "Add, update and organise the menu across every canteen.")
    ui.show_flash()

    shops = ds.load_shops()
    foods = ds.load_foods()
    if shops.empty:
        st.warning("Add a canteen first on the Canteens page.", icon=":material/storefront:")
        return

    categories = _categories(foods)
    mode = st.session_state.get("food_mode", "list")
    target = st.session_state.get("food_target")

    if mode in ("edit", "delete") and foods[foods["food_id"] == target].empty:
        _go("list")
        mode = "list"

    if mode == "add":
        _add_screen(shops, foods, categories)
    elif mode == "edit":
        _edit_screen(shops, foods, categories, target)
    elif mode == "delete":
        _delete_screen(shops, foods, target)
    else:
        _list_screen(shops, foods, categories)
