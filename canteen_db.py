import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "canteen.db"
SCHEMA_VERSION = 1
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

SHOP_COLS = ["shop_id", "shop_name", "building", "floor", "location_description"]
FOOD_COLS = [
    "food_id", "shop_id", "food_name", "category",
    "price", "availability", "is_new", "image_path",
]
SALES_COLS = ["sold_at", "shop_id", "food_id", "food_name", "quantity", "unit_price", "amount"]
ADMIN_COLS = ["username", "full_name", "password_hash", "created_at"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS shops (
    shop_id              TEXT PRIMARY KEY,
    shop_name            TEXT NOT NULL,
    building             TEXT,
    floor                TEXT,
    location_description TEXT
);

CREATE TABLE IF NOT EXISTS food_items (
    food_id      TEXT PRIMARY KEY,
    shop_id      TEXT NOT NULL REFERENCES shops(shop_id)
                     ON UPDATE CASCADE ON DELETE RESTRICT,
    food_name    TEXT NOT NULL,
    category     TEXT,
    price        REAL,
    availability TEXT NOT NULL DEFAULT 'Available',
    is_new       INTEGER NOT NULL DEFAULT 0,
    image_path   TEXT DEFAULT ''
);

-- No foreign keys here on purpose: sales history must survive deleting a dish or canteen.
CREATE TABLE IF NOT EXISTS sales (
    sale_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    sold_at    TEXT NOT NULL,
    shop_id    TEXT NOT NULL,
    food_id    TEXT NOT NULL,
    food_name  TEXT,
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL,
    amount     REAL
);

CREATE TABLE IF NOT EXISTS admins (
    username      TEXT PRIMARY KEY,
    full_name     TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_food_shop   ON food_items(shop_id);
CREATE INDEX IF NOT EXISTS idx_sales_time  ON sales(sold_at);
CREATE INDEX IF NOT EXISTS idx_sales_food  ON sales(food_id);
CREATE INDEX IF NOT EXISTS idx_sales_shop  ON sales(shop_id);
"""

_lock = threading.Lock()
_ready = False


# ==================================================
# Connections
# ==================================================

def _raw_connect():
    conn = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    # WAL lets the student app read while the admin app writes.
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


@contextmanager
def connect():
    """Open a connection; commits on success, rolls back on error, always closes."""
    _ensure_ready()
    conn = _raw_connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def read_df(sql, params=()):
    with connect() as conn:
        return pd.read_sql_query(sql, conn, params=params)


def execute(sql, params=()):
    with connect() as conn:
        conn.execute(sql, params)


def executemany(sql, rows):
    with connect() as conn:
        conn.executemany(sql, rows)


# ==================================================
# Setup + one-time CSV import
# ==================================================

def _ensure_ready():
    global _ready
    if _ready and DB_PATH.exists():
        return
    with _lock:
        if _ready and DB_PATH.exists():
            return
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        conn = _raw_connect()
        try:
            conn.execute("PRAGMA foreign_keys=OFF")  # import may contain loose rows
            conn.executescript(SCHEMA)
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version < SCHEMA_VERSION:
                _import_csvs(conn)
                conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            conn.commit()
        finally:
            conn.close()
        _ready = True


def _csv(name, **kwargs):
    path = DATA_DIR / name
    return pd.read_csv(path, **kwargs) if path.exists() else None


def _rows(df, cols):
    """DataFrame -> list of tuples of plain Python values (NaN becomes NULL)."""
    clean = df.astype(object).where(df.notna(), None)
    return [tuple(rec[c] for c in cols) for rec in clean.to_dict("records")]


def _insert(conn, table, cols, rows):
    marks = ",".join("?" * len(cols))
    conn.executemany(
        f"INSERT OR IGNORE INTO {table} ({','.join(cols)}) VALUES ({marks})", rows
    )


def _import_csvs(conn):
    shops = _csv("shops.csv", dtype=str)
    if shops is not None:
        shops = shops.reindex(columns=SHOP_COLS).dropna(subset=["shop_id", "shop_name"])
        _insert(conn, "shops", SHOP_COLS, _rows(shops, SHOP_COLS))

    foods = _csv("food_items.csv", dtype={"food_id": str, "shop_id": str})
    if foods is not None:
        foods = foods.reindex(columns=FOOD_COLS)
        foods["price"] = pd.to_numeric(foods["price"], errors="coerce")
        foods["is_new"] = (
            foods["is_new"].astype(str).str.lower().isin(["true", "1", "yes"]).astype(int)
        )
        foods["availability"] = foods["availability"].fillna("Available")
        foods["image_path"] = foods["image_path"].fillna("")
        foods = foods.dropna(subset=["food_id", "shop_id", "food_name"])
        _insert(conn, "food_items", FOOD_COLS, _rows(foods, FOOD_COLS))

    sales = _csv("sales.csv", dtype={"food_id": str, "shop_id": str})
    if sales is not None and not sales.empty:
        sales = sales.reindex(columns=SALES_COLS)
        sales["sold_at"] = pd.to_datetime(sales["sold_at"], errors="coerce")
        for col in ["quantity", "unit_price", "amount"]:
            sales[col] = pd.to_numeric(sales[col], errors="coerce")
        sales = sales[sales["quantity"] > 0].dropna(subset=["sold_at", "shop_id", "food_id"])
        sales = sales.sort_values("sold_at")
        sales["sold_at"] = sales["sold_at"].dt.strftime(TIME_FORMAT)
        sales["quantity"] = sales["quantity"].astype(int)
        _insert(conn, "sales", SALES_COLS, _rows(sales, SALES_COLS))

    admins = _csv("admins.csv", dtype=str)
    if admins is not None:
        admins = admins.reindex(columns=ADMIN_COLS).dropna(subset=["username", "password_hash"])
        admins["full_name"] = admins["full_name"].fillna(admins["username"])
        admins["created_at"] = admins["created_at"].fillna(datetime.now().strftime(TIME_FORMAT))
        _insert(conn, "admins", ADMIN_COLS, _rows(admins, ADMIN_COLS))


# ==================================================
# Trending (used by BOTH the student app and the admin analytics)
# ==================================================

TRENDING_SQL = """
SELECT s.food_id AS food_id, SUM(s.quantity) AS units_sold
FROM sales s
JOIN food_items f ON f.food_id = s.food_id      -- only dishes still on the menu
WHERE s.sold_at >= ?
GROUP BY s.food_id
HAVING SUM(s.quantity) > 0
ORDER BY units_sold DESC, s.food_id
LIMIT ?
"""


def trending_units(days=7, top_n=4):
    """The fastest-selling dishes of the last `days` days: columns food_id, units_sold."""
    cutoff = (datetime.now() - timedelta(days=days)).strftime(TIME_FORMAT)
    return read_df(TRENDING_SQL, (cutoff, top_n))
