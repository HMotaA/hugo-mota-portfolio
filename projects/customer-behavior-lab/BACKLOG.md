# Backlog: Customer Behavior Lab

Ideas and later work, newest first. Nothing here is scheduled until it moves into a plan.

- **Split Lighthouse into its own CI job (2026-12-15).** The site job runs the build, the end-to-end tests and
  Lighthouse in series. On PR #12 it took just over 15 minutes (end-to-end 5.6 min, Lighthouse 8.2 min), so its limit
  was raised to 25. A separate Lighthouse job running in parallel, with deploy waiting on it, would keep the site job
  well under its limit as tests grow.
