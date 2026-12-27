"""Check a complete, freshly fetched inventory; never read or change Drive."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

FOLDER = 'application/vnd.google-apps.folder'
WINDOWS_BASE = 'I:\\Shared drives\\'


def windows_path(relative_path, root_names=None, root_path=None, drive_roots=None):
    """One Windows path calculation for every check.

    Give root_names (names from the drive down to the approved root) or a root_path
    string such as 'Z-Ventures/ZVIM-Info-Marketing/ZVIM-Bizness-Bits'. The result is the
    complete equivalent Windows path, for example
    'I:\\Shared drives\\Z-Ventures\\ZVIM-Info-Marketing\\ZVIM-Bizness-Bits\\file.png'.
    A plan row may start with another drive label such as 'Z1GC:Owner/...'. Map the label
    to the real folder name with drive_roots, or the label is used as is.
    """
    path = (relative_path or '').replace('\\', '/').lstrip('/')
    match = re.match(r'^([A-Za-z][A-Za-z0-9_-]*):(.*)$', path)
    if match:
        name = (drive_roots or {}).get(match.group(1)) or match.group(1)
        rest = match.group(2).lstrip('/')
        return WINDOWS_BASE + name + '\\' + rest.replace('/', '\\')
    if root_names is None:
        root_names = [x for x in (root_path or '').replace('\\', '/').split('/') if x]
    parts = ['\\'.join(x for x in root_names if x), path.replace('/', '\\')]
    return WINDOWS_BASE + '\\'.join(p for p in parts if p)


def documented_dependency_group(group):
    """One original per checksum group. Every extra identical active file must point
    directly at that original with its own documented reason (for example an editing
    script that requires the file at a set path). Copies may not justify each other,
    a group without an original fails, and unlabelled duplicates still fail."""
    deps = [x.get('dependency') for x in group]
    if all(d is None for d in deps):
        return False
    anchors = [x for x, d in zip(group, deps) if d is None]
    if len(anchors) != 1:
        return False
    anchor = anchors[0]['id']
    for entry, dep in zip(group, deps):
        if dep is None:
            continue
        if not isinstance(dep, dict):
            return False
        reason, target = dep.get('reason'), dep.get('for_id')
        if not isinstance(reason, str) or not reason.strip() or target != anchor:
            return False
    return True


def check(data, root_path, max_path=250):
    if not isinstance(data, dict) or data.get('complete') is not True:
        raise ValueError('A complete, untruncated inventory is required')
    if not root_path or not 1 <= max_path <= 250:
        raise ValueError('Supply the full root path and a limit from 1 to 250')
    items = data.get('items')
    if not isinstance(items, list):
        raise ValueError('items must be a list')
    ids, paths, groups, issues = set(), set(), defaultdict(list), []
    longest = 0
    active_files = 0
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Every item must be an object')
        fid, path, mime = (item.get(k) for k in ('id', 'path', 'mimeType'))
        if not all(isinstance(v, str) and v for v in (fid, path, mime)):
            raise ValueError('Every item requires id, relative path and mimeType')
        if type(item.get('active')) is not bool:
            raise ValueError('Every item requires an explicit active boolean')
        if fid in ids:
            raise ValueError('Duplicate inventory ID: ' + fid)
        ids.add(fid)
        path = path.replace('\\', '/')
        if path.startswith('/') or any(p in ('', '.', '..') for p in path.split('/')):
            raise ValueError('Paths must be unambiguous and relative to root_path')
        if path in paths:
            issues.append({'type': 'duplicate_path', 'id': fid, 'path': path})
        paths.add(path)
        length = len(windows_path(path, root_path=root_path))
        longest = max(longest, length)
        if length > max_path:
            issues.append({'type': 'path_too_long', 'id': fid, 'path': path, 'length': length})
        if not item['active'] or mime == FOLDER:
            continue
        active_files += 1
        md5 = item.get('md5Checksum')
        if mime.startswith('application/vnd.google-apps.'):
            continue  # Native content and shortcut target access need separate review.
        if not isinstance(md5, str) or not re.fullmatch(r'[0-9a-fA-F]{32}', md5):
            issues.append({'type': 'missing_binary_checksum', 'id': fid, 'path': path})
            continue
        groups[md5.lower()].append({'id': fid, 'path': path, 'dependency': item.get('dependency')})
    allowed = []
    for group in groups.values():
        if len(group) > 1 and not documented_dependency_group(group):
            issues.append({'type': 'active_exact_duplicates', 'items': group})
        elif len(group) > 1:
            allowed.append([{'id': x['id'], 'path': x['path']} for x in group])
    return {'passed': not issues, 'items_checked': len(items), 'active_files': active_files,
            'maximum_path_length': longest, 'path_limit': max_path, 'allowed_dependency_copies': allowed, 'issues': issues,
            'scope': 'Metadata check only; content classification, access, source retention and findability require independent review.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('--root-path', required=True)
    parser.add_argument('--max-path', type=int, default=250)
    args = parser.parse_args()
    try:
        data = json.loads(args.inventory.read_text(encoding='utf-8-sig'))
        report = check(data, args.root_path, args.max_path)
    except (OSError, ValueError) as error:
        print(json.dumps({'passed': False, 'input_error': str(error)}))
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
