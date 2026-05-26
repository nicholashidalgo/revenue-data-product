# Semantic Layer and Metric Governance

## 1. Purpose

This document defines approved metrics, their grain, ownership, calculation logic, exclusions, lineage, certification status, and change control for the Revenue Data Product. It establishes how business definitions are encoded at the data layer, enforced at pipeline time, and protected from downstream redefinition.

The semantic layer for this product is the data contract surface (`DATA_CONTRACT.md`) combined with the governed curated table (`revenue.silver.fact_sales_completed`). Metrics are enforced through the transformation logic in `notebooks/silver/fact_sales_completed.py` and the blocking DQ gates in `dq/checks.py`.

---

## 2. Business Use Case

Without a governed semantic layer, Finance and Analytics teams independently define "revenue" — one team includes Pending orders, another includes only Completed, a third applies a different discount treatment. Month-end reconciliation becomes a negotiation rather than a verification.

This product encodes a single, agreed definition of realized revenue at the data layer. Downstream consumers use the definition as written. Changing the definition is a governed product change, not a local report adjustment.

---

## 3. Users and Stakeholders

| Role | Relationship to Semantic Layer |
|---|---|
| Data Product Owner | Approves metric definitions; owns data contract; approves certification |
| Finance Analyst | Primary consumer; relies on metric definitions for revenue reporting |
| Revenue Analytics | Secondary consumer; uses certified metrics for ad-hoc analysis |
| Data Governance Lead | Reviews metric definitions for consistency across the portfolio |
| BI Developer | Maps certified metrics to Power BI measures; must not redefine at report layer |
| Data Engineer | Implements metric logic in PySpark transformation and DQ gates |

---

## 4. Product Scope

**Implemented metric definitions (v1.0.0):**

This product contains two certified metrics, both derived from the source `dbo.fact_sales` table and carried through to `revenue.silver.fact_sales_completed`.

### Certified Metrics

#### `net_revenue`

| Attribute | Definition |
|---|---|
| **Metric name** | `net_revenue` |
| **Certification status** | Certified — v1.0.0 |
| **Owner** | Data Product Owner |
| **Business definition** | Recognized revenue after discount. The realized-revenue metric of record for Finance reporting. |
| **Calculation** | `gross_amount - discount_amount`. Sourced directly from `dbo.fact_sales.net_revenue`; not recomputed downstream. |
| **Grain** | One row per completed sales transaction; `transaction_id` unique |
| **Inclusion policy** | Only records where `order_status = 'Completed'` |
| **Exclusions** | Pending, Cancelled, Shipped orders excluded by policy. In-flight revenue is not included. Corporate actions and return adjustments are out of scope. |
| **Source field** | `dbo.fact_sales.net_revenue` |
| **Source table** | `revenue.silver.fact_sales_completed` |
| **Lineage** | `azsql.dbo.fact_sales → revenue.silver.fact_sales_completed._ingested_at` |
| **SLA** | Nightly batch; `max(transaction_date) >= current_date - 2` |
| **Downstream consumers** | Finance reporting (Power BI); revenue analytics |
| **Do not recompute** | Downstream consumers must not recompute `net_revenue` from component fields. Use the certified column. |

#### `gross_margin`

| Attribute | Definition |
|---|---|
| **Metric name** | `gross_margin` |
| **Certification status** | Certified — v1.0.0 |
| **Owner** | Data Product Owner |
| **Business definition** | Revenue after deducting direct product cost. Indicates product-level profitability. |
| **Calculation** | `net_revenue - total_cost`. Sourced directly from `dbo.fact_sales.gross_margin`; not recomputed downstream. |
| **Grain** | One row per completed sales transaction; `transaction_id` unique |
| **Inclusion policy** | Same as `net_revenue` — only `order_status = 'Completed'` |
| **Exclusions** | Same exclusion policy as `net_revenue` |
| **Source field** | `dbo.fact_sales.gross_margin` |
| **Source table** | `revenue.silver.fact_sales_completed` |
| **Lineage** | `azsql.dbo.fact_sales → revenue.silver.fact_sales_completed` |
| **Do not recompute** | Downstream consumers must not recompute `gross_margin`. Use the certified column. |

### Supporting Fields (Not Independent Metrics)

These fields support metric calculation or dimension joins. They are not certified as standalone metrics.

| Field | Role |
|---|---|
| `gross_amount` | Pre-discount revenue; component of `net_revenue` calculation |
| `discount_amount` | Discount applied; component of `net_revenue` calculation |
| `total_cost` | Direct cost; component of `gross_margin` calculation |
| `gross_margin_pct` | `gross_margin / net_revenue`; informational; not a certified metric |
| `quantity`, `unit_price`, `unit_cost`, `discount_pct` | Transaction detail; support analysis but are not certified aggregate metrics |

---

## 5. Operating Model

### Metric Lifecycle

1. **Proposal**: a new metric definition is proposed with business definition, calculation logic, grain, exclusions, and source field
2. **Review**: data product owner and governance lead review for consistency with existing portfolio definitions
3. **Certification**: approved metric is added to the data contract with version increment
4. **Implementation**: metric is encoded in the transformation notebook; DQ gate validates behavior
5. **Publication**: certified metric is available to consumers under the data contract
6. **Change**: any change to a certified metric's definition, calculation, or exclusion policy is a breaking change and follows change control

### Metric Ownership

Each certified metric has a named owner (the data product owner). The owner is accountable for:
- The accuracy of the business definition
- The correctness of the calculation in the transformation layer
- Consumer communication when the definition changes
- Governance approval for changes

### Anti-patterns Enforced by This Product

| Anti-pattern | How This Product Prevents It |
|---|---|
| Downstream redefinition of `net_revenue` | Certified column; data contract prohibits recomputation |
| Inconsistent order status filtering | Encoding the `Completed-only` rule in the transformation; DQ gate blocks any non-Completed rows |
| Divergent fiscal calendar | `fiscal_year` / `fiscal_quarter` sourced from `dim_date`; no downstream recomputation |
| Silent dimension mismatch | Inner joins on `dim_customer`, `dim_product`, `dim_date` at build time; reconciliation DQ gate |

---

## 6. Architecture

### Semantic Layer Implementation

The semantic layer for this product is implemented across three artifacts:

| Artifact | Role | Location |
|---|---|---|
| `DATA_CONTRACT.md` | Published metric definitions, semantics, exclusions, SLA | Repository root |
| `notebooks/silver/fact_sales_completed.py` | Encodes business rules in transformation (filter, join, column selection) | `notebooks/silver/` |
| `dq/checks.py` | Enforces semantic rules as blocking DQ gates (null checks, status policy, grain, freshness, reconciliation) | `dq/` |

### Metric Lineage

```
Source: azsql.dbo.fact_sales
  Column: net_revenue (recognized revenue after discount)
    → Filter: order_status = 'Completed'
    → Inner join: dim_customer, dim_product, dim_date
    → Land: revenue.silver.fact_sales_completed.net_revenue
      → DQ gate: null check on net_revenue (blocking)
      → DQ gate: order_status policy (blocking)
      → Consumer: Power BI Finance reporting
```

```
Source: azsql.dbo.fact_sales
  Columns: net_revenue, total_cost → gross_margin
    → Same transform path as net_revenue
    → Land: revenue.silver.fact_sales_completed.gross_margin
      → Consumer: Power BI Finance reporting
```

### Fiscal Calendar

`fiscal_year` and `fiscal_quarter` are sourced from `dbo.dim_date` and joined at transformation time. They are the single source of truth for fiscal period attribution. No downstream consumer should recompute fiscal period from `transaction_date`; use the certified columns from the curated table.

---

## 7. Governance Workflow

### Metric Change Control

**Non-breaking (no change control required beyond CHANGELOG):**
- New metrics added to the product
- New supporting fields added
- Documentation updates to existing metric descriptions that do not change calculation or exclusion policy

**Breaking (full change control required):**
- Change to a certified metric's calculation logic
- Change to the inclusion/exclusion policy (e.g., including `order_status = 'Shipped'`)
- Rename of a certified metric column
- Change to grain that affects how the metric is aggregated
- Change to the fiscal calendar source or join logic

**Breaking change process:**
1. Product owner documents the proposed change with before/after definitions
2. Governance lead reviews for portfolio impact (do other products share this definition?)
3. Consumer impact assessment: which downstream reports or models reference this metric?
4. Consumer notification with migration timeline
5. New table version or column added alongside existing column (additive)
6. Data contract version incremented
7. CHANGELOG entry with semantic version bump
8. Old definition deprecated after consumer migration confirmed

### Certification Process (Reference Model)

For this product, metrics are certified by the data product owner. In a larger organization, the certification process may include:

| Step | Responsible |
|---|---|
| Business definition review | Business owner + data product owner |
| Calculation logic review | Data engineer + data product owner |
| Governance consistency review | Data governance lead |
| Consumer acceptance | Primary consumer confirms definition matches business expectation |
| Contract publication | Data product owner signs and publishes |

---

## 8. Delivery Workflow

Metric governance is embedded in the delivery workflow:

1. Any new metric definition is reviewed before the transformation notebook is written
2. The DQ gate module (`dq/checks.py`) is updated to enforce new constraints for new certified metrics
3. The data contract is updated before the metric is available to consumers
4. The CHANGELOG documents the metric addition with its semantic version

Metric delivery does not happen ahead of contract publication. The contract is the consumer-facing commitment; the table is the implementation.

---

## 9. Operational Metrics

| Metric | Observable From |
|---|---|
| Null rate on `net_revenue` | `dq/checks.py` null check; `failure_message` in runs table if violated |
| Order status policy compliance | `dq/checks.py` status check; logged on violation |
| Grain uniqueness on `transaction_id` | `dq/checks.py` duplicate check |
| Freshness of `transaction_date` | `lag_days` in `revenue.ops.fact_sales_completed_runs` |
| Source-to-curated reconciliation | `drift_pct` in `revenue.ops.fact_sales_completed_runs` |

---

## 10. Workplace Application

In a workplace data product context, this document is used to:

- **Answer a Finance question about metric definition**: point to the certified definition in this document or in `DATA_CONTRACT.md`; do not allow local redefinition
- **Respond to a metric discrepancy**: trace the lineage from source column through transformation to certified column; verify the DQ gate ran successfully for the relevant run date
- **Handle a request to change the revenue definition**: classify as breaking or non-breaking; execute the change control process; notify consumers
- **Onboard a new BI developer**: share this document and `DATA_CONTRACT.md`; instruct them not to recompute certified metrics in Power BI measures
- **Audit cross-product metric consistency**: compare metric definitions across portfolio products for consistency in calculation and exclusion policy

---

## 11. Limitations

- This semantic layer is implemented as a managed transformation and blocking DQ gate. It does not use a semantic layer tool (e.g., dbt Metrics, Cube, AtScale) that provides a standalone queryable metric layer.
- There is no automated lineage tool integrated. Lineage is documented in this document and the architecture diagram.
- Metric certification is owned by one person (the data product owner). A larger organization would involve a broader governance committee.
- `gross_margin_pct` is present in the table but is not certified as a standalone metric. It is informational.
- The product does not currently publish metrics to a data catalog beyond Unity Catalog table metadata.

---

## 12. What This Does Not Claim

- A semantic layer tool (dbt Metrics, Cube, etc.) is not claimed as implemented.
- Automated lineage tracking beyond Unity Catalog table-level lineage is not claimed.
- A formal metric catalog with UI is not claimed.
- Multi-stakeholder certification committee is not claimed.

---

## 13. Extension Path

| Extension | Description |
|---|---|
| `gross_margin_pct` certification | Add formal certification, null check, and DQ gate for the ratio metric |
| dbt semantic layer integration | Expose certified metrics through a dbt Metrics or Semantic Layer definition |
| Unity Catalog table tags | Tag certified metric columns in Unity Catalog for catalog discoverability |
| Data catalog integration | Publish metric definitions to a data catalog (Atlan, Alation, DataHub) |
| Automated lineage documentation | Generate lineage docs from notebook column-level operations |
| Gold aggregate metrics | Pre-computed `SUM(net_revenue)` by segment, fiscal quarter for executive dashboards |

---

## 14. Interview Talking Points

- Certified metrics are defined once at the data layer and protected from downstream redefinition. This is the core value of a governed semantic layer: one answer to "what is net revenue," not one per team.
- The data contract is the consumer-facing commitment. It makes the exclusion policy explicit: Pending, Cancelled, and Shipped are out by design, not by accident. Consumers who need in-flight revenue need a different product.
- Breaking versus non-breaking classification for metric changes is a governance discipline. Most teams conflate all changes as either "safe" or "risky." Formal classification enables faster delivery on non-breaking changes while ensuring breaking changes get the communication process they require.
- The DQ gate in `dq/checks.py` enforces the semantic policy at every run. A null in `net_revenue` fails the job. A non-Completed row fails the job. The semantic rules are not advisory; they are execution gates.
- Inner joins on all dimension tables at transformation time enforce referential integrity as part of the build. Any transaction without a matching customer, product, or date key is excluded at build time and is detected by the source-to-curated reconciliation gate.
