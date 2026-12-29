# Five-minute demonstration

Before recording: set REMINDER_MINUTES=2 and CHECK_SECONDS=5 in .env, then restart run_local.py. Open the asset register and the local SMTP inbox in two tabs. Use unique tags and serials if rerunning the demo. Use the passwords from your own .env; do not show them on screen.

| Time | Action |
| --- | --- |
| 0:00–0:55 | Sign in as capturer. Add a Laptop / Desktop with the sample below. Show that the fields change with type and submitting produces Pending Approval. |
| 0:55–1:45 | Add a UPS. Enter its specific fields. Show My submissions (both pending) and the empty approved register. |
| 1:45–2:15 | Open the local SMTP inbox: two approval-request emails, record links. Sign out and sign in as approver. Open Pending my approval. Approve laptop; show it is live. |
| 2:15–3:10 | Open Asset types, add Mobile Phone with Storage (integer, GB), IMEI (text) and Operating system (text). Show that no migration/code edit is needed. Keep UPS pending until two minutes have elapsed from submission. |
| 3:10–3:45 | Open the local SMTP inbox and show the UPS reminder; refresh UPS detail to show System / Reminder sent in history. Reject UPS with reason “Verify battery count”. |
| 3:45–4:30 | Sign back in as capturer, open rejected UPS, edit battery count and resubmit; show the audit history and pending state. Open Add asset and choose Mobile Phone to show the new fields. |
| 4:30–5:00 | Show register search/filter and explain JSONB / database server time / unique reminder periods. End recording. |

## Sample data

Common fields (both): Branch Durban, assigned user Test User, status In use, purchase date 2026-01-15 (or any past date), warranty expiry 2028-01-15, vendor Demo IT Supplies.

- Laptop: tag LAP-DEMO-01, make Dell, model Latitude, serial DELL-001, price 9500.00, invoice PO-1001. CPU Intel Core i5; RAM 16; SSD; disk capacity 512; OS Windows 11 Pro; hostname LAP-DEMO-01.
- UPS: tag UPS-DEMO-01, make APC, model Smart-UPS, serial APC-001, price 3500.00, invoice PO-1002. Capacity 1500 VA, 0.9 kW; input/output 230 V; battery count 2; battery replacement date 2027-01-15.

## Walkthrough preparation

Explain the two statuses (workflow versus operational). Show why database constraints complement input validation; why row locks prevent double decisions; how a reminder's unique key avoids duplicate emails. Practice adding a new field to a *new* type and running the tests. Read the code rather than memorising the explanation. The assessment requires you to demonstrate and explain your own understanding.

### Recording the video

Use Windows Snipping Tool screen recording, Xbox Game Bar, OBS Studio, or your OS's screen recorder. Record the actual browser and the local SMTP inbox, with the browser maximised and a clean demo database. Save as MP4 and check duration is no more than five minutes. A written script is not a substitute for the required recording.
