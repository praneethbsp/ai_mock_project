# DataSync Corp. — Service Level Agreement v3.0

**Status:** Official (Executed) **Effective Date:** 1 November 2025 **Supersedes:** DataSync SLA v2.1
**Parties:** DataSync Corp. ("Provider") and Customer ("Client")

---

## Section 1 — Scope

1.1 This Agreement governs the DataSync managed ETL and replication service, including connectors, the pipeline scheduler and the web console.

1.2 Severity levels: **P1** (pipeline outage or data corruption in production), **P2** (significant delay or partial failure), **P3** (minor issue or question).

## Section 2 — Response and Resolution Targets

2.1 **P1:** initial response within **30 minutes**; resolution within **6 hours**, 24x7.

2.2 **P2:** initial response within **2 hours**; resolution within **24 hours**.

2.3 **P3:** initial response within **1 business day**; resolution within **5 business days**.

2.4 Status updates for open P1 incidents shall be provided at least every **60 minutes**.

## Section 3 — Security Incident Notification

3.1 DataSync shall notify the Client of any confirmed Security Incident affecting Client Data within **48 hours** of discovery.

## Section 4 — Data Retention

4.1 Pipeline payload data in transit buffers is retained for no longer than **7 days**.

4.2 Job logs and run metadata are retained for **180 days**.

4.3 Upon termination, Client Data is deleted within **30 days**, and a certificate of deletion is provided on request.

## Section 5 — Backup, RPO and RTO

5.1 Pipeline configuration and metadata are backed up every **4 hours** to a geographically separate region.

5.2 **Recovery Point Objective (RPO):** 4 hours.

5.3 **Recovery Time Objective (RTO):** 8 hours.

5.4 DataSync performs disaster recovery tests at least **twice per year** and shares a summary report with the Client on request.
