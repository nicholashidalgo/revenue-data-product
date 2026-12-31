# Databricks notebook source
# notebooks/dq/run_checks_task.py
# Nicholas Hidalgo
#
# Final task in the Databricks Workflow. Checks the candidate table, then publishes it.
# If any gate fails, the published silver table keeps its previous contents.
# Uses the same secret scope as the silver notebook for reconciliation.

from pyspark.sql import SparkSession

from dq.checks import check_and_publish

spark = SparkSession.builder.getOrCreate()

JDBC_URL = dbutils.secrets.get("kv-revenue", "azsql-jdbc-url")
JDBC_PROPS = {
    "user": dbutils.secrets.get("kv-revenue", "azsql-user"),
    "password": dbutils.secrets.get("kv-revenue", "azsql-password"),
    "driver": "com.microsoft.sqlserver.jdbc.SQLServerDriver",
    "encrypt": "true",
    "trustServerCertificate": "false",
}

result = check_and_publish(
    spark=spark,
    jdbc_url=JDBC_URL,
    jdbc_props=JDBC_PROPS,
)

print(result)
