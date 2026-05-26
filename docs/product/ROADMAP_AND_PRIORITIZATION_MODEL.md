# Roadmap and Prioritization Model

## 1. Purpose

This document defines how roadmap decisions are made for the Revenue Data Product. It covers prioritization criteria, how competing requests are evaluated, how the roadmap is structured, and how delivery confidence is assessed before work is committed.

The roadmap is a product commitment, not a project plan. Items on the roadmap are prioritized on business value, dependency readiness, and delivery confidence — not by request order or stakeholder authority.

---

## 2. Business Use Case

A data product without a maintained roadmap accumulates unstructured requests, builds features without consumer value, and surprises consumers with breaking changes. A roadmap process creates predictability: consumers know what is coming, when, and in what order; the product owner knows what is committed and what is not; engineering knows what is in scope.

For a nightly-batch revenue product, the roadmap also signals when quality-of-service improvements (incremental load, alerting, health tile) will arrive — enabling Finance and Analytics to plan their dependency on the product rather than working around its current limitations.

---

## 3. Users and Stakeholders

| Role | Relationship to Roadmap |
|---|---|
| Data Product Owner | Owns and maintains the roadmap; approves all committed items |
| Primary Consumers (Finance, Analytics) | Submit requests; provide priority input; accept or defer items |
| Data Engineer | Provides delivery confidence estimates; flags dependencies |
| Platform / Infrastructure | Flags platform constraints; approves platform-level changes |
| Data Governance Lead | Reviews items that affect the data contract or metric definitions |
| Executive Sponsor | Reviews strategic direction at quarterly cadence |

---

## 4. Product Scope

### Committed Roadmap

| Version | Item | Status | Notes |
|---|---|---|---|
| **1.0.0** | Governed silver table (`revenue.silver.fact_sales_completed`) | Released | Full-overwrite batch; blocking DQ gates; data contract published |
| **1.0.0** | Published data contract (`DATA_CONTRACT.md`) | Released | Ownership, SLA, grain, semantics, exclusions |
| **1.0.0** | DQ gate module (`dq/checks.py`) | Released | Null, grain, status, freshness, reconciliation |
| **1.0.0** | Run log table (`revenue.ops.fact_sales_completed_runs`) | Released | Per-run SLA status, drift, failure detail |
| **1.1.0** | Incremental MERGE load on `transaction_date` | Planned | Reduces full-overwrite cost; preserves history |
| **1.1.0** | Power BI semantic model + health tile | Planned | Connects the runs table to a consumer-facing dashboard |
| **1.1.0** | DQ failure alerting webhook | Planned | Notifies product owner on gate failure |

### Backlog (Not Committed)

| Item | Business Driver | Dependency | Status |
|---|---|---|---|
| Bronze landing layer | Decoupled raw landing; re-processing capability | Platform decision | Backlog |
| Gold aggregate layer (`revenue.gold`) | Pre-aggregated metrics for executive dashboards | Stable silver contract | Backlog |
| Consumer registry in data contract | Formal consumer list for impact assessment | Data contract version | Backlog |
| Automated CHANGELOG generation | Reduce manual documentation overhead | CI integration | Backlog |
| `gross_margin_pct` DQ gate | Enforce non-null on certified ratio metric | Minor | Backlog |

---

## 5. Operating Model

### Prioritization Criteria

Each roadmap request is evaluated against these criteria. No single criterion is determinative; the combination of scores guides the decision.

| Criterion | Description | Weight in Practice |
|---|---|---|
| **Business value** | What decision does this enable? What is the current cost of not having it? | High |
| **Consumer demand** | How many consumers are blocked or degraded by the absence of this capability? | High |
| **Adoption potential** | Will this accelerate adoption of the product by a new consumer segment? | Medium |
| **Dependency readiness** | Are the upstream dependencies (source access, platform capability, dimension stability) in place? | High — gates commitment |
| **Governance impact** | Does this change the data contract, metric definitions, or access model? | High — gates timeline |
| **Delivery confidence** | Is the implementation approach understood? Are there known unknowns? | High — gates commitment |
| **Platform reuse** | Does this extend a reusable capability (DQ module, run log, DDL pattern) rather than building net-new? | Medium |
| **Complexity** | How much engineering effort is required? Is it proportional to the value? | Medium |
| **Quality impact** | Does this improve data quality or data trust? | Medium |
| **Risk** | What is the blast radius if this fails or introduces a regression? | High |

### How Priority Decisions Are Made

1. Requests are collected in the product backlog.
2. The product owner evaluates each request against the criteria above.
3. Items with clear business value, identified consumers, ready dependencies, and high delivery confidence move to committed roadmap.
4. Items with contested definitions, unclear ownership, or unresolved dependencies remain in backlog.
5. Committed roadmap items are reviewed at the start of each delivery cycle. Items not yet started can be removed if priorities shift.
6. Breaking changes to the data contract require governance review before they appear on the committed roadmap.

### Roadmap Review Cadence (Reference Model)

| Forum | Frequency | Output |
|---|---|---|
| Product owner review of backlog | Ongoing | Triage new requests; assess priority |
| Consumer roadmap share | Quarterly | Publish upcoming items to consumer stakeholders |
| Executive roadmap review | Quarterly | Confirm strategic direction; resource commitment |
| Post-release retrospective | After each version release | Assess delivery against plan; update backlog |

---

## 6. Architecture

Roadmap items that affect the data architecture are assessed for:

- **Contract surface change**: does this change what consumers read? (requires contract version)
- **Namespace change**: does this add or modify Unity Catalog schemas? (requires platform approval)
- **Shared dimension impact**: does this affect the conformed dimensions used by other products? (requires portfolio review)
- **DQ gate change**: does this add, remove, or modify a gate threshold? (requires CHANGELOG entry)

### v1.1.0 Architecture Impact Assessment

| Item | Architecture Impact |
|---|---|
| Incremental MERGE | Changes write mode from overwrite to MERGE; requires `transaction_date` as MERGE key; no contract surface change |
| Power BI semantic model | New consumer; requires Unity Catalog service principal grant; no table change |
| DQ failure alerting | New notification path; no pipeline or table change |

---

## 7. Governance Workflow

### Roadmap Governance Rules

1. No item enters the committed roadmap without an identified owner (product owner or delegated engineer).
2. Items that change the data contract require governance lead sign-off before they are committed.
3. Breaking contract changes cannot be scheduled without a consumer notification plan and a migration timeline.
4. Committed items that slip beyond one delivery cycle require a public update to the roadmap (CHANGELOG or roadmap document).

### Change-to-Roadmap Process

1. New request submitted
2. Product owner evaluates against criteria
3. If governance impact: governance lead review
4. If breaking change: consumer notification plan required
5. Committed to roadmap with version target
6. CHANGELOG updated on release

---

## 8. Delivery Workflow

Each roadmap item follows the delivery lifecycle in `DELIVERY_OPERATING_MODEL.md`. At the roadmap level:

- Items are not committed until delivery confidence is assessed
- Committed items are tracked against the version target
- Released items are documented in `CHANGELOG.md` following Keep a Changelog format
- Known limitations of each release are documented in the CHANGELOG (as demonstrated in v1.0.0)

---

## 9. Operational Metrics

| Metric | How Measured |
|---|---|
| Roadmap predictability | Items released on committed version vs. slipped to next version |
| Backlog queue depth | Count of unresolved backlog items |
| Time from intake to commit | Days between request submission and roadmap commitment |
| Time from commit to release | Days between roadmap commitment and production release |
| Breaking change frequency | Count of breaking contract changes per version |

These are reference metrics for a production data product. Current measurement of these metrics is not implemented.

---

## 10. Workplace Application

A data product roadmap of this structure is used to:

- **Communicate to Finance**: "Incremental load is v1.1.0; full-overwrite nightly batch is the current behavior. History within a run window is stable."
- **Manage a competing request**: "That request is in the backlog. It requires Bronze layer as a prerequisite. Bronze is a platform decision. I can commit it to the roadmap once that decision is made."
- **Handle a breaking change request**: "Changing the inclusion policy is a breaking change. We need to assess which reports would be affected and give consumers 30 days to migrate before the old definition is deprecated."
- **Report to leadership**: "v1.0.0 released on schedule. v1.1.0 delivers incremental load, Power BI model, and alerting. Here are the open backlog items and their priority rationale."
- **Defend a deprioritization decision**: "The Bronze layer is in backlog because the platform team has not committed capacity and there is no current consumer use case for re-processing from raw. It will stay deprioritized until one of those conditions changes."

---

## 11. Limitations

- The roadmap is currently maintained manually in this document and in `CHANGELOG.md`. There is no integrated project tracking tool (Jira, Azure DevOps, GitHub Projects) in this repository.
- Version targets for backlog items are not set. Backlog items are unsequenced.
- Consumer request submission is not yet formalized. There is no intake form or backlog tool.
- Delivery confidence estimates are not formally scored. The assessment is judgment-based.

---

## 12. What This Does Not Claim

- No delivery velocity metrics are claimed.
- No historical roadmap accuracy data is presented.
- The roadmap review cadence is a reference model; executive roadmap reviews are not claimed as a recurring practice.
- No project tracking tool integration is claimed.

---

## 13. Extension Path

| Extension | Description |
|---|---|
| GitHub Issues for backlog | Use GitHub Issues as a lightweight intake and tracking mechanism |
| Roadmap view in GitHub Projects | Kanban or table view of roadmap items by version |
| Automated version tagging | Tag releases in git to make version history navigable |
| Consumer request form | Structured intake template for new feature requests |
| Dependency graph | Document cross-product dependencies as a portfolio-level artifact |

---

## 14. Interview Talking Points

- A roadmap is a product commitment, not a wishlist. The distinction between committed and backlog is the difference between a product and a project. Committed items have identified owners, assessed dependencies, and delivery confidence. Backlog items do not yet meet that bar.
- The v1.0.0 CHANGELOG documents known limitations explicitly — full-overwrite load, no auto-alerting, Power BI model not yet connected. Documenting known limitations is a governance discipline. It sets accurate consumer expectations rather than overpromising.
- Breaking changes cannot be scheduled without a consumer notification plan. This is not a process bureaucracy; it is a service reliability commitment. If Finance built a report on `net_revenue` and you change the definition without telling them, you have broken their reporting at month-end.
- Delivery confidence is a gate on commitment, not a gate on execution. If the implementation approach is not understood, the item stays in backlog. Committing work with unknown unknowns creates schedule debt.
- The v1.1.0 items — incremental load, Power BI model, alerting — are sequenced in that order because incremental load is the data reliability improvement, the Power BI model is the consumer-facing improvement, and alerting is the operational improvement. Reliability before usability before operations is a defensible sequencing principle.
