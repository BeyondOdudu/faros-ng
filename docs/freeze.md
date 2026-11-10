# Code freeze

Author: Oduduabasi Uwah.

FAROS-NG was frozen at tag **`v1.0.0`** on 19 October 2026, ahead of the 4 November target. The presentation
runs from this tag.

Releases since the freeze: `v1.0.1` (SPE note affiliation, docs only) and `v1.0.2` (10 November 2026, wording
only: caveat on the high-priority headline, two-page SPE note, data credits and a commercial-licence note). No
number, calculation, engine version or assumption version changed in either. `docs/FAROS-NG_SPE_note.docx` is
the Word copy of `docs/spe_note.md` as of v1.0.2.

## What the tag guarantees

* Engine `1.0.0`, assumption register `AR-2026-10-19`.
* The pre-flight (`python -m scripts.preflight --tests`) passes: pinned packages, snapshot checksums, offline
  fallback outputs matching the engine, key presentation numbers, and the full test suite (including the
  offline rehearsal tests with the network blocked).
* `presentation_fallback/` and `docs/spe_note.md` match engine output (`python -m scripts.note_figures`).

## Rules after the freeze

1. Only **blocker fixes** to code: a crash, a wrong number, or a confidentiality or licence problem. No new
   features before the presentation.
2. **Docs may change** (SPE note affiliation, run-sheet), as long as no number changes.
3. Every change after the tag must pass the pre-flight before it is pushed, and is released as `v1.0.x`.
4. If VNF access arrives before the presentation, it stays off. Licensed VNF work starts after the presentation
   on a `v1.1` branch, so the frozen numbers do not move.

## Known open items at freeze

* VIIRS Nightfire nightly data: licence pending (adapter built, gated off).
* SPE note affiliation: confirmed (Department of Petroleum and Gas Engineering, University of Lagos) in v1.0.1.
* Shallow-water tie-in cost: no public benchmark. It is shown as a break-even threshold (18.1 vs 20 MUSD), not
  hidden.
* Onshore CNG value (G-04, USD 7/MMBtu): scenario with no quoted source. 71 of the 76 high-priority sites depend
  on it; the count holds to USD 5/MMBtu and falls to 5 sites below that. Stated in the app, the note and the
  run-sheet. A sourced price is wanted for v1.1.
