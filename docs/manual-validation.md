# Manual offline validation — Windows, December 1, 2026

Student-operated browser and PowerShell test of the prior web build (commit 500415e). Evidence supplied in the project conversation includes screenshots, pasted audit history and two exported synthetic comparison JSON files. No private credentials or real business documents were included.

| Check | Observed result |
| --- | --- |
| Independent Windows regression | 28 tests passed, 11.556 seconds |
| Login and synthetic scenario | Coordinator logged in; 3 offers, 3 sources |
| Offline extraction | 27 fields, 24 supported, 3 unknown; displayed elapsed times 0.003, 0.002, 0.003 seconds |
| Field review | 24 approved, 3 left open; 5 flags |
| Original comparison | Current brief; 24 approved fields verified against original source lines |
| Revised quote | 3 active offers, 4 sources; old brief historical; request reopened |
| Regenerated comparison | Revised EUR 1350 and December 5; other offers unchanged; 24 approved fields linked to evidence; 6 flags |
| Approval and closure | Separate approver account; Approved then Closed |
| Audit | Registration, extraction, repeated review, supersession, invalidation and status events observed; initial Open to Collecting Quotes old/new values visible |

Both exported JSON files were independently checked against the source text shown in the browser: 24/24 approved references in each, 3 null open fields in each, other vendors unchanged across revision. This is scenario-specific evidence, not a general extraction accuracy or performance claim.

## Usability findings and refinement

1. Every review POST returned to the top. Add field/source fragment redirects and browser-side restoration of expanded sections and the anchor's prior viewport offset. No change to approval rules.
2. Required fields not yet extracted were labeled missing. Distinguish awaiting extraction, pending review, missing value, and unresolved.
3. Machine status labels were difficult to read. Display human-readable labels while retaining stored values.
4. The revision notice incorrectly requested review after all fields were reviewed. Report completed disposition without implying unresolved questions are resolved.
5. Closed requests still displayed human decision required. Show workflow completed; Approved shows human approval recorded.

The refinements do not require a database schema migration and do not rewrite historical comparison snapshots. The new comparison-rule version is comparison-v2. Regression tests cover redirects, readable labels, flag transitions and closure. Browser scroll restoration requires manual retesting. These are single-student observations, not the five-reviewer usability study specified in NFR-07. Live API evaluation and final performance testing are still pending.

### Follow-up browser test

The student ran all 31 regression tests on Windows (13.271 seconds, OK) and confirmed the scrolling fix worked. The student requested that opening another candidate automatically close the previous one. Candidate details now share a native HTML accordion group across the request page; original source evidence and nested correction panels are not grouped. The existing review redirect and scroll restoration remain unchanged. The existing web regression test now checks the accordion markup for all nine candidate fields. This follow-up commit requires a fresh regression run and browser verification of mutual exclusion.

### Input-quality feedback

The student confirmed the accordion worked and then registered a source with label/vendor `a` and content `aaaa`. The offline parser returned nine unknown candidates without invented facts. The prior build nevertheless showed it as an active offer. Added three explicit input modes, direct human-entered capture with no model invocation, narrow repeated-letter/punctuation screening, insufficient-information warning, comparison omission, and authorized source exclusion with reason and preserved evidence. A complete source is not required to register a genuine incomplete quote; the offline parser's inability to extract a fact is not proof the source is invalid. Updated tests and browser verification are pending.

### Bulk-review feedback

Student requested one-click review actions per vendor with individual overrides. Added three source-level controls with explicit confirmation and retained scroll context. Approve all applies only to supported values and preserves existing valid corrections. This reduces clicks, not the responsibility to inspect original evidence. Pending browser retest and regression execution.

### Final enhancement test plan

After updating, rerun the complete suite. In a fresh synthetic request verify progress, bulk review, collapse/filter controls, source-line highlighting, notification and error messages, exception acknowledgment followed by a changed quote, PDF/JSON export, approver rationale, and the diagnostics display. Check both historical and current briefs. Real live API runs must be evaluated separately. The latest full suite has not yet been executed.

### Final operations retest

Confirm the sidebar, three scenarios, built-in guide and health page. With no API key, verify no claim of live connectivity. Export an authorized synthetic request after saving a brief and inspect ZIP contents, original sources, review/audit records and reports. Verify no unrelated requests or account/session tables are included. Compare diagnostics with actual live runs later. Prior 50-test CI passed on Windows and Linux; new 54-test run pending.

### Review outcome visualization

Student screenshots of the generator scenario showed 9/9 reviewed for each vendor, including Dockside Power with five approved and four unresolved. The previous green progress bar represented completion only. The revised bar represents the outcome composition, with separate completion text and counts; verify the mixed green/yellow bar, red on rejection, and gray for pending. Updated regression execution and visual retest pending.

### Exception attribution

Student confirmed the segmented review bar and 55-test local run (26.143 seconds). The generator exceptions screenshot showed warnings without vendor labels. Updated the workbench to display vendor and source names above source-specific flags and distinguish cross-vendor comparisons. Retest the generator conflict, missing fields, cross-vendor differences and acknowledgment history; updated suite pending.

### Grouped exception workbench

Retest generator review: five Dockside flags grouped, cross-vendor differences separate, no empty groups. Filter Conflict/Missing/Difference, expand/collapse visible groups, verify status colors and candidate filters, check vendor counts and alphabetical order, click source links with source panels collapsed or filtered, and confirm sticky tabs/back-to-top. Acknowledgment notes and original fingerprints must remain intact. Browser interaction tests are pending; server regression checks cover markup, grouping and presentation-only ordering.

### Live conflict regression

Preserve pre-fix SR-9a942fea9451 ZIP (price proposal 850, conflicting 1100, no approval). On a fresh generator scenario, live extraction of Dockside should withhold price, preserve missing availability, show conflict warning and block price approval/correction. Approve all should leave price unresolved; other supported values can be approved. Old pending candidate must not be approvable after update. Register clarified revision and verify normal review. Save post-fix evidence ZIP and compare with pre-fix archive. This is a narrow labeled-price safeguard, not general semantic accuracy.
