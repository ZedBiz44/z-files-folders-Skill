# Scripts

All scripts are read-only on Drive, dependency-free Python 3 and live in `scripts/`. They read private JSON files. They cannot prove the input is fresh, true or correctly classified. Keep the inputs, outputs and logs in a private assignment location, never in GitHub.

## check_inventory.py

`python3 scripts/check_inventory.py INVENTORY.json --root-path FULL/DRIVE/APPROVED-ROOT --max-path 230`

Input: `{"complete": true, "items": [...]}`. Each item needs unique `id`, `path` relative to the approved root, `mimeType`, boolean `active`, and `md5Checksum` for active binary files. Add `dependency` (`{"reason": "...", "for_id": "..."}`) to any retained copy of an original. A group needs one original without a dependency and every copy pointing at it. Fetch with pagination and `supportsAllDrives`. Exit 1 means defects, exit 2 means invalid input.

## check_cross_duplicates.py

`python3 scripts/check_cross_duplicates.py A-INVENTORY.json B-INVENTORY.json`

Input: `{"name": "LABEL", "complete": true, "items": [...]}`. Compares active binary files by size and checksum across assignments and owners. Identical files under different names still count. One original per group. Every other active copy needs its own reason pointing at that original.

## storage_policy.py

- `python3 scripts/storage_policy.py --save-check continue=no reproduce=yes deliverable=no evidence=no reusable=no` answers the five save questions.
- `python3 scripts/storage_policy.py --role ROLE` maps a role such as inspection, voice-test, approved web version or graphic used in a video to its folder.

## check_completion.py

`python3 scripts/check_completion.py PRIVATE-MANIFEST.json [--plan-only]`

Use the plan-only mode before any write, and the full mode after the work. Start from `assets/completion-manifest.example.json`.

Manifest fields:
- `root_ancestry`: verified Shared Drive and parent names and IDs down to the approved root.
- `before`: complete original inventory. `after`: complete fresh inventory.
- `plan`: `recorded_at` (with time zone), `first_write_at`, `evidence_path` (saved plan JSON with one row per original file). Never backdate.
- `file_evidence`: one row per original file with `source_id`, `inspected`, `inspection_source_id` (reuse only for identical bytes), `inspection_method` and `inspection_evidence` (real tool results, not checksums, metadata or a sibling), `purpose`, `planned_path`, `classification_reason`, `active_id`, `match_method` (`binary`, `decoded_pixels` or `native_content`), `match_evidence`, and `original_content_evidence` for native Google files.

For files inspected as a group, write the group result in each row with the member list and the same evidence. Inspect the exceptions one by one. A failed viewer means the file is not inspected.

The gate checks coverage and metadata. It does not prove that a claim is true or that the classification is good.

## build_batch_log.py

`python3 scripts/build_batch_log.py --plan PLAN.json --after AFTER.json --before BEFORE.json [--other OTHER.json] --out DIR [--owner NAME] [--ancestry ANCESTRY.json] [--first-write-at TIME]`

Outputs `batch-log.csv`, `report.md` and `completion-manifest.draft.json`. Review the errors, outstanding decisions and duplicate groups before calling the batch done.

## Planned path length

Run the length check on the planned paths before the first write: the full path from the drive name to the filename, under 230 characters, never over 250. A short basename is not a check. The inventory check measures final paths. The plan check for planned paths is a Step B script change.
