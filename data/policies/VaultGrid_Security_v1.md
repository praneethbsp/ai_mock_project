# VaultGrid Ltd. — Security & Service Addendum v1.0

**Status:** Official (Executed) **Effective Date:** 1 March 2026
**Parties:** VaultGrid Ltd. ("Provider") and Customer ("Client")

---

## Section 1 — Scope

1.1 This Addendum governs the VaultGrid Secrets Management and Key Vault service, including the REST API, CLI and admin console.

1.2 "Security Incident" means any confirmed unauthorized access to, or disclosure, alteration or loss of, Client Data or credentials.

## Section 2 — Security Incident Response

2.1 VaultGrid shall notify the Client of any confirmed Security Incident within **12 hours** of discovery.

2.2 VaultGrid operates a 24x7 Security Operations Center. Suspected incidents are triaged within **30 minutes**.

2.3 Upon confirmation, VaultGrid shall: (a) contain the incident; (b) rotate any affected platform-managed keys within **2 hours**; (c) deliver a preliminary report within **48 hours** and a full post-incident report within **10 business days**.

2.4 The Client may report suspected incidents via the security hotline or the dedicated security ticket category; such tickets are treated as P1 until triaged.

## Section 3 — Encryption

3.1 All Client Data is encrypted at rest using **AES-256-GCM** and in transit using **TLS 1.2 or higher** (TLS 1.3 preferred).

3.2 Master keys are stored in FIPS 140-3 Level 3 validated HSMs.

3.3 Customer-managed keys (BYOK) are supported; VaultGrid personnel cannot export customer-managed key material.

## Section 4 — Access Reviews

4.1 VaultGrid shall review privileged access to production systems **quarterly** and revoke unused privileged accounts within **24 hours** of review completion.

4.2 Access for departing VaultGrid personnel is revoked within **4 hours** of separation.

4.3 All privileged access requires hardware-backed multi-factor authentication.

## Section 5 — Support SLA Targets

5.1 **P1 (Critical):** initial response within **15 minutes**; resolution within **4 hours**.

5.2 **P2 (High):** initial response within **1 hour**; resolution within **8 hours**.

5.3 **P3 (Normal):** initial response within **1 business day**; resolution within **5 business days**.

5.4 Missed P1/P2 resolution targets require an RCA within 5 business days.
