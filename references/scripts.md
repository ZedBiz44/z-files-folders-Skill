# Scripts

All scripts are read-only on Drive, dependency-free Python 3 and live in `scripts/`. They read private JSON files. They cannot prove the input is fresh, true or correctly classified. Keep the inputs, outputs and logs in a private assignment location, never in GitHub.

## check_inventory.py

`python3 scripts/check_inventory.py INVENTORY.json --root-path FULL/DRIVE/APPROVED-ROOT --max-path 230`

Input: `{"complete": true, "items": [...]}`. Each item needs unique `id`, `path` relative to the approved root, `mimeType`, boolean `active`, and `md5Checksum` for active binary files. Add `dependency` (`{"reason": "...", "for_id": "..."}`) to any retained copy of an original. A group needs one original without a dependency and every copy pointing at it. Path length is the complete equivalent Windows path: `I:\Shared drives\` plus the root path plus the item path. Fetch with pagination and `supportsAllDrives`. Exit 1 means defects, exit 2 means invalid input.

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
- `plan`: `recorded_at` (with time zone), `first_write_at`, `evidence_path` (saved plan JSON with one row per original file). Never backdate. Optional `drive_roots` maps a row's drive label to the real folder name, for example `{"Z1GC": "Z1GC-Graphic-Creation-Files"}`.
- `file_evidence`: one row per original file with `source_id`, `inspected`, `inspection_source_id` (reuse only for identical bytes), `inspection_method` and `inspection_evidence` (real tool results, not checksums, metadata or a sibling), `purpose`, `planned_path`, `classification_reason`, `active_id`, `match_method` (`binary`, `decoded_pixels` or `native_content`), `match_evidence`, and `original_content_evidence` for native Google files.
- `approved_removals` (optional): only for items on a cleanup list Jack approved. Each entry needs `id`, `reason` and `approval` (the reference to the approval). Empty folders are allowed too. A folder that had children in the before inventory also needs `empty_evidence` from a fresh check showing it is empty. Every missing original ID needs its own approval entry, files and subfolders alike. An approved folder never covers its contents. A missing original that is not on this list fails the gate. An entry that is still present also fails until the cleanup is done. The reviewer confirms every removal went to the Drive trash. The gate cannot tell trash from permanent delete, so the reviewer checks that.

Plan-only checks:
- Coverage: one row per original file.
- Inspection: a real inspection method and evidence for every row.
- Planned path: the complete Windows path (base `I:\Shared drives\` plus `root_ancestry` names from the manifest plus the row path). A plan with no `root_ancestry` fails closed. The completion gate also compares each active file's real path with the saved plan and fails on a mismatch. Over 230 characters fails as too long; over 250 fails as over the absolute max. A row with a drive label such as `Z1GC:...` uses `drive_roots` for the real name. A label with no `drive_roots` entry, or an entry with an empty name, fails as `unresolved_drive_label`.
- Missing extension: fails unless the row has `extension_exception` with the verified type.
- Junk names (Thumbs.db, desktop.ini, ~$ files, .tmp): fail unless the row is a `cleanup_candidate: true`. Cleanup candidates are trashed after approval, never moved or created.

Group inspection: when similar files were inspected together, add `groups` to the plan: `{"quote-series": {"inspection_method": "...", "inspection_evidence": "...", "members": ["id1", "id2"]}}`. A row or evidence row with `group_id` takes its method and evidence from the group. The member list must include the file's ID. Inspect the exceptions one by one. A failed viewer means the file is not inspected.

The gate checks coverage and metadata. It does not prove that a claim is true or that the classification is good.

## build_batch_log.py

`python3 scripts/build_batch_log.py --plan PLAN.json --after AFTER.json --before BEFORE.json [--other OTHER.json] --out DIR [--owner NAME] [--ancestry ANCESTRY.json] [--first-write-at TIME]`

Outputs `batch-log.csv`, `report.md` and `completion-manifest.draft.json`. The report lists errors, outstanding decisions, duplicate groups and empty folders (reported, never removed). Review them before calling the batch done.

## Planned path length

Run the plan-only gate before the first write. It measures the complete equivalent Windows path, including `I:\Shared drives\Z-Operations\...`, from the drive to the filename. A short basename is not a check. Keep planned paths under 230 characters and never over 250. The inventory check measures final paths after the work.
