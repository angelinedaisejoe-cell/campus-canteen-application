"""Data access for the admin portal, backed by the shared SQLite database.

The database itself (schema, connections, CSV import) lives in canteen_db.py in the
project root, so the student app and the admin portal always use the same data.
"""

import re
import sys
import time
from pathlib import Path

import pandas as pd
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent          # project root
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import canteen_db as db  # noqa: E402

IMAGE_REL_DIR = "assets/food_images"                    # stored relative to ROOT

AVAILABILITY = ["Available", "Limited", "Sold Out"]
DEFAULT_CATEGORIES = ["Breakfast", "Lunch", "Snacks", "Beverages"]
FOOD_UPDATABLE = ["shop_id", "food_name", "category", "price", "availability", "is_new", "image_path"]


def next_id(existing_ids):
    """Next free ID in the same style as the existing ones (7 -> 8, F009 -> F010)."""
    ids = [str(i) for i in existing_ids]
    if all(i.isdigit() for i in ids):
        return str(max(map(int, ids), default=0) + 1)

    matches = [re.fullmatch(r"(\D*)(\d+)", i) for i in ids]
    matches = [m for m in matches if m]
    if matches:
        prefix, digits = matches[-1].group(1), matches[-1].group(2)
        number = max(int(m.group(2)) for m in matches if m.group(1) == prefix)
        return f"{prefix}{number + 1:0{len(digits)}d}"
    return str(len(ids) + 1)


# ==================================================
# Shops
# ==================================================

def load_shops():
    df = db.read_df(
        "SELECT shop_id, shop_name, building, floor, location_description "
        "FROM shops ORDER BY rowid"
    )
    df["shop_id"] = df["shop_id"].astype(str)
    return df


def save_shops(df):
    """Make the shops table match `df`: update existing rows, insert new ones, delete removed ones."""
    rows = db._rows(df.reindex(columns=db.SHOP_COLS), db.SHOP_COLS)
    keep_ids = {r[0] for r in rows}
    with db.connect() as conn:
        existing = {r[0] for r in conn.execute("SELECT shop_id FROM shops")}
        for shop_id in existing - keep_ids:
            conn.execute("DELETE FROM shops WHERE shop_id = ?", (shop_id,))
        conn.executemany(
            """INSERT INTO shops (shop_id, shop_name, building, floor, location_description)
               VALUES (?, ?, ?, ?, ?)
               ON CONFLICT(shop_id) DO UPDATE SET
                   shop_name = excluded.shop_name,
                   building = excluded.building,
                   floor = excluded.floor,
                   location_description = excluded.location_description""",
            rows,
        )


# ==================================================
# Food items
# ==================================================

def load_foods():
    df = db.read_df(
        "SELECT food_id, shop_id, food_name, category, price, availability, is_new, image_path "
        "FROM food_items ORDER BY rowid"
    )
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["is_new"] = df["is_new"].astype(bool)
    df["availability"] = df["availability"].astype(str)
    df["image_path"] = df["image_path"].fillna("").astype(str)
    return df


def add_food(row):
    """row: dict with food_id, shop_id, food_name, category, price, availability, is_new, image_path."""
    values = (
        str(row["food_id"]), str(row["shop_id"]), row["food_name"], row.get("category"),
        float(row["price"]), row.get("availability", "Available"),
        int(bool(row.get("is_new"))), row.get("image_path") or "",
    )
    db.execute(
        "INSERT INTO food_items (food_id, shop_id, food_name, category, price, "
        "availability, is_new, image_path) VALUES (?,?,?,?,?,?,?,?)",
        values,
    )


def _food_changes(changes):
    """Validate/convert a dict of column -> value for UPDATE statements."""
    cols = [c for c in FOOD_UPDATABLE if c in changes]
    values = []
    for col in cols:
        value = changes[col]
        if col == "is_new":
            value = int(bool(value))
        elif col == "price":
            value = float(value)
        values.append(value)
    return cols, values


def update_food(food_id, changes):
    """changes: dict of column -> new value (only known columns are used)."""
    update_foods([food_id], changes)


def update_foods(food_ids, changes):
    """Apply the same changes to many dishes at once (e.g. mark several as New)."""
    ids = [str(i) for i in food_ids]
    cols, values = _food_changes(changes)
    if not ids or not cols:
        return 0
    assignments = ", ".join(f"{c} = ?" for c in cols)
    marks = ",".join("?" * len(ids))
    db.execute(
        f"UPDATE food_items SET {assignments} WHERE food_id IN ({marks})",
        (*values, *ids),
    )
    return len(ids)


def delete_food(food_id):
    db.execute("DELETE FROM food_items WHERE food_id = ?", (str(food_id),))


def save_image(upload, name, food_id):
    """Save an uploaded photo as a JPEG and return its path relative to the project root.

    A photo is never overwritten, because the student app caches images by path.
    The database stores only this path; the image file itself stays in assets/food_images/.
    """
    folder = ROOT / IMAGE_REL_DIR
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "dish"

    rel = f"{IMAGE_REL_DIR}/{slug}.jpg"
    if (ROOT / rel).exists():
        rel = f"{IMAGE_REL_DIR}/{slug}_{food_id}_{int(time.time())}.jpg"

    with Image.open(upload) as img:
        ImageOps.exif_transpose(img).convert("RGB").save(ROOT / rel, quality=90)
    return rel


# ==================================================
# Sales
# ==================================================

def load_sales():
    df = db.read_df(
        "SELECT sale_id, sold_at, shop_id, food_id, food_name, quantity, unit_price, amount "
        "FROM sales ORDER BY sale_id"
    )
    df["sold_at"] = pd.to_datetime(df["sold_at"], errors="coerce")
    for col in ["quantity", "unit_price", "amount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    return df.dropna(subset=["sold_at"])


def append_sales(rows):
    """rows: list of dicts with sold_at, shop_id, food_id, food_name, quantity, unit_price, amount."""
    values = [
        (
            pd.Timestamp(r["sold_at"]).strftime(db.TIME_FORMAT),
            str(r["shop_id"]), str(r["food_id"]), r["food_name"],
            int(r["quantity"]), float(r["unit_price"]), float(r["amount"]),
        )
        for r in rows
        if int(r["quantity"]) > 0
    ]
    if values:
        db.executemany(
            "INSERT INTO sales (sold_at, shop_id, food_id, food_name, quantity, "
            "unit_price, amount) VALUES (?,?,?,?,?,?,?)",
            values,
        )
    return len(values)


def delete_sales(sale_ids):
    db.executemany("DELETE FROM sales WHERE sale_id = ?", [(int(s),) for s in sale_ids])


def clear_sales():
    with db.connect() as conn:
        conn.execute("DELETE FROM sales")
        conn.execute("DELETE FROM sqlite_sequence WHERE name = 'sales'")


def units_sold(sales, start, end=None):
    """Units sold per food_id between start (inclusive) and end (exclusive)."""
    df = sales[sales["sold_at"] >= start]
    if end is not None:
        df = df[df["sold_at"] < end]
    return df.groupby("food_id")["quantity"].sum()


def trending(days=7, top_n=4):
    """Fastest-selling dishes (Series: food_id -> units).

    Uses the SAME database query as the student app, so admins always see exactly
    what students see.
    """
    units = db.trending_units(days, top_n)
    if units.empty:
        return pd.Series(dtype=float)
    return units.set_index("food_id")["units_sold"]


# ==================================================
# Admin accounts
# ==================================================

def load_admins():
    return db.read_df("SELECT username, full_name, password_hash, created_at FROM admins")


def add_admin(record):
    db.execute(
        "INSERT INTO admins (username, full_name, password_hash, created_at) VALUES (?,?,?,?)",
        (record["username"], record["full_name"], record["password_hash"], record["created_at"]),
    )
