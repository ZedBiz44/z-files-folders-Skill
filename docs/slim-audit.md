# Slim audit, 2026-12-17

Draft for review. Nothing installed. Branch `slim-draft`.

## Measured before

- SKILL.md: 31,794 characters, 139 lines.
- Sections: Inspect, Decide and Challenge 6,700; Finish and Record 5,900; Choose One Primary Home 4,300; Organize By Purpose 3,400; Establish Scope and Access 2,300; Production Files and Records 2,200; Execute and Verify 2,200; Name Before Creating 1,600.

## Measured after

- SKILL.md: 9,977 characters, 117 lines (about 69 percent smaller than 31,794).
- references/examples.md: 4,458 characters (three teaching cases).
- references/scripts.md: 5,080 characters (commands, input formats, manifest fields).
- Scripts: Step B changes in check_completion.py, check_inventory.py and build_batch_log.py, covered by 69 tests.

## What moved or went

- Inspection detail, evidence rules, retries, platform notes, owner chain, Asana/Notion/GitHub split and legacy guidance were folded into the loop, hard floors, three activities and a placement table.
- Worked cases (Paradise Fishing, Ox Buildings, Bizness-Bits) are in references/examples.md instead of rules.
- Script commands and manifest fields are in references/scripts.md. SKILL.md keeps one line per script.
- Group inspection is allowed for similar files. One evidence row per original file is still required by the gate; a row with `group_id` takes its method and evidence from the group record.
- Duplicate search is proportional for a routine save. Full Z1GC and Z1VC search stays for imports and migrations.

## Hard floors kept

Plan before write, originals preserved, planned path length (230, max 250), cross-drive permission probe, trash only with approval, shortcut gives no access, checks are not quality, three retries, no invented approvals.

## Contradictions found in the old skill

- "Search every Z1VC and Z1GC assignment" for every copy conflicts with the quick save rule in the same file.
- "One evidence row per file" versus group inspection.
- 250 characters in the old text versus the 230 working limit.

## Corrections after Cody's review

- Organizing preserves every original. Approved cleanup is a separate step and the gate accepts a missing original only from `approved_removals` with a reason and approval reference.
- Destinations name the owner Graphic-Source-Files library, the Z1GC or Z1VC assignment, a shared library with shortcuts, and the owner of business records.
- New folders are allowed when they serve a clear purpose and follow the established structure.
- The path rule measures the complete equivalent Windows path including `I:\Shared drives\`.
- The three cases are teaching scenes without historical counts or claims.
- Plain headings: How to Work, Essential Rules, Saving Files, Organizing Existing Files, Cleanup.

## Step B script changes (existing scripts only)

- Plan gate: Windows path length (230, max 250, drive labels via `drive_roots`), missing extension, junk names, cleanup candidates.
- Group evidence rows in both gates.
- Approved cleanup list in the completion gate.
- Empty folder report in the batch log.
- No new scripts. The cross-drive permission probe stays a manual check.

## Second correction pass (Cody's review of e75208d)

- One Windows path calculation in check_inventory.windows_path. Plan mode reads root_ancestry from the manifest, so a 248-character planned path fails and a 241-character actual path is measured as 241.
- The completion gate compares each active file's real path with the saved plan and fails on a destination mismatch.
- Approved empty folder removals are accepted. A folder that had children in the before inventory also needs empty_evidence from a fresh check. Items inside an approved folder are covered by it.
- Regression tests: full path in plan mode and the CLI, Windows length in the inventory check, destination mismatch, approved folder removal, folder with children, folder still present.

## Third correction pass (Cody's review of d4f6977)

- Production folder naming: Z1GC owner folder ends in -Graphics, Z1VC owner folder ends in -Video, main business folder unchanged. Parent grouping folders and assignment names stay unchanged.
- An approved folder no longer covers files inside it. Every original file needs its own approval entry. Only subfolders go with an approved folder.
- A drive label with no drive_roots entry fails as unresolved_drive_label.
- Bizness-Bits cleanup proposal rebuilt with judgment: keep the organized non-archive copy, descriptive names before generic ones, keep HTML-referenced images. 91 trash candidates, all archived copies. 3 all-archive groups go to Needs decision. 22 empty folders.

## Fourth correction pass (Cody's review of 4dac940)

- A drive label with an empty drive_roots value fails as unresolved_drive_label.
- No exception left: every missing original ID, files and subfolders, needs its own approval entry. An approved folder covers nothing.
- Cleanup wording: Drive Trash keeps items for 30 days, then deletes them for good.
- Bizness-Bits: renamed bizness-bits-documentation to bizness-bits-documentation.docx after checking the file signature (Word document). Cody recommends: inspect the checklist graphic and keep the filename that describes it; keep cookingforyou.jpg subject to a reference check; keep the newsletter image003.jpg because the HTML needs it. Left for Jack to decide.
