# Delivery Operating Model

## 1. Purpose

This document defines how the Revenue Data Product is delivered, maintained, and evolved over time. It covers sprint and cycle planning, backlog refinement, demos and acceptance, dependency tracking, release management, documentation standards, user feedback loops, production readiness, and post-release support.

The delivery model is designed for a data product that runs as a nightly batch pipeline on Databricks with a published data contract and blocking DQ gates.

---

## 2. Business Use Case

A data product without a delivery operating model tends to accumulate ad-hoc changes, undocumented schema mutations, untested DQ gate modifications, and consumer surprises at month-end. The delivery operating model makes changes deliberate, documented, and safe — from backlog intake through release and post-release review.

For a Finance-grade revenue product, the cost of an unplanned breaking change is high. The delivery model prevents accidental breaking changes by classifying changes upfront and routing breaking changes through consumer notification before deployment.

---

## 3. Users and Stakeholders

| Role | Responsibility in Delivery |
|---|---|
| Data Product Owner | Approves scope for each delivery cycle; signs off on releases |
| Data Engineer | Implements changes; runs validation; maintains DDL and DQ module |
| Primary Consumers (Finance, Analytics) | Participate in acceptance; notify of impact; validate before cutover |
| BI Developer | Validates Power BI layer compatibility after schema changes |
| Data Governance Lead | Reviews breaking changes before deployment |
| Platform / Infrastructure | Approves platform-level changes (namespace, secret scope, cluster config) |

---

## 4. Product Scope

The delivery model applies to all changes to:

- `notebooks/silver/fact_sales_completed.py` — ingestion and transformation logic
- `dq/checks.py` — DQ gate logic and thresholds
- `sql/ddl/fact_sales_completed.sql` — silver table DDL
- `sql/ddl/fact_sales_completed_runs.sql` — run log table DDL
- `DATA_CONTRACT.md` — published data contract
- `CHANGELOG.md` — version history
- `docs/` — architecture diagrams and product documentation

---

## 5. Operating Model

### Delivery Cycle

The product operates on a version-based delivery cycle. There is no fixed sprint length defined; delivery is organized by version (1.0.0, 1.1.0, 2.0.0) with each version containing a defined set of roadmap items.

Within a version cycle:

1. **Scope definition**: product owner confirms which roadmap items are in scope for the version
2. **Design review**: for items affecting the data contract or architecture, a design review is conducted before implementation begins
3. **Implementation**: changes are made to notebooks, DQ module, DDL, and documentation
4. **Validation**: available validation commands are run; DQ module behavior is verified
5. **Acceptance**: primary consumer(s) confirm the change meets the expected behavior
6. **Release documentation**: CHANGELOG is updated; data contract is updated if changed
7. **Release**: change is deployed to the Databricks workspace
8. **Post-release review**: SLA status and run log are monitored for the first N runs after release

### Backlog Refinement

The backlog is the set of unsequenced requests and improvements that have not been committed to a version. Backlog refinement is the periodic process of:

- Reviewing new requests and triaging against the prioritization criteria in `ROADMAP_AND_PRIORITIZATION_MODEL.md`
- Assessing dependency readiness for near-term items
- Moving ready items to the committed roadmap with version targets
- Closing or deferring items that no longer have a business driver

### Breaking vs. Non-Breaking Classification

Every change is classified before implementation:

| Change Type | Classification | Consumer Notification | CHANGELOG |
|---|---|---|---|
| New column | Non-breaking | Optional | Required |
| New partition | Non-breaking | Recommended | Required |
| New DQ gate | Non-breaking | Recommended | Required |
| Changed DQ threshold | Non-breaking (if threshold tightens) | Recommended | Required |
| Removed column | Breaking | Required | Required |
| Column rename | Breaking | Required | Required |
| Changed metric calculation | Breaking | Required | Required |
| Changed inclusion/exclusion policy | Breaking | Required | Required |
| Changed grain | Breaking | Required | Required |
| Changed SLA | Breaking (if loosened) | Required | Required |

Breaking changes require consumer notification and a migration timeline before deployment. This is defined in `DATA_CONTRACT.md`: "Breaking changes require a new table version."

---

## 6. Architecture

### Release Artifacts

Each version release produces the following artifacts:

| Artifact | Description |
|---|---|
| Updated notebooks | `notebooks/silver/`, `notebooks/dq/` |
| Updated DQ module | `dq/checks.py` |
| Updated DDL | `sql/ddl/` — applied to Databricks workspace |
| Updated data contract | `DATA_CONTRACT.md` — version incremented if changed |
| Updated CHANGELOG | `CHANGELOG.md` — version entry with Added / Changed / Fixed / Known Limitations |
| Updated documentation | `docs/` — architecture diagram if topology changed |

### DDL Change Management

Schema changes to the silver table or run log table are managed via SQL scripts in `sql/ddl/`. The Delta table uses `columnMapping.mode = 'name'`, which supports column rename and drop without table recreation for minor changes. Breaking changes that affect the grain or partition scheme require the table to be dropped and recreated, with a migration window for consumers.

### DQ Gate Change Management

Changes to gate logic or thresholds in `dq/checks.py` are treated as product changes. Threshold values (`FRESHNESS_SLA_DAYS`, `DRIFT_TOLERANCE_PCT`) are named constants, not magic numbers, specifically so changes are visible in code review and CHANGELOG.

---

## 7. Governance Workflow

### Pre-Deployment Checklist

Before any change is deployed:

- [ ] Change classified as breaking or non-breaking
- [ ] Data contract updated if semantics or schema changed
- [ ] CHANGELOG entry drafted
- [ ] Consumer notification sent (breaking changes only)
- [ ] Migration timeline agreed (breaking changes only)
- [ ] Governance lead sign-off (breaking changes only)
- [ ] DDL change tested against a non-production catalog (if applicable)
- [ ] DQ module validates expected behavior

### Post-Release Checklist

After deployment:

- [ ] Pipeline runs successfully (Databricks Workflow job status)
- [ ] Run log row written with `checks_passed = true`
- [ ] `sla_status = 'GREEN'` on first post-release run
- [ ] No consumer-reported regressions within 48 hours
- [ ] CHANGELOG committed with release date

---

## 8. Delivery Workflow

### v1.0.0 Delivery (Completed)

The v1.0.0 release delivered:
- JDBC ingestion pipeline (`notebooks/silver/fact_sales_completed.py`)
- Completed-only transformation with inner-join dimension conformance
- Delta table DDL with partitioning and ZORDER (`sql/ddl/fact_sales_completed.sql`)
- Run log table DDL (`sql/ddl/fact_sales_completed_runs.sql`)
- Blocking DQ gates with reconciliation (`dq/checks.py`)
- DQ task wrapper notebook (`notebooks/dq/run_checks_task.py`)
- Published data contract (`DATA_CONTRACT.md`)
- Architecture diagram (`docs/architecture.mmd`, `docs/architecture.png`)
- Versioned CHANGELOG (`CHANGELOG.md`)

Known limitations documented at release: full-overwrite load; Power BI model not yet connected; no auto-alerting.

### v1.1.0 Delivery (Planned)

| Item | Implementation Notes |
|---|---|
| Incremental MERGE | Change write mode in `notebooks/silver/` from `overwrite` to MERGE on `transaction_id`; add CHANGELOG entry; no contract change |
| Power BI semantic model + health tile | New consumer layer; Unity Catalog service principal grant; no table change |
| DQ failure alerting webhook | Post-failure notification in `dq/checks.py`; no schema change |

---

## 9. Operational Metrics

| Metric | Source | Status |
|---|---|---|
| Post-release SLA pass rate | `sla_status` in run log | Observable from implemented infrastructure |
| Post-release DQ gate pass rate | `checks_passed` in run log | Observable |
| Time from release to consumer-reported issue | Support intake (not formalized) | Reference metric |
| Breaking change frequency | CHANGELOG version history | Observable |
| Non-breaking change cycle time | Intake date to release date | Reference metric (not tracked) |

---

## 10. Workplace Application

This delivery model is used in practice when:

- **Planning a new version**: confirm scope, classify all changes, assess dependencies, draft CHANGELOG entry before implementation begins
- **Handling an unplanned change request**: triage against the backlog; classify; determine if it fits the current version or defers to the next
- **Managing a breaking change**: draft consumer notification; agree migration timeline; get governance sign-off; schedule alongside or ahead of the change
- **Responding to a post-release regression**: check the run log for the first post-release runs; identify the failure message; triage against the pre-deployment checklist to identify which step was missed
- **Reporting delivery health**: "v1.0.0 delivered on time with all committed items. Two known limitations were documented at release. Both are addressed in the v1.1.0 scope."

---

## 11. Limitations

- Delivery tooling (Jira, Azure DevOps, GitHub Projects) is not integrated with this repository. Backlog and sprint tracking are manual.
- The pre-deployment and post-release checklists in this document are reference practices, not enforced automated gates.
- Consumer acceptance testing is defined as a delivery step but does not have a formal test harness. It is a manual confirmation by the primary consumer.
- The DQ module (`dq/checks.py`) has no unit test suite. Test coverage for the gate logic is limited to integration testing in the Databricks environment.
- CI/CD automation is not configured. There is no automated pipeline that runs validation on pull request.

---

## 12. What This Does Not Claim

- A live enterprise CI/CD pipeline is not claimed.
- Sprint velocity, burn-down charts, or delivery cycle time metrics are not claimed.
- Automated acceptance testing is not claimed.
- A formal project tracking tool integration is not claimed.
- Unit test coverage for `dq/checks.py` is not claimed.

---

## 13. Extension Path

| Extension | Description |
|---|---|
| Unit tests for `dq/checks.py` | `pytest`-based tests with mock SparkSession and known fixture data |
| CI validation on PR | GitHub Actions workflow: lint, format, import check, unit tests |
| GitHub Issues backlog | Structured intake and tracking for change requests |
| Automated CHANGELOG generation | Generate version entries from labeled PRs |
| Consumer acceptance test harness | SQL-based validation queries consumers run against the silver table |
| Pre-deployment DDL validation | Schema drift detection between DDL script and live table |

---

## 14. Interview Talking Points

- Breaking versus non-breaking classification is a delivery discipline, not just a documentation exercise. It determines whether consumer notification is required, whether a migration timeline needs to be agreed, and whether governance sign-off is needed. Without the classification, teams discover breaking changes at month-end.
- The CHANGELOG is a delivery artifact, not an afterthought. The v1.0.0 CHANGELOG documents known limitations and planned items. This is how consumers know the product's current boundaries and what to expect in the next version.
- The pre-deployment checklist encodes the lessons from every data incident caused by a deployment without complete preparation. Each item on the checklist corresponds to a real failure mode: data contract not updated, consumer not notified, DDL change not tested, DQ module not validated.
- The full-overwrite load pattern is documented as a known limitation at v1.0.0 release. That transparency is a delivery practice: consumers are not discovering limitations through failed reports; they are informed at release.
- Unit tests for the DQ gate module are the most valuable engineering extension to this delivery model. Blocking gates that cannot be tested in isolation from a live Spark cluster are a delivery risk. A `pytest` suite with mock fixtures would enable pre-deployment confidence on every change to `dq/checks.py`.
