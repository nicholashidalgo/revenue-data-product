"""Runs the transform, the gates and the publish step on a local Spark with small invented tables."""

from datetime import date, timedelta
from unittest.mock import patch

import pytest
from delta import configure_spark_with_delta_pip
from pyspark.sql import SparkSession

from dq import checks
from dq.transform import build_curated

CAND, SILVER, RUNS = "staging.candidate", "silver.sales", "ops.runs"
TODAY = date.today()


@pytest.fixture(scope="session")
def spark(tmp_path_factory):
    root = tmp_path_factory.mktemp("lake")
    builder = (
        SparkSession.builder.master("local[2]")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.warehouse.dir", str(root / "wh"))
        .config("spark.sql.shuffle.partitions", "2")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.extraJavaOptions", f"-Dderby.system.home={root}")
    )
    session = configure_spark_with_delta_pip(builder).getOrCreate()
    for schema in ("staging", "silver", "ops"):
        session.sql(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    yield session
    session.stop()


@pytest.fixture(autouse=True)
def clean(spark):
    for table in (CAND, SILVER, RUNS):
        spark.sql(f"DROP TABLE IF EXISTS {table}")


def fact(n, status="Completed", customer=1, day=TODAY, revenue=90.0):
    return (n, day, 20260101, customer, 1, 1, 1, 100.0, 60.0, 0.1, 100.0, 10.0, revenue, 60.0,
            30.0, 0.3333, status)


FACT = (
    "transaction_id string, transaction_date date, date_key int, customer_key int, product_key int,"
    "region_key int, quantity int, unit_price double, unit_cost double, discount_pct double,"
    "gross_amount double, discount_amount double, net_revenue double, total_cost double,"
    "gross_margin double, gross_margin_pct double, order_status string"
)


def build(spark, rows):
    customers = spark.createDataFrame(
        [(1, "Example A", "SMB", 1)], "customer_key int, customer_name string, segment string, region_key int")
    products = spark.createDataFrame(
        [(1, "Widget", "Parts")], "product_key int, product_name string, product_category string")
    dates = spark.createDataFrame(
        [(20260101, 2026, 1, 2026, "Q1", "January")],
        "date_key int, fiscal_year int, fiscal_quarter int, year int, quarter_name string, month_name string")
    frame = build_curated(spark.createDataFrame(rows, FACT), customers, products, dates)
    frame.write.format("delta").mode("overwrite").saveAsTable(CAND)
    return frame


def run(spark, source_rows):
    """Run the final task with the source count stubbed, since there is no Azure SQL here."""
    count = spark.createDataFrame([(source_rows,)], "c bigint")
    with patch("pyspark.sql.readwriter.DataFrameReader.jdbc", return_value=count):
        return checks.check_and_publish(spark, "jdbc:stub", {}, CAND, SILVER, RUNS)


def test_only_completed_sales_are_kept(spark):
    frame = build(spark, [fact("a"), fact("b", "Pending"), fact("c", "Cancelled"), fact("d", "Shipped")])
    assert [r.transaction_id for r in frame.collect()] == ["a"]


def test_clean_run_publishes_and_is_logged(spark):
    build(spark, [fact("a"), fact("b")])
    result = run(spark, 2)
    assert result["sla_status"] == "GREEN"
    assert spark.table(SILVER).count() == 2
    logged = spark.table(RUNS).collect()
    assert len(logged) == 1 and logged[0].checks_passed and logged[0].failure_message is None


@pytest.mark.parametrize(
    ("rows", "source", "message"),
    [
        ([fact("a"), fact("a")], 2, "Duplicate"),
        ([fact("a", revenue=None)], 1, "Nulls in net_revenue"),
        ([fact("a", day=TODAY - timedelta(days=5))], 1, "Freshness"),
        ([fact("a", day=TODAY + timedelta(days=3))], 1, "future"),
        ([fact("a"), fact("b", customer=99)], 2, "drift"),
        ([fact("a", "Pending")], 1, "Row count is zero"),
    ],
)
def test_failed_run_leaves_the_published_table_alone(spark, rows, source, message):
    build(spark, [fact("good")])
    run(spark, 1)
    build(spark, rows)
    with pytest.raises(AssertionError, match=message):
        run(spark, source)
    assert [r.transaction_id for r in spark.table(SILVER).collect()] == ["good"]
    assert sorted(r.checks_passed for r in spark.table(RUNS).collect()) == [False, True]


def test_a_run_that_cannot_be_logged_is_not_published(spark):
    build(spark, [fact("a")])
    with patch.object(checks, "_log_run", side_effect=RuntimeError("no access")):
        with pytest.raises(AssertionError, match="Run log could not be written"):
            run(spark, 1)
    assert not spark.catalog.tableExists(SILVER)


@pytest.mark.parametrize(("lag", "status"), [(0, "GREEN"), (1, "GREEN"), (2, "AMBER"), (3, "RED"), (None, "RED"), (-1, "RED")])
def test_sla_status(lag, status):
    assert checks._sla_status(lag) == status
