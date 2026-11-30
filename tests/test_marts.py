import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from db import get_connection  # noqa: E402


@pytest.fixture(scope="module")
def conn():
    with get_connection() as c:
        yield c


def scalar(conn, sql):
    """Run a query that returns a single value."""
    return conn.execute(sql).fetchone()[0]


# --- grain: one row per key ------------------------------------------------

@pytest.mark.parametrize("table, key", [
    ("marts.dim_products", "product_id"),
    ("marts.dim_sellers", "seller_id"),
    ("marts.dim_customers", "customer_id"),
    ("marts.dim_date", "date_day"),
    ("marts.fct_orders", "order_id"),
    ("marts.fct_order_items", "(order_id, order_item_id)"),
])
def test_key_is_unique(conn, table, key):
    total = scalar(conn, f"SELECT count(*) FROM {table}")
    distinct = scalar(conn, f"SELECT count(DISTINCT {key}) FROM {table}")
    assert total == distinct, f"{table}: {total - distinct} duplicate keys"


# --- no row lost between staging and marts --------------------------------

def test_fct_order_items_keeps_every_item(conn):
    assert scalar(conn, "SELECT count(*) FROM marts.fct_order_items") == \
           scalar(conn, "SELECT count(*) FROM staging.order_items")


def test_fct_orders_keeps_every_order(conn):
    assert scalar(conn, "SELECT count(*) FROM marts.fct_orders") == \
           scalar(conn, "SELECT count(*) FROM staging.orders")


# --- revenue reconciles between the two fact tables -----------------------

def test_revenue_reconciles(conn):
    items = scalar(conn, "SELECT sum(item_total) FROM marts.fct_order_items")
    orders = scalar(conn, "SELECT sum(order_revenue) FROM marts.fct_orders")
    assert items == orders


# --- every fact row points to an existing dimension member ----------------

def test_every_item_has_a_product(conn):
    orphans = scalar(conn, """
        SELECT count(*) FROM marts.fct_order_items f
        LEFT JOIN marts.dim_products p USING (product_id)
        WHERE p.product_id IS NULL
    """)
    assert orphans == 0
#--- Every item has a seller
def test_every_item_has_a_seller(conn):
    orphans = scalar(conn, """
        SELECT count(*) FROM marts.fct_order_items f
        LEFT JOIN marts.dim_sellers s USING (seller_id)
        WHERE s.seller_id IS NULL
    """)
    assert orphans == 0, f"{orphans} items have no seller in dim_sellers"
def test_undelivered_orders_are_never_late(conn):
    bad_rows = scalar(conn, """
        SELECT count(*) FROM marts.fct_orders 
        WHERE delivered_to_customer_at IS NULL AND is_late
    """)
    assert bad_rows== 0,f"{bad_rows} undelivered orders are flagged late"


