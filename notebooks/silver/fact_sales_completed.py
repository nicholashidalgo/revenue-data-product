# Databricks notebook source
# notebooks/silver/fact_sales_completed.py
from pyspark.sql import SparkSession

from dq.checks import CANDIDATE
from dq.transform import build_curated

spark = SparkSession.builder.getOrCreate()

# --- Config ---
JDBC_URL  = dbutils.secrets.get("kv-revenue", "azsql-jdbc-url")
JDBC_USER = dbutils.secrets.get("kv-revenue", "azsql-user")
JDBC_PWD  = dbutils.secrets.get("kv-revenue", "azsql-password")
JDBC_PROPS = {
    "user": JDBC_USER,
    "password": JDBC_PWD,
    "driver": "com.microsoft.sqlserver.jdbc.SQLServerDriver",
    "encrypt": "true",
    "trustServerCertificate": "false",
}


# --- Extract ---
fact         = spark.read.jdbc(JDBC_URL, "dbo.fact_sales",    properties=JDBC_PROPS)
dim_customer = spark.read.jdbc(JDBC_URL, "dbo.dim_customer",  properties=JDBC_PROPS)
dim_product  = spark.read.jdbc(JDBC_URL, "dbo.dim_product",   properties=JDBC_PROPS)
dim_date     = spark.read.jdbc(JDBC_URL, "dbo.dim_date",      properties=JDBC_PROPS)

# --- Transform: governed "Completed only" realized-revenue rule ---
curated = build_curated(fact, dim_customer, dim_product, dim_date)

# --- Load: full overwrite of the candidate table. Consumers never read this table.
# The DQ task checks it and publishes it to revenue.silver.fact_sales_completed. ---
(
    curated.write
        .format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .partitionBy("fiscal_year", "fiscal_quarter")
        .saveAsTable(CANDIDATE)
)
