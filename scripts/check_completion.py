"""Read-only completion gate. Checks evidence coverage, not the truth of claims."""
import argparse
from datetime import datetime
import json
import re
from pathlib import Path
from check_inventory import FOLDER, check, windows_path

JUNK_NAMES = {'thumbs.db', 'desktop.ini', '.ds_store', 'ehthumbs.db', '.thumbs'}
PATH_NORMAL = 230
PATH_ABSOLUTE = 250


def inspection_unavailable(row):
    """Reject explicit admissions of missing content inspection, not just short labels."""
    method = row.get('inspection_method', '').lower().strip()
    return method in ('binary', 'checksum', 'download', 'metadata') or bool(re.search(
        r'\b(?:assumed|assuming|unavailable|failed|path restriction|file not found|'
        r'not (?:opened|viewed|read|inspected|rendered|rasterized)|sibling)\b', method))


def _text(value):
    return value if isinstance(value, str) else ''


def _basename(path):
    return path.replace('\\', '/').rstrip('/').rsplit('/', 1)[-1]


def _is_junk(name):
    low = name.lower()
    return low in JUNK_NAMES or low.startswith('~$') or low.endswith('.tmp')


def _group_fields(groups, group_id, member):
    """Return (method, evidence) from a group record, or None when the group is invalid."""
    group = groups.get(group_id) if isinstance(groups, dict) else None
    if not isinstance(group, dict) or member not in (group.get('members') or []):
        return None
    return _text(group.get('inspection_method')), _text(group.get('inspection_evidence'))


def check_file_plan(plan, before, root_names=None, drive_roots=None):
    """Check the saved file decisions before any remote mutation."""
    originals = {x['id'] for x in before['items'] if x['mimeType'] != FOLDER}
    rows = plan.get('file_plan', [])
    ids = [x.get('source_id') for x in rows]
    issues = []
    if set(ids) != originals or len(ids) != len(set(ids)):
        issues.append({'type': 'prewrite_file_coverage', 'missing': sorted(originals - set(ids))})
    if root_names is None:
        root_names = [x.get('name', '') for x in before.get('root_ancestry', [])]
    if not root_names:
        root_names = [x.get('name', '') for x in plan.get('root_ancestry', [])]
    drive_roots = drive_roots or plan.get('drive_roots', {})
    groups = plan.get('groups', {})
    required = ['planned_path', 'purpose', 'classification_reason']
    for row in rows:
        sid = row.get('source_id')
        method, evidence = _text(row.get('inspection_method')), _text(row.get('inspection_evidence'))
        if row.get('group_id'):
            found = _group_fields(groups, row['group_id'], sid)
            if found is None:
                issues.append({'type': 'invalid_inspection_group', 'id': sid})
                method, evidence = '', ''
            else:
                method, evidence = found
        if any(not _text(row.get(k)).strip() for k in required) or not method.strip() or not evidence.strip():
            issues.append({'type': 'incomplete_prewrite_decision', 'id': sid})
        if inspection_unavailable({'inspection_method': method}):
            issues.append({'type': 'content_not_inspected', 'id': sid})
        planned = _text(row.get('planned_path'))
        if not planned.strip():
            continue
        if row.get('cleanup_candidate') is True:
            continue  # cleanup candidates are trashed after approval, never moved or created
        if not root_names and not re.match(r'^[A-Za-z][A-Za-z0-9_-]*:', planned):
            issues.append({'type': 'missing_root_ancestry_for_path_check', 'id': sid})
            continue
        label = re.match(r'^([A-Za-z][A-Za-z0-9_-]*):', planned)
        if label and label.group(1) not in drive_roots:
            issues.append({'type': 'unresolved_drive_label', 'id': sid, 'detail': label.group(1)})
            continue
        name = _basename(planned)
        if _is_junk(name):
            issues.append({'type': 'junk_in_plan', 'id': sid, 'detail': name})
            continue
        if ('.' not in name or name.endswith('.')) and not _text(row.get('extension_exception')).strip():
            issues.append({'type': 'missing_extension', 'id': sid, 'detail': name})
        length = len(windows_path(planned, root_names=root_names, drive_roots=drive_roots))
        if length > PATH_ABSOLUTE:
            issues.append({'type': 'planned_path_over_absolute_max', 'id': sid, 'length': length})
        elif length > PATH_NORMAL:
            issues.append({'type': 'planned_path_too_long', 'id': sid, 'length': length})
    return issues


def approved_removals(data, originals):
    """Validate the specifically approved cleanup list. Only listed, approved items may be missing."""
    issues, approved = [], {}
    for entry in data.get('approved_removals', []) or []:
        entry = entry if isinstance(entry, dict) else {}
        fid = _text(entry.get('id')).strip()
        if not fid or not _text(entry.get('reason')).strip() or not _text(entry.get('approval')).strip():
            issues.append({'type': 'invalid_approved_removal', 'id': fid or None,
                           'detail': 'id, reason and approval are required'})
            continue
        if fid not in originals:
            issues.append({'type': 'invalid_approved_removal', 'id': fid, 'detail': 'not a file in the before inventory'})
            continue
        original = originals[fid]
        if original['mimeType'] == FOLDER:
            folder = _text(original.get('path')).replace('\\', '/').rstrip('/')
            children = [x for k, x in originals.items() if k != fid and _text(x.get('path')).replace('\\', '/').startswith(folder + '/')]
            if children and not _text(entry.get('empty_evidence')).strip():
                issues.append({'type': 'invalid_approved_removal', 'id': fid,
                               'detail': 'folder had children in the before inventory; supply empty_evidence from a fresh check'})
                continue
        approved[fid] = entry
    return issues, approved


def _norm_path(path):
    path = _text(path).strip().replace('\\', '/')
    match = re.match(r'^[A-Za-z][A-Za-z0-9_-]*:(.*)$', path)
    if match:
        path = match.group(1)
    return '/'.join(p for p in path.split('/') if p not in ('', '.')).casefold()


def check_completion(data):
    issues = []
    ancestry = data.get('root_ancestry', [])
    if len(ancestry) < 2 or any(not x.get('id') or not x.get('name') for x in ancestry):
        raise ValueError('root_ancestry must contain verified Drive-to-approved-root IDs and names')
    root_names = [x['name'] for x in ancestry]
    root_path = '/'.join(root_names)
    inventory = data['after']
    report = check(inventory, root_path, PATH_NORMAL)
    issues.extend(report['issues'])
    before = data['before']
    if before.get('complete') is not True:
        raise ValueError('Complete before inventory required')
    originals = {x['id']: x for x in before['items']}
    if len(originals) != len(before['items']):
        raise ValueError('Duplicate original IDs')
    final = {x['id']: x for x in inventory['items']}
    rows = data.get('file_evidence', [])
    evidence = {x['source_id']: x for x in rows}
    if len(evidence) != len(rows):
        raise ValueError('Duplicate evidence source IDs')
    source_files = {k: v for k, v in originals.items() if v['mimeType'] != FOLDER}
    if set(evidence) != set(source_files):
        issues.append({'type': 'evidence_coverage',
                       'missing': sorted(set(source_files) - set(evidence)),
                       'unexpected': sorted(set(evidence) - set(source_files))})
    removal_issues, approved = approved_removals(data, originals)
    issues.extend(removal_issues)
    approved_folder_paths = [_text(originals[fid].get('path')).replace('\\', '/').rstrip('/') for fid in approved
                             if originals[fid]['mimeType'] == FOLDER]
    groups = data.get('groups', {})
    plan = data.get('plan', {})
    plan_rows = {r.get('source_id'): r for r in plan.get('file_plan', [])}
    issues.extend(check_file_plan(plan, before, root_names))
    try:
        planned = datetime.fromisoformat(plan['recorded_at'].replace('Z', '+00:00'))
        written = datetime.fromisoformat(plan['first_write_at'].replace('Z', '+00:00'))
        plan_ok = planned.tzinfo and written.tzinfo and planned <= written and plan.get('evidence_path')
    except (KeyError, ValueError, TypeError):
        plan_ok = False
    if not plan_ok:
        issues.append({'type': 'missing_prewrite_plan', 'detail': 'Supply actual plan and first-write receipt times; never backdate'})
    for fid, source in originals.items():
        current = final.get(fid)
        if current is None:
            if fid in approved:
                continue
            if source['mimeType'] == FOLDER and any(_text(source.get('path')).replace('\\', '/').startswith(p + '/') for p in approved_folder_paths):
                continue  # subfolders go with an approved folder; files never do
            issues.append({'type': 'missing_original', 'id': fid})
            continue
        if fid in approved:
            issues.append({'type': 'approved_removal_still_present', 'id': fid})
            continue
        if fid not in source_files:
            continue
        native = source['mimeType'].startswith('application/vnd.google-apps.')
        if not native and (not source.get('md5Checksum') or source.get('size') is None
                           or source.get('md5Checksum') != current.get('md5Checksum')
                           or str(source.get('size')) != str(current.get('size'))):
            issues.append({'type': 'original_integrity', 'id': fid})
        row = evidence.get(fid, {})
        method, inspection_evidence = _text(row.get('inspection_method')), _text(row.get('inspection_evidence'))
        if row.get('group_id'):
            found = _group_fields(groups, row['group_id'], fid)
            if found is None:
                issues.append({'type': 'invalid_evidence_group', 'id': fid})
                method, inspection_evidence = '', ''
            else:
                method, inspection_evidence = found
        required = ['purpose', 'planned_path', 'classification_reason', 'active_id', 'match_method', 'match_evidence']
        if (row.get('inspected') is not True or any(not _text(row.get(k)).strip() for k in required)
                or not method.strip() or not inspection_evidence.strip()):
            issues.append({'type': 'incomplete_file_evidence', 'id': fid})
        if inspection_unavailable({'inspection_method': method}):
            issues.append({'type': 'content_not_inspected', 'id': fid})
        inspected_id = row.get('inspection_source_id', fid)
        inspected_source = source_files.get(inspected_id, {})
        if inspected_id != fid and (native or not source.get('md5Checksum')
                                   or source['md5Checksum'] != inspected_source.get('md5Checksum')
                                   or str(source.get('size')) != str(inspected_source.get('size'))):
            issues.append({'type': 'unsupported_inspection_reuse', 'id': fid})
        active = final.get(row.get('active_id'), {})
        if active.get('active') is not True or active.get('mimeType') == FOLDER:
            issues.append({'type': 'missing_active_home', 'id': fid})
        planned_path = _norm_path(plan_rows.get(fid, {}).get('planned_path'))
        if planned_path and planned_path != _norm_path(active.get('path')):
            issues.append({'type': 'destination_mismatch', 'id': fid, 'planned': planned_path,
                           'actual': _norm_path(active.get('path'))})
        match_method = row.get('match_method')
        if match_method == 'binary':
            if native or source.get('md5Checksum') != active.get('md5Checksum') or str(source.get('size')) != str(active.get('size')):
                issues.append({'type': 'active_content_mismatch', 'id': fid})
        elif match_method == 'decoded_pixels':
            if not source['mimeType'].startswith('image/') or not active.get('mimeType', '').startswith('image/'):
                issues.append({'type': 'invalid_pixel_comparison', 'id': fid})
        elif match_method == 'native_content':
            if not native:
                issues.append({'type': 'invalid_native_comparison', 'id': fid})
        else:
            issues.append({'type': 'missing_content_comparison', 'id': fid})
        if native and not row.get('original_content_evidence'):
            issues.append({'type': 'missing_native_retention_evidence', 'id': fid})
    return {'passed': not issues, 'root_path': root_path,
            'original_items': len(originals), 'original_files': len(source_files),
            'approved_removals': len(approved), 'active_files': report['active_files'],
            'maximum_path_length': report['maximum_path_length'],
            'issues': issues, 'scope': 'Coverage and metadata only. Reviewer must verify actual inspection, evidence, classification, permissions, receipt times and that approved removals were trashed, not permanently deleted.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--plan-only', action='store_true', help='Validate the saved per-file plan before any Drive writes')
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding='utf-8-sig'))
        plan = data['plan']
        saved_path = Path(plan['evidence_path'])
        if not saved_path.is_absolute():
            saved_path = args.manifest.parent / saved_path
        saved = json.loads(saved_path.read_text(encoding='utf-8-sig'))
        if saved.get('recorded_at') != plan.get('recorded_at'):
            raise ValueError('Manifest plan timestamp differs from the saved plan')
        for key in ('file_plan', 'groups', 'drive_roots'):
            if key in saved:
                data['plan'][key] = saved[key]
        data['plan']['file_plan'] = saved.get('file_plan', [])
        if args.plan_only:
            if data['before'].get('complete') is not True:
                raise ValueError('Complete before inventory required')
            stamp = datetime.fromisoformat(plan['recorded_at'].replace('Z', '+00:00'))
            if stamp.tzinfo is None:
                raise ValueError('Plan timestamp must include timezone')
            root_names = [x.get('name', '') for x in data.get('root_ancestry', [])]
            issues = check_file_plan(data['plan'], data['before'], root_names)
            result = {'passed': not issues, 'issues': issues, 'scope': 'Saved per-file plan coverage, paths, extensions and junk; actual inspection still requires review'}
        else:
            result = check_completion(data)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        print(json.dumps({'passed': False, 'input_error': str(error)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
