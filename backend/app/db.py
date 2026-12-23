"""Data layer skeleton (Commit 0). Owner: Member B.

TODO(B): init_db(path)            - create SQLite tables (tickets, escalations); path from DATABASE_PATH env.
                                    No PII columns: store redacted excerpts only.
TODO(B): load_tickets(csv_path)   - read data/tickets.csv (columns: ticket_id,vendor,created_at,severity,
                                    response_mins,resolution_hours,sla_target_hours,category,description).
TODO(B): R1 rules                 - breach = resolution_hours > sla_target_hours; off-hours security alert =
                                    category security and 22:00-05:00 UTC; keyword hits (bypass, unauthorized, ...);
                                    injection-pattern detection -> injection_flag. Combine into risk_score.
TODO(B): overview_by_vendor()     - breach counts per vendor -> OverviewResponse.
TODO(B): save_escalation(...) / list_escalations() - persist approved/rejected drafts.
"""
