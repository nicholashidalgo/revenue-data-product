# Stakeholder Engagement Model

## 1. Purpose

This document defines how the Revenue Data Product engages with its stakeholders — executives, operators, analysts, data engineers, BI developers, business owners, and governance reviewers. It covers decision forums, escalation paths, communication cadence, adoption reviews, metric reviews, and release signoff.

The engagement model is role-based and company-neutral. It is applicable to any organization building and operating a governed data product for Finance or Revenue Analytics consumption.

---

## 2. Business Use Case

A data product with no stakeholder engagement model will be underused, misused, or distrusted. Finance teams will apply their own filters to "fix" the data. Analytics teams will build parallel pipelines. Executives will not trust the numbers when the data product contradicts a report they have seen before.

The engagement model ensures that:
- Consumers understand what the product contains and what it excludes before they use it
- Governance reviewers are consulted on changes that affect the contract surface
- Executives see product health and roadmap progress on a cadence that supports strategic alignment
- Engineers receive consumer feedback early enough to act on it
- Changes are communicated before they are deployed, not after

---

## 3. Users and Stakeholders

| Stakeholder | Role Type | Primary Concern |
|---|---|---|
| Executive Sponsor | Strategic | Portfolio value, investment justification, strategic direction |
| Finance Director / VP Revenue | Business Owner | Revenue accuracy, SLA reliability, month-end close support |
| Finance Analyst | Operator / Consumer | Data definition accuracy; freshness; report stability |
| Revenue Analytics Lead | Operator / Consumer | Metric consistency; ad-hoc access; exclusion policy rationale |
| BI Developer | Technical Consumer | Schema stability; certified column usage; health tile availability |
| Data Product Owner | Product | All of the above; product accountability |
| Data Engineer | Technical Producer | Implementation clarity; change scope; test coverage |
| Data Governance Lead | Governance | Contract compliance; breaking change review; portfolio consistency |
| Platform / Infrastructure | Technical Enabler | Workspace capacity; security; secret scope management |

---

## 4. Product Scope

The engagement model applies to the active v1.0.0 product and all subsequent versions. The consumer-facing commitment is the published data contract (`DATA_CONTRACT.md`). All consumer communications reference the data contract.

---

## 5. Operating Model

### Stakeholder Communication Principles

1. **The data contract is the source of truth for consumer expectations.** Changes to the product are communicated relative to the contract. "The metric definition has changed" means the data contract is being updated.
2. **Breaking changes are communicated before deployment.** Consumers are never surprised by a breaking change in a production data product.
3. **SLA failures are communicated proactively.** When the product misses its freshness SLA, the product owner communicates to primary consumers before they raise an inquiry.
4. **The roadmap is shared on a regular cadence.** Consumers and sponsors are not asked to guess what is coming.
5. **Consumer feedback is structured, not informal.** Feedback is collected against specific product capabilities, not general impressions.

### Engagement by Role

#### Executive Sponsor

| Engagement | Frequency | Content |
|---|---|---|
| Portfolio value report | Quarterly | SLA trend, consumer adoption, roadmap delivery, next-quarter priorities |
| Strategic direction review | Quarterly | Investment alignment; platform direction; portfolio sequencing |
| Incident brief | As needed | High-severity SLA failure; breaking change impact; consumer escalation |

Executives receive a summary, not operational detail. The SLA trend from the run log table is the primary data product health signal.

#### Finance Director / VP Revenue (Business Owner)

| Engagement | Frequency | Content |
|---|---|---|
| Product health review | Monthly | SLA status trend; AMBER/RED run count; open issues |
| Roadmap review | Quarterly | Committed items for next version; known limitations |
| Breaking change notification | Before deployment | Change description; impact on reports; migration timeline |
| Release notification | At release | Summary of changes in the new version |

The business owner is the consumer representative for breaking change approval. Their sign-off is required before a breaking change is deployed.

#### Finance Analyst / Revenue Analytics Lead (Operators / Consumers)

| Engagement | Frequency | Content |
|---|---|---|
| Onboarding | At consumer setup | Data contract walkthrough; grain, SLA, exclusion policy; Unity Catalog access |
| Metric definition Q&A | As needed | Certified metric definitions from `SEMANTIC_LAYER_AND_METRIC_GOVERNANCE.md` |
| SLA failure notification | Within SLA window | Failure message from run log; estimated resolution time |
| Non-breaking change notification | Before deployment | What is changing; expected impact (typically none) |
| Breaking change notification | 2+ weeks before deployment | Detailed change description; migration guidance |
| Feedback collection | Quarterly | Structured feedback on data quality, SLA reliability, metric accuracy |

Consumers should not redefine certified metrics in their downstream reports. Onboarding includes explicit guidance on this.

#### BI Developer (Technical Consumer)

| Engagement | Frequency | Content |
|---|---|---|
| Onboarding | At consumer setup | Schema documentation; certified columns; partitioning and ZORDER layout |
| Schema change notification | Before any DDL change | Column additions, type changes, partition changes |
| Breaking change notification | 2+ weeks before deployment | Full change description; Power BI model migration impact |
| Health tile specification (v1.1.0) | Design phase | Run log table schema; SLA status logic; query pattern |

BI developers need schema stability and certified column guarantees. The change notification cadence is more technical than business-owner communications.

#### Data Engineer (Technical Producer)

| Engagement | Frequency | Content |
|---|---|---|
| Backlog refinement | Per cycle | Scope review; dependency assessment; delivery confidence |
| Design review | Before complex changes | Architecture, DQ gate logic, DDL changes |
| Deployment coordination | At each release | Pre-deployment checklist; DDL application sequence; post-release monitoring |
| Incident response | As needed | DQ failure triage; root cause analysis; resolution |

Engineers need clear scope, classified change types, and a pre-deployment checklist. Ambiguous scope is the primary cause of unplanned breaking changes.

#### Data Governance Lead (Governance Reviewer)

| Engagement | Frequency | Content |
|---|---|---|
| Contract review | At each breaking change | Data contract compliance; portfolio consistency |
| Portfolio audit | Quarterly | Contract age; metric definition consistency across products |
| New consumer review | At each consumer onboarding | Access grant appropriateness; consumer use case alignment with product scope |

The governance lead is not in the approval path for non-breaking changes. Their involvement is triggered by breaking changes, new consumers, or portfolio-level governance concerns.

---

## 6. Architecture

### Communication Channels (Reference Model)

The engagement model is channel-neutral. The following are reference patterns for common enterprise environments:

| Communication Type | Reference Channel |
|---|---|
| Breaking change notification | Email to named consumer list; backed by data contract version record |
| SLA failure notification | Email or messaging platform (Slack, Teams) with link to run log |
| Release notification | Email + CHANGELOG update in repository |
| Executive portfolio report | Slide deck or executive dashboard; sourced from run log |
| Consumer feedback | Structured form, meeting, or ticketing system |
| Roadmap sharing | Shared document or wiki; reference `ROADMAP_AND_PRIORITIZATION_MODEL.md` |

### Decision Authority Matrix

| Decision | Authority |
|---|---|
| Breaking change approval | Data Product Owner + Business Owner (consumer sign-off) |
| Roadmap sequencing | Data Product Owner (with business owner input) |
| Data contract version | Data Product Owner + Governance Lead |
| Consumer onboarding (Unity Catalog access) | Data Product Owner + Platform / Infrastructure |
| Platform-level change (namespace, cluster) | Platform / Infrastructure |
| Strategic direction | Executive Sponsor |

---

## 7. Governance Workflow

### Escalation Path

| Issue | First Contact | Escalation |
|---|---|---|
| Data definition question | Data Product Owner | SEMANTIC_LAYER_AND_METRIC_GOVERNANCE.md / DATA_CONTRACT.md |
| SLA failure | Data Product Owner | Business Owner if not resolved within SLA window |
| Breaking change dispute | Data Product Owner + Business Owner | Data Governance Lead |
| Access request | Data Product Owner | Platform / Infrastructure |
| Product scope dispute | Data Product Owner | Executive Sponsor |

### Consumer Onboarding Checklist

When a new consumer is onboarded:

- [ ] Data contract reviewed with consumer (grain, SLA, inclusions, exclusions)
- [ ] Certified metric definitions reviewed (`SEMANTIC_LAYER_AND_METRIC_GOVERNANCE.md`)
- [ ] Anti-patterns communicated (do not recompute certified metrics; use the table, not the source)
- [ ] Unity Catalog access granted to `revenue.silver` schema
- [ ] Consumer added to breaking change notification list
- [ ] Consumer use case documented in product backlog

### Release Signoff

Before each version release:

- [ ] Data Product Owner confirms scope is complete
- [ ] Business Owner confirms breaking changes (if any) are accepted
- [ ] Governance Lead confirms contract compliance (if data contract changed)
- [ ] CHANGELOG entry drafted and reviewed
- [ ] Consumer notification sent (for breaking changes)

---

## 8. Delivery Workflow

Stakeholder engagement is embedded in the delivery lifecycle:

- **Intake**: business owners identify the need; product owner assesses scope
- **Design**: consumers review grain, SLA, exclusions before contract is published
- **Build**: engineers receive classified change scope; no ambiguity on breaking vs. non-breaking
- **Publish**: consumers are onboarded with data contract walkthrough; access is granted
- **Operate**: SLA status monitored; consumers notified on failures; feedback collected quarterly
- **Extend**: roadmap shared with consumers and sponsors before version commitment
- **Deprecate**: consumers notified well in advance; migration timeline agreed

---

## 9. Operational Metrics

| Metric | Source |
|---|---|
| SLA failure notification timeliness | Time from RED/AMBER run to consumer notification |
| Breaking change lead time | Days between notification and deployment |
| Consumer onboarding completion | Checklist completion rate |
| Feedback collection rate | Quarterly feedback responses received |

These are reference metrics. They are not currently tracked in this repository.

---

## 10. Workplace Application

The stakeholder engagement model is applied in practice when:

- **Onboarding Finance**: walk through the data contract; explain the Completed-only exclusion policy; confirm the SLA; grant Unity Catalog access; add to the breaking change notification list
- **Managing a month-end SLA concern**: proactively notify the Finance Director if the product runs AMBER in the week before month-end close; provide the run log failure message; give a resolution estimate
- **Handling a metric question**: direct the analyst to `SEMANTIC_LAYER_AND_METRIC_GOVERNANCE.md` for the certified definition; confirm the calculation does not need to be reproduced in their report
- **Coordinating a breaking change**: draft notification 2+ weeks in advance; schedule a walkthrough with the BI developer to assess Power BI model impact; get business owner sign-off before deployment
- **Running an executive quarterly review**: pull SLA trend from the run log table; summarize GREEN / AMBER / RED distribution; present v1.1.0 committed scope and rationale

---

## 11. Limitations

- Consumer registry is not implemented. The data contract does not currently list named consumers. Breaking change notifications rely on the product owner maintaining a manual consumer list.
- Feedback collection is not formalized. There is no structured feedback mechanism integrated with this repository.
- The executive portfolio report is a reference pattern; it has not been produced from this repository.
- SLA failure alerting is planned for v1.1.0. Until then, proactive SLA notifications require manual monitoring of the runs table.
- The decision authority matrix is a reference governance model. It has not been exercised through multiple governance cycles.

---

## 12. What This Does Not Claim

- No named consumers, consumer counts, or consumer organizations are claimed.
- Executive reviews, governance committee meetings, or formal stakeholder approval records are not claimed.
- Automated notification workflows (email, Slack, Teams) are not implemented in this repository.
- Consumer satisfaction scores or feedback results are not claimed.

---

## 13. Extension Path

| Extension | Description |
|---|---|
| Consumer registry in data contract | Add structured consumer list to `DATA_CONTRACT.md` for automated notification |
| Notification webhook (v1.1.0) | Trigger notification on DQ failure automatically |
| Feedback form | Structured quarterly consumer feedback collection |
| Stakeholder dashboard | Power BI report for product health, SLA trend, and roadmap status |
| Governance review calendar | Scheduled quarterly governance reviews as calendar artifacts |
| Executive report template | Reusable quarterly portfolio report template |

---

## 14. Interview Talking Points

- Breaking changes are a service reliability issue, not just a technical event. If a Finance analyst's month-end report breaks because you changed a metric definition without notification, you have created a business incident. The engagement model's most important function is preventing that.
- The consumer onboarding checklist is where governance discipline is transmitted to new consumers. The data contract is only valuable if consumers read it and understand what they are agreeing to. Onboarding is the moment that commitment is made.
- Proactive SLA failure communication is a trust-building behavior. Waiting for Finance to ask why the numbers changed is reactive. Sending a notification before they notice is what distinguishes a product team from a script team.
- The decision authority matrix prevents scope creep and governance bypass. If a consumer asks you to change the inclusion policy without executive sponsor involvement, the matrix makes clear that is not in scope for an engineer-level decision.
- The governance lead's role is not to slow down delivery. For non-breaking changes, they are not in the approval path. Their involvement is triggered by the events that actually require cross-product governance: breaking contract changes, new metric definitions, or consumers whose use case is outside the product scope.
