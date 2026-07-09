# Defense demo scenario (3-5 minutes)

## Preparation

1. Run the local stack and migrations, then seed one account per role.
2. Place the validated four-class `best.pt` at the configured weights path if available; otherwise state clearly that the demo uses mock processing and use a preprocessed video record for Planner review.
3. Keep one local MP4/GPX demo pair from `storage/demo-scenarios/`. Record the complete demo once as a safety net; do not store new uploaded videos in Git.
4. Open three private browser sessions: Operator, Planner, and Admin.

## Script

- **0:00-0:40 - Operator:** sign in, show calibrated camera geometry, upload MP4+GPX, and point out streaming progress and asynchronous status polling.
- **0:40-1:20 - Processing:** show notification completion. Explain 2 FPS frame extraction, one model instance per worker, confidence filtering, severity scoring, GPX interpolation, and 5 m same-class deduplication.
- **1:20-2:30 - Planner:** open the heatmap, severity-colored markers, and synchronized video/canvas review. Click a marker or hazard row to open its video at the matching timestamp; click a bounding box to show class, confidence, severity, timestamp, GPS, and zone.
- **2:30-3:20 - Reporting:** filter by class/level/Admin-defined zone, verify severity-first preview ordering, and download matching CSV and PDF outputs.
- **3:20-4:15 - Admin:** create or rename a planning zone on the Admin zone map, change confidence threshold, show that workers read DB configuration without restart, review the audit event, and advance a support ticket.
- **4:15-5:00 - Evidence:** show the 10k-query results, three-worker distribution, exact 500 MiB upload result, test totals, measured four-class CPU metrics, and compact-dataset limitations.

If live AI or network access fails, switch to the pre-recorded run and the existing processed record; continue narrating the same architecture and measured evidence.
