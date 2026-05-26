# Enterprise Data Product Operating Model

## 1. Purpose

This document defines how the Revenue Data Product is operated as an enterprise data product — from intake and design through active delivery, governed consumption, and lifecycle management. It distinguishes between capabilities already implemented in this repository and reference operating model guidance applicable to a broader enterprise context.

The operating model is technology-neutral where possible. Where it references specific tooling, that tooling is either already present in this repository or is labeled as a reference pattern.

---

## 2. Business Use Case

Finance and analytics teams require a single, authoritative source of realized revenue for reporting, KPI dashboards, and business decisions. Without a governed data product, separate teams apply divergent filters, maintain conflicting definitions of "completed" versus "recognized" revenue, and reconcile discrepancies manually at month-end.

This product encodes the realized-revenue business rule (`order_status = 'Completed'`) at the data layer, enforces it as a blocking data quality gate on every pipeline run, and exposes a published data contract so consumers understand what the table contains, what it excludes, who owns it, and what the SLA is. Finance does not need to re-filter. Analytics does not maintain a parallel copy. The contract surface is narrow and stable.

---

## 3. Users and Stakeholders

| Role | Relationship to Product |
|---|---|
| Data Product Owner | Defines scope, approves schema changes, signs off on SLA, owns the data contract |
| Data Engineer | Builds and maintains the pipeline, DDL, and DQ gates |
| Finance Analyst | Primary consumer via Power BI semantic model |
| Revenue Analytics | Secondary consumer; uses silver table for ad-hoc analysis |
| BI Developer | Builds the Power BI semantic model and health tile against the runs table |
| Data Governance Lead | Reviews data contract, approves breaking changes, maintains catalog entries |
| Platform / Infra | Manages Databricks workspace, Unity Catalog permissions, secret scopes |
| Executive Sponsor | Reviews product value, SLA performance, and roadmap priorities |

---

## 4. Product Scope

**Implemented (v1.0.0):**

- Governed silver table: `revenue.silver.fact_sales_completed`
- Realized-revenue policy: only `order_status = 'Completed'` rows
- Published data contract: ownership, grain, SLA, semantics, exclusions (`DATA_CONTRACT.md`)
- JDBC ingestion from Azure SQL star schema (fact + 3 conformed dimensions)
- Blocking DQ gates: null checks, grain uniqueness, status policy, freshness SLA, source-to-curated reconciliation
- Run log table: `revenue.ops.fact_sales_completed_runs` — one row per run with SLA status, drift, and failure detail
- Lineage columns on curated table: `_ingested_at`, `_source_system`
- Architecture diagram and versioned changelog

**Designed / Planned (v1.1.0):**

- Incremental MERGE load on `transaction_date` partition
- Power BI semantic model with health tile powered by runs table
- DQ failure alerting webhook

**Out of Scope (v1):**

- Bronze landing layer (intentionally excluded to keep contract surface narrow)
- Gold aggregate layer (future iteration)
- In-flight revenue (Pending, Shipped) — requires a separate product
- Corporate actions and return adjustments

---

## 5. Operating Model

### Intake

New requests for changes to the product (schema additions, new consumers, SLA changes) are raised as tracked items against the product backlog. The data product owner reviews each request against the product scope, data contract, and downstream consumer impact before accepting.

Breaking changes are defined in `DATA_CONTRACT.md`: any change to grain, removal of a column, change to an existing column's semantics, or change to the inclusion policy. Breaking changes require consumer notification, contract version increment, and a new table version before production cutover.

Additive changes (new columns, new partitions) are non-breaking and require data contract update and CHANGELOG entry.

### Ownership

The data product owner is responsible for:
- Maintaining the data contract
- Approving schema changes
- SLA commitments to consumers
- Consumer onboarding and offboarding
- Escalation path for DQ failures

Engineering ownership (pipeline, DQ, DDL) may be shared with a data engineering team but the product owner retains accountability for the contract surface and consumer commitments.

### Lifecycle Stages

| Stage | Definition | This Product |
|---|---|---|
| Intake | Business case accepted; product scope defined | Completed — v1.0.0 |
| Design | Data contract drafted; grain, SLA, exclusions defined | Completed — v1.0.0 |
| Build | Pipeline, DQ gates, run log implemented | Completed — v1.0.0 |
| Publish | Data contract published; consumers onboarded | Completed — v1.0.0 |
| Operate | Nightly runs; DQ gates enforced; run log maintained | Active |
| Extend | Incremental load, Power BI model, alerting | Planned — v1.1.0 |
| Deprecate | Consumer migration plan; contract sunset | Not applicable |

### Support Model

- DQ gate failures surface in the Databricks Workflow job status and are logged to `revenue.ops.fact_sales_completed_runs`.
- The runs table is the operational audit trail. Power BI health tile will read from it (planned v1.1.0).
- The product owner reviews SLA status on a scheduled cadence (reference: weekly for a production data product).
- Consumer issues are routed to the product owner, who triages against the data contract.

---

## 6. Architecture

The pipeline architecture is documented in `docs/architecture.mmd` (Mermaid source) and `docs/architecture.png` (rendered).

**Summary:**

```
Azure SQL (source star schema)
  → JDBC (Databricks)
    → PySpark transformation (Completed-only business rule + inner joins)
      → revenue.silver.fact_sales_completed (Delta, Unity Catalog)
        → dq/checks.py (blocking gates + reconciliation)
          → revenue.ops.fact_sales_completed_runs (run log)
        → Power BI (planned consumer)
```

**Implemented infrastructure patterns:**

- Credentials resolved from Unity Catalog secret scopes (`kv-revenue`) — never hardcoded
- Delta Lake format with `autoOptimize`, `autoCompact`, and `columnMapping.mode = 'name'` for schema evolution
- Partitioned by `fiscal_year`, `fiscal_quarter` for query pruning
- ZORDERed on `customer_key`, `product_key`, `transaction_date` for filter performance
- Unity Catalog namespace (`revenue.silver`, `revenue.ops`) for access control and lineage

---

## 7. Governance Workflow

### Data Contract Change Control

1. Change request raised (schema, SLA, exclusion policy, ownership)
2. Data product owner classifies as breaking or non-breaking per `DATA_CONTRACT.md` policy
3. Breaking change: consumer impact assessment → consumer notification → contract version increment → new table version → deprecation timeline for old version
4. Non-breaking change: contract update → CHANGELOG entry → deployment
5. Governance lead reviews and approves breaking changes before deployment

### DQ Gate Governance

Every pipeline run enforces the gates defined in `dq/checks.py`. Gate thresholds (freshness SLA, drift tolerance) are constants in the module (`FRESHNESS_SLA_DAYS = 2`, `DRIFT_TOLERANCE_PCT = 0.01`). Changes to gate thresholds are treated as product changes and require CHANGELOG documentation.

### Access Control

Unity Catalog governs access to `revenue.silver` and `revenue.ops` schemas. Consumer onboarding requires a Unity Catalog grant. Access changes are not self-service; they go through the data product owner.

---

## 8. Delivery Workflow

The two-task Databricks Workflow runs nightly:

1. `notebooks/silver/fact_sales_completed.py` — JDBC extract, Completed-only transform, Delta overwrite
2. `notebooks/dq/run_checks_task.py` — blocking DQ gates, reconciliation, run log append

Any DQ failure fails the workflow. The run log row is written before the exception propagates, so every run — pass or fail — has an audit record. Consumers reading the silver table always read a passing state because failed runs do not complete the write.

DDL changes are applied via SQL scripts in `sql/ddl/` before deployment. Schema evolution under `columnMapping.mode = 'name'` supports additive column changes without table recreation.

---

## 9. Operational Metrics

These metrics are observable from the implemented run log table (`revenue.ops.fact_sales_completed_runs`):

| Metric | Source | Status |
|---|---|---|
| SLA status per run | `sla_status` column | Implemented |
| Freshness lag (days) | `lag_days` column | Implemented |
| Source-to-curated drift | `drift_pct` column | Implemented |
| Run pass/fail | `checks_passed` column | Implemented |
| Failure detail | `failure_message` column | Implemented |
| Run timestamp (audit) | `run_timestamp` column | Implemented |

**Reference metrics for a production operating model** (not currently measured):

- Consumer adoption count (active consumers reading the silver table)
- Manual-work reduction vs. pre-product state
- Time-to-insight (report refresh cycle time)
- Change-request backlog volume and cycle time
- Contract version age

---

## 10. Workplace Application

A data product owner in an enterprise setting would use this operating model to:

- **Onboard a new consumer**: share the data contract, grant Unity Catalog access, document the consumer in the contract, confirm SLA expectations
- **Handle a DQ failure**: triage the failure message in the runs table, identify the root cause (source drift, freshness lag, null in required field), communicate status to consumers, resolve and rerun
- **Manage a schema change request**: classify as breaking or non-breaking, follow change control, notify consumers, update contract and CHANGELOG
- **Report product health to leadership**: pull SLA status trend from the runs table, report consecutive GREEN runs, flag any AMBER/RED with root cause
- **Plan the roadmap**: assess implemented v1 capabilities, sequence v1.1 scope (incremental load, Power BI model, alerting) against consumer priorities

---

## 11. Limitations

- The pipeline uses full-overwrite load. Incremental history is not preserved in the silver table between runs. The runs table preserves run-level metadata but not row-level history.
- The Bronze layer is intentionally absent from v1. There is no raw landing zone for re-processing from source.
- The Power BI semantic model is planned but not yet implemented. The runs table health tile is a reference design.
- Auto-alerting on DQ failure is not yet implemented; alerting is limited to Databricks job failure notification.
- The data contract does not yet include a formal consumer registry.
- Source data is an Azure SQL star schema. The schema is documented in `README.md` and reflected in the notebook and DDL. It is not a public dataset.

---

## 12. What This Does Not Claim

- This is not claimed as a production-deployed system with live business metrics.
- SLA performance figures, adoption counts, and cost savings are not claimed. The run log table records per-run SLA status, but no aggregated performance history is presented.
- The Power BI semantic model is not implemented. The architecture and README describe it as planned.
- This is not represented as a multi-product enterprise data platform. It is one governed data product demonstrating product operating model discipline.

---

## 13. Extension Path

| Extension | Prerequisite | Effort |
|---|---|---|
| Incremental MERGE load | Existing Delta table + `transaction_date` partition | Medium |
| Power BI semantic model + health tile | Runs table accessible to PBI service principal | Low |
| DQ failure alerting webhook | Webhook endpoint + Databricks notification job | Low |
| Bronze landing layer | Separate ingestion pipeline; decoupled from silver | Medium |
| Gold aggregate layer | Stable silver contract; consumer demand for pre-aggregated metrics | Medium |
| Consumer registry in data contract | Structured YAML contract format | Low |
| Multi-product portfolio governance | Second data product in scope | High |

---

## 14. Interview Talking Points

- The product encodes the realized-revenue business rule at the data layer so downstream consumers do not re-implement divergent filters. This is a central principle of data product design: business logic belongs at the data layer, not in reports.
- The data contract is a commitment, not documentation. Breaking changes require consumer notification and a version increment. Additive changes are defined and safe.
- The run log table is the operational audit trail. Every run — pass or fail — produces a record. Consumers can always determine whether the table they are reading passed its most recent DQ gate.
- The DQ gates are blocking: a failed run does not write to the silver table. Consumers reading the table always read a passing state. This is a deliberate design decision.
- SLA status is a run-level property, not a row-level attribute. It lives in the ops table, not on the transaction fact. This is both a design principle and a schema hygiene decision.
- The operating model distinguishes implemented capabilities (v1.0.0) from planned work (v1.1.0) and reference patterns. Overclaiming is a risk in data product documentation; this model avoids it.
