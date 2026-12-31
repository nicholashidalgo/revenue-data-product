<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/nh-logo-dark.svg" width="80">
  <source media="(prefers-color-scheme: light)" srcset="assets/nh-logo-light.svg" width="80">
  <img alt="NH" src="assets/nh-logo-light.svg" width="80">
</picture>

# Revenue Data Product

**A revenue dataset for Databricks with a published data contract, and quality gates that run before anything is published**

[![Data Contract](https://img.shields.io/badge/Data_Contract-Published-16a34a?style=for-the-badge)](DATA_CONTRACT.md)
[![Architecture](https://img.shields.io/badge/Architecture-View-1e40af?style=for-the-badge)](#architecture)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)](LICENSE)

![Azure SQL](https://img.shields.io/badge/Azure_SQL-0078D4?style=flat&logo=microsoftsqlserver&logoColor=white)
![Databricks](https://img.shields.io/badge/Databricks-FF3621?style=flat&logo=databricks&logoColor=white)
![PySpark](https://img.shields.io/badge/PySpark-E25A1C?style=flat&logo=apachespark&logoColor=white)
![Delta Lake](https://img.shields.io/badge/Delta_Lake-00ADD4?style=flat)
![Unity Catalog](https://img.shields.io/badge/Unity_Catalog-FF3621?style=flat)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=flat&logo=powerbi&logoColor=black)

</div>

---

### What This Does

Productizes the realized-revenue view of sales so Finance and Analytics consume one contracted source instead of reconciling divergent filters across dashboards. All sales data is synthetic. Business rules live in the data layer. Data quality signals live on the runs table. Consumers stay thin and governed. This is a demonstration project and is not presented as a production deployment.

The pipeline: Azure SQL star schema is ingested via JDBC into Databricks. A PySpark transformation applies the Completed-only realized-revenue rule, joins conformed dimensions, and writes a candidate Delta table. The DQ task checks the candidate and publishes it to `revenue.silver.fact_sales_completed` only if every gate passes, so a failed run leaves the last good data in place. A published data contract defines ownership, SLA, grain, semantics, and exclusion policy. A blocking DQ task enforces null, grain, status, and freshness gates plus source-to-curated reconciliation. Every run logs one row to `revenue.ops.fact_sales_completed_runs` with SLA status, drift, and failure detail. A Power BI semantic model that reads the silver table and shows a health tile from the runs table is planned for v1.1.0.

---

### Architecture

```mermaid
flowchart LR
    subgraph Source["Azure SQL (source star schema)"]
        FS["dbo.fact_sales"]
        DC["dbo.dim_customer"]
        DP["dbo.dim_product"]
        DD["dbo.dim_date"]
    end

    subgraph Lakehouse["Databricks Lakehouse"]
        direction TB
        C["revenue.staging.fact_sales_completed_candidate<br/><i>not read by consumers</i>"]
        S["revenue.silver.fact_sales_completed<br/><i>governed product</i>"]
        R["revenue.ops.fact_sales_completed_runs<br/><i>run log + SLA</i>"]
        DQ["dq.checks<br/><i>blocking gates + reconciliation</i>"]
        CT["DATA_CONTRACT.md<br/><i>ownership / SLA / semantics</i>"]
    end

    subgraph Consumers["Consumers"]
        PBI["Power BI (planned)<br/>Finance reporting"]
    end

    FS -->|JDBC| C
    DC -->|JDBC| C
    DP -->|JDBC| C
    DD -->|JDBC| C

    C --> DQ
    DQ -->|publish if every gate passes| S
    DQ --> R
    S --> PBI
    R -.->|health tile| PBI

    CT -.->|governs| S

    classDef source fill:#1e40af,stroke:#1e3a8a,color:#fff
    classDef curated fill:#16a34a,stroke:#15803d,color:#fff
    classDef ops fill:#6b7280,stroke:#374151,color:#fff
    classDef governance fill:#7c3aed,stroke:#5b21b6,color:#fff
    classDef consumer fill:#eab308,stroke:#ca8a04,color:#000

    class FS,DC,DP,DD source
    class S curated
    class R,DQ ops
    class CT governance
    class PBI consumer
```

The silver job reads Azure SQL via JDBC, applies the Completed-only business rule, joins conformed dimensions, and writes a candidate Delta table. The DQ task runs reconciliation and null/grain/SLA checks, publishes the candidate if they pass, and logs one row per run to the `fact_sales_completed_runs` operations table, which is where dataset-level SLA status lives. Bronze is out of scope for v1 to keep the contract surface narrow; a gold aggregate layer is a future iteration.

---

### Platform Walkthrough

Screenshots from the demonstration environments used to build this project.

**1. Source relational schema.** Azure SQL (`EnterpriseSalesAnalytics`) holds the conformed star schema — `dim_customer`, `dim_date`, `dim_product`, `dim_region`, `dim_sales_rep`, and the `fact_sales` / `fact_quota` / `fact_shipments` transaction tables. This is the system of record; no business rules are applied here.

![Source schema](docs/images/source-schema.png)

**2. Databricks JDBC ingestion and transformation.** Databricks reads the source over JDBC into Spark DataFrames, applies the Completed-only realized-revenue rule, and joins conformed dimensions before writing Delta. Credentials resolve from Unity Catalog secret scopes, never from notebook code.

![Databricks ingestion](docs/images/databricks-ingestion.png)

**3. Curated lakehouse output.** An earlier build of the same model in a Microsoft Fabric lakehouse, showing the curated customer dimension. Power BI and operational reporting are intended to read from here, not from raw ingestion, so downstream consumers stay stable as source systems evolve.

![Curated output](docs/images/curated-output.png)

---

### Design Principles

1. The data carries its own health signals. Consumers do not need to check external dashboards to know if the data is trustworthy.
2. Business logic lives at the data layer, not in reports. Reports stay thin, governed, and consistent.
3. The data product has an owner, an SLA, a consumer list, and a published contract. Anything less is a script.
4. SLA is a dataset-level property, not a row-level attribute. Run outcomes live in a separate ops table, never on the transaction fact.
5. Breaking changes require consumer notification, not just a commit.

---

### Operational Visibility

Dataset-level health lives in `revenue.ops.fact_sales_completed_runs`:

| Column | Purpose |
|---|---|
| ![run_id](https://img.shields.io/badge/run__id-1e293b?style=flat-square) | Unique identifier for the pipeline run |
| ![run_timestamp](https://img.shields.io/badge/run__timestamp-1e293b?style=flat-square) | UTC timestamp of the run |
| ![row_count](https://img.shields.io/badge/row__count-1e293b?style=flat-square) | Curated row count produced by the run |
| ![source_row_count](https://img.shields.io/badge/source__row__count-1e293b?style=flat-square) | Source Completed row count at run time |
| ![drift_pct](https://img.shields.io/badge/drift__pct-1e293b?style=flat-square) | Absolute drift between source and curated |
| ![lag_days](https://img.shields.io/badge/lag__days-1e293b?style=flat-square) | Freshness lag at run time |
| ![sla_status](https://img.shields.io/badge/sla__status-1e293b?style=flat-square) | ![GREEN](https://img.shields.io/badge/GREEN-16a34a?style=flat-square) / ![AMBER](https://img.shields.io/badge/AMBER-eab308?style=flat-square) / ![RED](https://img.shields.io/badge/RED-dc2626?style=flat-square) |
| ![checks_passed](https://img.shields.io/badge/checks__passed-1e293b?style=flat-square) | Overall DQ outcome |
| ![failure_message](https://img.shields.io/badge/failure__message-1e293b?style=flat-square) | Populated when `checks_passed = false` |

This is the audit trail and the intended source for the planned Power BI health tile.

---

### Blocking DQ Gates

Every run of the DQ task enforces these checks. Any failure fails the job, and the candidate is not published. A run that cannot be logged also fails.

| Gate | Check | Severity |
|---|---|---|
| ![Completeness](https://img.shields.io/badge/Completeness-dc2626?style=flat-square) | `row_count > 0` on the candidate table | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |
| ![Completeness](https://img.shields.io/badge/Completeness-dc2626?style=flat-square) | Zero nulls in `transaction_id`, `transaction_date`, `customer_key`, `product_key`, `net_revenue`, `order_status` | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |
| ![Policy](https://img.shields.io/badge/Policy-ea580c?style=flat-square) | Zero rows where `order_status != 'Completed'` | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |
| ![Grain](https://img.shields.io/badge/Grain-ea580c?style=flat-square) | `transaction_id` unique across the table | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |
| ![Freshness](https://img.shields.io/badge/Freshness-2563eb?style=flat-square) | `max(transaction_date)` is within the last 2 days and not in the future | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |
| ![Reconciliation](https://img.shields.io/badge/Reconciliation-2563eb?style=flat-square) | Row count drift vs Azure SQL source ≤ 1% | ![Error](https://img.shields.io/badge/Error-dc2626?style=flat-square) |

Referential integrity is enforced at build time via inner joins on `dim_customer`, `dim_product`, and `dim_date`.

---

### SLA Status Logic

| Freshness Lag | Status |
|---|---|
| 0 to 1 day | ![GREEN](https://img.shields.io/badge/GREEN-16a34a?style=flat-square) |
| 2 days | ![AMBER](https://img.shields.io/badge/AMBER-eab308?style=flat-square) |
| 3 days or more, or a date in the future | ![RED](https://img.shields.io/badge/RED-dc2626?style=flat-square) |

Lag is counted in whole days because `transaction_date` is a date. `RED` blocks the run. `AMBER` passes with a warning logged to the runs table.

---

### Repo Layout

```
.
├── notebooks/
│   ├── silver/
│   │   └── fact_sales_completed.py          # JDBC extract + Completed-only transform + candidate write
│   └── dq/
│       └── run_checks_task.py               # Final task: check the candidate, then publish it
├── sql/
│   └── ddl/
│       ├── fact_sales_completed.sql         # Silver Delta DDL + ZORDER
│       └── fact_sales_completed_runs.sql    # Ops runs table DDL
├── dq/
│   ├── checks.py                            # Blocking DQ + reconciliation + run logging + publish
│   └── transform.py                         # Completed-only rule and dimension joins
├── tests/
│   └── test_pipeline.py                     # Local Spark tests of the transform, gates and publish step
├── docs/
│   └── architecture.mmd                     # Mermaid source
├── assets/
│   ├── nh-logo-dark.svg
│   └── nh-logo-light.svg
├── DATA_CONTRACT.md                         # Ownership, SLA, schema, exclusions
├── CHANGELOG.md                             # Versioned changes
├── LICENSE                                  # MIT
└── README.md
```

---

### Running

The Databricks Workflow has two tasks:

1. `notebooks/silver/fact_sales_completed.py`: extract, transform, write `revenue.staging.fact_sales_completed_candidate`
2. `notebooks/dq/run_checks_task.py`: blocking DQ gates, run log, then publish to silver

Both tasks read secrets from the `kv-revenue` scope. Before the first run, apply both DDLs:

```sql
-- Silver table
sql/ddl/fact_sales_completed.sql

-- Ops runs table
sql/ddl/fact_sales_completed_runs.sql
```

The DQ task calls `dq.checks.check_and_publish(spark, jdbc_url, jdbc_props)` so source-to-curated reconciliation runs against the same source system the silver task reads from. One row is appended to `revenue.ops.fact_sales_completed_runs` on every execution, pass or fail.

---

### Tests

```bash
pip install -r requirements-dev.txt   # needs Java 17 or 21
python -m pytest tests -q
```

The tests run the transform, every gate and the publish step on a local Spark with Delta. The Azure SQL count is replaced by a stub, so the JDBC connection and the Databricks Workflow are not covered.

---

### Tech Stack

| Component | Technology |
|---|---|
| ![Source](https://img.shields.io/badge/Source-0078D4?style=flat-square) | Azure SQL Database |
| ![Ingestion](https://img.shields.io/badge/Ingestion-4b5563?style=flat-square) | JDBC (MSSQL driver) |
| ![Transform](https://img.shields.io/badge/Transform-FF3621?style=flat-square) | Databricks (PySpark, Unity Catalog, Delta Lake) |
| ![Orchestration](https://img.shields.io/badge/Orchestration-FF3621?style=flat-square) | Databricks Workflows |
| ![Quality](https://img.shields.io/badge/Quality-dc2626?style=flat-square) | Assertion-based checks run as final job task |
| ![Monitoring](https://img.shields.io/badge/Monitoring-00ADD4?style=flat-square) | `revenue.ops.fact_sales_completed_runs` Delta table |
| ![Consumer](https://img.shields.io/badge/Consumer-F2C811?style=flat-square) | Power BI semantic model (planned) |
| ![Governance](https://img.shields.io/badge/Governance-7c3aed?style=flat-square) | Published data contract + Unity Catalog lineage |

---

### Ownership

Data Product Owner: Nicholas Hidalgo. See [`DATA_CONTRACT.md`](DATA_CONTRACT.md) for SLA, schema, semantics, and exclusion policy. See [`CHANGELOG.md`](CHANGELOG.md) for versioned changes.

---

<div align="center">

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Nicholas_Hidalgo-0A66C2?style=for-the-badge&logo=linkedin)](https://linkedin.com/in/nicholashidalgo)&nbsp;
[![Website](https://img.shields.io/badge/Website-nicholashidalgo.com-000000?style=for-the-badge)](https://nicholashidalgo.com)&nbsp;
[![Email](https://img.shields.io/badge/Email-analytics@nicholashidalgo.com-EA4335?style=for-the-badge&logo=gmail)](mailto:analytics@nicholashidalgo.com)

</div>
