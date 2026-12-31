"""The realized-revenue rule and the joins, kept apart from any connection so they can be tested."""

from __future__ import annotations

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def build_curated(
    fact: DataFrame, dim_customer: DataFrame, dim_product: DataFrame, dim_date: DataFrame
) -> DataFrame:
    """Keep Completed sales only and join the conformed dimensions."""
    return (
        fact.filter(F.col("order_status") == "Completed").alias("f")
        .join(dim_customer.alias("c"), "customer_key", "inner")
        .join(dim_product.alias("p"), "product_key", "inner")
        .join(dim_date.alias("d"), "date_key", "inner")
        .select(
            "f.transaction_id",
            "f.transaction_date",
            "d.fiscal_year",
            "d.fiscal_quarter",
            F.col("d.year").alias("calendar_year"),
            "d.quarter_name",
            "d.month_name",
            F.col("c.customer_key"),
            "c.customer_name",
            F.col("c.segment").alias("customer_segment"),
            F.col("p.product_key"),
            "p.product_name",
            "p.product_category",
            "f.region_key",
            "f.quantity",
            "f.unit_price",
            "f.unit_cost",
            "f.discount_pct",
            "f.gross_amount",
            "f.discount_amount",
            "f.net_revenue",
            "f.total_cost",
            "f.gross_margin",
            "f.gross_margin_pct",
            "f.order_status",
            F.current_timestamp().alias("_ingested_at"),
            F.lit("azsql.dbo.fact_sales").alias("_source_system"),
        )
    )
