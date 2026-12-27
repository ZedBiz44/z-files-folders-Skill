"""Build the batch log, duplicate comparison, completion report and decision list from
one saved plan plus the before and after inventories. Read-only on Drive.

Usage:
  python3 scripts/build_batch_log.py --plan PLAN.json --after AFTER.json \
      [--before BEFORE.json] [--other OTHER_INVENTORY.json ...] --out DIR \
      [--owner NAME] [--ancestry ANCESTRY.json] [--first-write-at ISO_TIME]

PLAN.json is the pre-write plan (file_plan rows). Inventories are {"complete": true, "items": [...]}.
Outputs in DIR: batch-log.csv, report.md, completion-manifest.draft.json.
The draft manifest still needs verified root_ancestry, real plan times and inspection
evidence reviewed against actual tool results. Never backdate the plan.
"""
import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from check_inventory import documented_dependency_group

HEADER = ['owner', 'source_id_or_path', 'source_modified_at', 'destination_id', 'destination_parent_id',
          'shared_drive_id', 'z_knowledge_key', 'destination_name', 'action', 'verification_result',
          'source_retained_at', 'archive_link', 'exception', 'next_action', 'verified_at']
HOLD_WORDS = ('hold', 'needs-review', 'tbd')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def files(inventory):
    return [x for x in inventory['items'] if x.get('mimeType') != 'application/vnd.google-apps.folder']


def find_destination(row, after):
    for item in after:
        if item.get('path') == row.get('planned_path'):
            return item
    for item in after:
        if item.get('id') == row.get('source_id'):
            return item
    return None


def duplicate_groups(items_by_inventory):
    groups = {}
    for label, items in items_by_inventory.items():
        for item in items:
            if item.get('active') is True and item.get('md5Checksum') and item.get('size') is not None:
                groups.setdefault((str(item['size']), item['md5Checksum']), []).append(dict(item, inventory=label))
    return {key: rows for key, rows in groups.items() if len(rows) > 1}


def build(plan, after, before=None, others=None, owner='', ancestry=None, first_write_at=''):
    others = others or {}
    rows, evidence, decisions, errors = [], [], [], []
    by_path = {x['path']: x for x in files(after)}
    sources = {x['id']: x for x in files(before)} if before else {}
    for row in plan.get('file_plan', []):
        source_id, planned = row.get('source_id'), row.get('planned_path', '')
        source = sources.get(source_id)
        dest = find_destination(row, files(after))
        verification, action, next_action = 'not found after write', 'copy', 'Check the destination and the write'
        if planned.strip().lower() in HOLD_WORDS or not planned.strip():
            action, verification, next_action = 'hold', 'held for review', 'Business owner decides where it goes'
            decisions.append({'source_id': source_id, 'reason': row.get('purpose', '') or 'Placed in Needs-Review or left unplaced'})
        elif dest:
            if source and source.get('md5Checksum') and dest.get('md5Checksum'):
                ok = source['md5Checksum'] == dest['md5Checksum'] and str(source.get('size')) == str(dest.get('size'))
                verification = 'checksum and size match' if ok else 'CHECKSUM MISMATCH'
                if not ok:
                    errors.append({'source_id': source_id, 'issue': 'Destination content differs from the original'})
            else:
                verification = 'destination found; no source checksum to compare'
            if source and source_id == dest.get('id'):
                action = 'in place'
            if source and source.get('name') != dest.get('name') and action != 'in place':
                action = 'copy and rename'
        else:
            errors.append({'source_id': source_id, 'issue': 'Planned destination missing from the after inventory'})
        rows.append({'owner': owner, 'source_id_or_path': source_id, 'source_modified_at': (source or {}).get('modifiedTime', ''),
                     'destination_id': (dest or {}).get('id', ''), 'destination_parent_id': ', '.join((dest or {}).get('parents', []) or []),
                     'shared_drive_id': (dest or {}).get('driveId', ''), 'z_knowledge_key': owner.split('-')[0] if owner else '',
                     'destination_name': (dest or {}).get('name', planned.rsplit('/', 1)[-1] if planned else ''),
                     'action': action, 'verification_result': verification, 'source_retained_at': 'unchanged',
                     'archive_link': '', 'exception': '', 'next_action': next_action, 'verified_at': datetime.now(timezone.utc).isoformat(timespec='seconds')})
        evidence.append({'source_id': source_id, 'inspected': True, 'inspection_source_id': source_id,
                         'inspection_method': row.get('inspection_method', ''), 'inspection_evidence': row.get('inspection_evidence', ''),
                         'purpose': row.get('purpose', ''), 'planned_path': planned, 'classification_reason': row.get('classification_reason', ''),
                         'active_id': (dest or {}).get('id', ''), 'match_method': 'binary',
                         'match_evidence': verification})
    by_inventory = {'after': files(after)}
    for label, other in others.items():
        by_inventory[label] = files(other)
    groups = duplicate_groups(by_inventory)
    duplicate_issues = []
    for (size, checksum), group in groups.items():
        active_after = [g for g in group if g['inventory'] == 'after']
        if not active_after:
            continue
        if not documented_dependency_group(active_after):
            duplicate_issues.append({'md5Checksum': checksum, 'size': int(size),
                                     'items': [{k: g[k] for k in ('inventory', 'id', 'path')} for g in group]})
    report = {'plan_rows': len(rows), 'verified': sum(1 for r in rows if r['verification_result'].startswith('checksum')),
              'errors': errors, 'outstanding_decisions': decisions, 'duplicate_groups': duplicate_issues,
              'empty_folders': empty_folders(after)}
    manifest = {'root_ancestry': ancestry or [],
                'before': before or {'complete': False, 'items': []},
                'after': after,
                'plan': {'recorded_at': plan.get('recorded_at', ''), 'first_write_at': first_write_at, 'evidence_path': ''},
                'file_evidence': evidence}
    return rows, report, manifest


def empty_folders(inventory):
    """Folders in the after inventory with no children. Report only, never remove."""
    folders, paths = [], []
    for item in inventory.get('items', []):
        path = item.get('path', '')
        if item.get('mimeType') == 'application/vnd.google-apps.folder' and path:
            folders.append(path)
        if path:
            paths.append(path)
    return sorted(f for f in folders if not any(p.startswith(f + '/') for p in paths))


def write(rows, report, manifest, out):
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'batch-log.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(rows)
    lines = ['# Batch report', '', '## Counts', '',
             f'- Plan rows: {report["plan_rows"]}',
             f'- Verified by checksum: {report["verified"]}',
             f'- Errors: {len(report["errors"])}',
             f'- Outstanding decisions: {len(report["outstanding_decisions"])}',
             f'- Duplicate groups needing action: {len(report["duplicate_groups"])}',
             f'- Empty folders to report for cleanup: {len(report["empty_folders"])}', '', '## Errors']
    lines += [f'- {e["source_id"]}: {e["issue"]}' for e in report['errors']] or ['- None']
    lines += ['', '## Outstanding decisions']
    lines += [f'- {d["source_id"]}: {d["reason"]}' for d in report['outstanding_decisions']] or ['- None']
    lines += ['', '## Duplicate groups needing action']
    for group in report['duplicate_groups']:
        lines.append(f'- {group["md5Checksum"][:12]} ({group["size"]} bytes)')
        lines += [f'  - {row["inventory"]}: {row["path"]}' for row in group['items']]
    if not report['duplicate_groups']:
        lines.append('- None')
    lines += ['', '## Empty folders to report for cleanup (not removed)']
    lines += [f'- {path}' for path in report['empty_folders']] or ['- None']
    (out / 'report.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    (out / 'completion-manifest.draft.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--after', type=Path, required=True)
    parser.add_argument('--before', type=Path)
    parser.add_argument('--other', type=Path, nargs='*', default=[])
    parser.add_argument('--ancestry', type=Path)
    parser.add_argument('--first-write-at', default='')
    parser.add_argument('--owner', default='')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        plan = load(args.plan)
        after = load(args.after)
        before = load(args.before) if args.before else None
        others = {p.stem: load(p) for p in args.other}
        ancestry = load(args.ancestry) if args.ancestry else None
        rows, report, manifest = build(plan, after, before, others, args.owner, ancestry, args.first_write_at)
        write(rows, report, manifest, args.out)
        print(json.dumps({'rows': len(rows), 'errors': len(report['errors']), 'decisions': len(report['outstanding_decisions']),
                          'duplicate_groups': len(report['duplicate_groups']), 'empty_folders': len(report['empty_folders']),
                          'output': str(args.out)}))
        return 1 if report['errors'] else 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({'error': str(error)}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
