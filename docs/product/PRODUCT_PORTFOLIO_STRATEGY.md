# Product Portfolio Strategy

## 1. Purpose

This document defines how multiple data products are evaluated, prioritized, and governed as a portfolio. It covers intake, sequencing, value and risk trade-offs, dependency management, platform constraints, governance impact, and executive review cadence.

The Revenue Data Product is the first product in this portfolio. The patterns defined here apply to any subsequent product built on the same Databricks Lakehouse platform with the same data contract and governance model.

---

## 2. Business Use Case

Individual data products solve specific analytical problems. A portfolio strategy solves a different problem: ensuring that multiple products are sequenced in an order that maximizes business value, respects platform capacity and shared infrastructure constraints, avoids redundant work, and maintains governance standards across the portfolio rather than only within a single product.

Without portfolio governance, teams build overlapping products with incompatible grain definitions, duplicate dimension tables, divergent business rules, and competing SLA commitments on shared infrastructure. The portfolio strategy prevents this by treating data products as coordinated assets rather than independent projects.

---

## 3. Users and Stakeholders

| Role | Responsibility |
|---|---|
| Data Product Owner (each product) | Submits intake requests; owns product scope and contract |
| Portfolio Lead / Head of Data | Reviews portfolio backlog; approves sequencing decisions |
| Platform / Infrastructure | Assesses platform capacity, catalog namespace, and shared infrastructure impact |
| Finance / Business Owners | Articulate business value and priority; fund the work |
| Data Governance Lead | Reviews contract consistency and governance impact across the portfolio |
| Executive Sponsor | Reviews portfolio ROI and approves strategic direction at quarterly cadence |

---

## 4. Product Scope

**This portfolio currently contains one active data product:**

| Product | Status | Version | Contract |
|---|---|---|---|
| `revenue.silver.fact_sales_completed` | Active | 1.0.0 | `DATA_CONTRACT.md` |

**Candidate next products (reference examples — not committed):**

| Candidate | Business Driver | Dependency on Revenue Product |
|---|---|---|
| `revenue.gold.revenue_by_segment` | Pre-aggregated metrics for executive dashboards | Depends on silver fact table |
| `pipeline.silver.fact_shipments_completed` | Fulfillment analytics; lag between order and ship date | Independent source |
| `quota.silver.fact_quota_attainment` | Quota vs. actuals for sales performance | Joins to revenue silver product |

These are illustrative sequencing candidates only. They are not committed to any roadmap.

---

## 5. Operating Model

### Portfolio Intake

A new product enters the portfolio backlog when a business owner or data team submits a request that includes:

1. Business problem statement and decision the product supports
2. Primary consumers and their current workaround
3. Source system(s) and owner
4. Dependency on existing platform products or shared dimensions
5. SLA requirements
6. Estimated complexity (data volume, transformation logic, governance requirements)

Intake requests are reviewed by the portfolio lead before any engineering work begins.

### Sequencing Criteria

Products are sequenced using these criteria. Each criterion applies at the portfolio level, not just within a single product.

| Criterion | Question |
|---|---|
| Business value | What decision does this enable? What is the current cost of not having it? |
| Dependency on existing assets | Can this product reuse existing dimensions, grain definitions, or business rules? |
| Platform reuse | Does this add to platform capability or duplicate it? |
| Governance readiness | Are business rules defined and owned? Is there an identified product owner? |
| Delivery confidence | Is the source system accessible and understood? Is the transformation logic agreed? |
| Consumer readiness | Are consumers prepared to adopt and governed consumption patterns? |
| Governance impact | Does this product introduce new grain definitions, metrics, or exclusion policies that affect the portfolio? |
| Risk | What is the downstream impact of a DQ failure? What is the blast radius? |

### Value/Risk Trade-offs

High-value products with well-defined business rules and identified owners are prioritized first. High-value products with unclear ownership or contested business rules are staged through a design phase before build commitment.

Products with high blast radius (feeds executive KPIs; consumed by Finance in month-end close) carry higher governance overhead. They get stricter DQ gate requirements, more conservative SLA commitments, and mandatory consumer notification workflows.

Products that reuse existing shared dimensions (`dim_customer`, `dim_product`, `dim_date`) and existing grain definitions inherit governance controls rather than defining new ones.

---

## 6. Architecture

### Platform Namespace Design

The Databricks Unity Catalog namespace is a portfolio-level concern. The current namespace follows this pattern:

```
<domain>.silver.<product_name>        -- curated governed fact or dimension
<domain>.ops.<product_name>_runs      -- per-product run log
<domain>.gold.<aggregate_name>        -- pre-aggregated consumption layer (future)
```

Currently implemented:
- `revenue.silver.fact_sales_completed`
- `revenue.ops.fact_sales_completed_runs`

A portfolio of products in the `revenue` domain would follow the same namespace conventions. A second domain (e.g., `pipeline` for fulfillment data) would follow the same schema pattern.

### Shared Infrastructure

| Asset | Scope | Current Status |
|---|---|---|
| Unity Catalog secret scope `kv-revenue` | Revenue domain | Implemented |
| Conformed dimensions (`dim_customer`, `dim_product`, `dim_date`, `dim_region`, `dim_sales_rep`) | Cross-product | Defined in source; referenced by silver product |
| `fiscal_year` / `fiscal_quarter` fiscal calendar | Cross-product | From `dim_date`; single source of truth |
| Data contract template | Portfolio | Reference pattern from `DATA_CONTRACT.md` |
| Run log table pattern | Portfolio | Implemented for revenue product |
| DQ gate pattern (`dq/checks.py`) | Portfolio | Implemented for revenue product; reusable |

A second product joining to the same conformed dimensions inherits the same grain and fiscal calendar definitions rather than redefining them independently.

---

## 7. Governance Workflow

### Portfolio Review Cadence (Reference Model)

| Forum | Frequency | Participants | Output |
|---|---|---|---|
| Portfolio intake review | As needed | Portfolio lead, product owners, governance lead | Accept / defer / reject intake request |
| Platform capacity review | Monthly | Platform / infra, portfolio lead | Capacity constraints for next cycle |
| Portfolio prioritization | Quarterly | Portfolio lead, business owners, executive sponsor | Approved sequencing for next quarter |
| Contract quality review | Quarterly | All product owners, governance lead | Contract consistency audit across portfolio |
| Executive portfolio review | Quarterly | Executive sponsor, portfolio lead | Portfolio value assessment; strategic direction |

### Cross-Product Governance Rules

1. Shared dimensions may not be redefined at the product level. Definitional changes to `dim_customer`, `dim_product`, or `dim_date` are a platform-level change requiring portfolio-wide impact assessment.
2. Grain definitions for the same business concept (e.g., realized revenue) must be consistent across products. A second revenue product cannot apply a different `order_status` filter without explicit governance approval and documentation.
3. Data contracts for all products in the portfolio use the same structure (as established in `DATA_CONTRACT.md`).
4. Run log tables follow the same schema as `revenue.ops.fact_sales_completed_runs`. Portfolio-level SLA dashboards can query across run log tables using a consistent schema.

---

## 8. Delivery Workflow

Each product in the portfolio follows the same delivery lifecycle defined in `DELIVERY_OPERATING_MODEL.md`. At the portfolio level:

1. Intake → approved product enters the product backlog with an assigned owner
2. Design → data contract drafted; grain, SLA, exclusions, dependencies confirmed
3. Build → pipeline, DQ gates, run log table implemented following established patterns
4. Publish → data contract published; consumers onboarded; Unity Catalog access granted
5. Operate → nightly runs; SLA monitoring via run log; consumer feedback loop
6. Extend → roadmap items sequenced through portfolio prioritization process
7. Deprecate → consumer migration plan; contract sunset; namespace cleanup

No product enters the build phase without a completed and approved data contract.

---

## 9. Operational Metrics

**Portfolio-level metrics observable from implemented infrastructure:**

| Metric | How Observed |
|---|---|
| Active products in portfolio | Count of published data contracts |
| SLA pass rate per product | `sla_status` trend in per-product run log tables |
| DQ failure frequency per product | `checks_passed = false` rows in run log tables |
| Contract version age | `CHANGELOG.md` version dates |

**Reference metrics for a mature portfolio** (not currently implemented):

- Consumer count per product
- Cross-product reuse rate (how many products share a dimension or business rule)
- Portfolio delivery cycle time (intake to publish)
- Governance debt (products without published contracts, products with stale contracts)

---

## 10. Workplace Application

A portfolio strategy document of this kind is used when:

- A data leadership team is evaluating which data products to build next and needs a structured intake and sequencing process
- A platform team is managing shared infrastructure and needs to prevent namespace collision and definition drift across products
- A governance team is auditing contract consistency across multiple products
- An executive sponsor is reviewing investment across the data product portfolio and asking which products delivered measurable value

This document is applicable to any organization building a governed data product layer on a cloud lakehouse platform.

---

## 11. Limitations

- This is a single-product portfolio at present. Portfolio governance patterns are defined but not yet exercised across multiple concurrent products.
- The shared dimensions (`dim_customer`, `dim_product`, `dim_date`) are sourced from Azure SQL and are not yet published as independent governed data products with their own contracts.
- The portfolio intake process is documented as a reference model. It has not been exercised through multiple intake cycles.
- The executive portfolio review cadence is a reference pattern. No executive review process is claimed as implemented.

---

## 12. What This Does Not Claim

- Multiple active data products are not claimed. This portfolio currently contains one product.
- Adoption metrics, ROI figures, or portfolio-level cost savings are not claimed.
- The shared dimension tables are not claimed as independently governed data products.
- No executive review outcomes or portfolio prioritization decisions are presented as historical fact.

---

## 13. Extension Path

| Extension | Description |
|---|---|
| Second governed product | Apply established patterns to a second domain (shipments, quota attainment) |
| Shared dimension products | Publish `dim_customer`, `dim_product`, `dim_date` as governed products with own contracts |
| Gold aggregate layer | Pre-aggregated `revenue.gold` products for executive dashboard consumption |
| Portfolio SLA dashboard | Cross-product run log query surface for portfolio-level SLA monitoring |
| Formal intake tracking | Structured intake backlog in a project tracking tool |
| Automated contract linting | CI check for contract completeness and consistency |

---

## 14. Interview Talking Points

- Portfolio strategy is the difference between building one good data product and building a coherent data product estate. Without portfolio governance, individual products optimize locally and create technical debt at the portfolio level.
- The current product establishes reusable patterns (run log schema, DQ gate module, data contract structure, namespace conventions) that subsequent products inherit. This is the compounding return of a well-designed first product.
- Sequencing decisions are not just about business value. They include governance readiness, platform capacity, dependency risk, and consumer adoption readiness. A product that business wants first but has no identified owner and undefined business rules is not ready to build.
- The shared dimension tables are a portfolio-level concern, not a product-level concern. If two products redefine `dim_customer` independently, you have created a governance problem that is expensive to unwind.
- Breaking changes in one product can have portfolio-wide impact if shared dimensions or business rules are involved. The change control process is a portfolio governance mechanism, not just a product hygiene practice.
