# CloudPulse Inc. — Service Level Agreement v2.0

**Status:** Signed (Executed) **Effective Date:** 1 January 2026 **Supersedes:** CloudPulse SLA v1 Draft (August 2024)
**Parties:** CloudPulse Inc. ("Provider") and Customer ("Client")

---

## Section 1 — Scope and Definitions

1.1 This Agreement governs the CloudPulse Observability Platform, including the metrics ingestion API, alerting engine and hosted dashboards.

1.2 "Incident" means any unplanned interruption or degradation of the Service.

1.3 "Response Time" means the time from ticket creation to the first substantive reply by a CloudPulse support engineer.

1.4 "Resolution Time" means the time from ticket creation until the Service is restored or a workaround acceptable to the Client is in place.

1.5 Severity levels:
- **P1 (Critical):** Service unavailable or data loss affecting production.
- **P2 (High):** Major feature degraded; no acceptable workaround.
- **P3 (Normal):** Minor issue, question or cosmetic defect.

## Section 2 — Incident Response and Resolution Targets

2.1 **P1 (Critical):** initial response within **15 minutes**; resolution within **4 hours**, 24x7x365.

2.2 **P2 (High):** initial response within **1 hour**; resolution within **12 hours**, 24x7.

2.3 **P3 (Normal):** initial response within **8 business hours**; resolution within **72 hours**.

2.4 If a resolution target is missed, CloudPulse shall provide a written Root Cause Analysis (RCA) within 5 business days.

2.5 Repeated breaches (three or more P1/P2 resolution breaches in a calendar quarter) entitle the Client to request an executive escalation review.

## Section 3 — Security Incidents and Breach Notification

3.1 CloudPulse shall notify the Client of any confirmed Security Incident affecting Client Data within **24 hours** of discovery.

3.2 Notification shall include: nature of the incident, data categories affected, containment actions taken and a named point of contact.

3.3 CloudPulse shall provide a final incident report within 10 business days of containment.

## Section 4 — Service Availability and Credits

4.1 CloudPulse commits to **99.9%** monthly uptime for the Service.

4.2 Service credits, as a percentage of the monthly fee:

| Monthly Uptime | Service Credit |
|---|---|
| 99.0% – < 99.9% | 10% |
| 95.0% – < 99.0% | 25% |
| < 95.0% | 50% |

4.3 Credits must be requested within 30 days of the end of the affected month. Credits are the Client's sole financial remedy for availability shortfalls.

## Section 5 — Audit Logging

5.1 CloudPulse shall retain administrative and access audit logs for a minimum of **12 months**.

5.2 Audit logs shall record user ID, timestamp (UTC), source IP and action performed, and shall be tamper-evident.

5.3 The Client may request an export of audit logs relating to its tenant once per quarter, delivered within 5 business days.
