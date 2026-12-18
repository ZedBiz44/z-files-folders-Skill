"""Read-only check for identical active files across several inventories.

Use before saving a file, and again after a batch. It compares the owner's video and
graphic creation folders: every assignment and the shared assets folders. It compares
content by size and checksum, not by filename. A file with a different name still counts.

Each input file is {"name": "LABEL", "complete": true, "items": [...]}. Each item needs
id, path, mimeType and an explicit active boolean. Active binary files need md5Checksum.
A group of identical active files passes only when it has one original and every other
file points directly at that original with its own reason in dependency.reason and
dependency.for_id. Otherwise the checker reports the group.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

from check_inventory import documented_dependency_group


def load(path):
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or data.get('complete') is not True:
        raise ValueError('A complete, untruncated inventory is required: ' + str(path))
    items = data.get('items')
    if not isinstance(items, list):
        raise ValueError('items must be a list: ' + str(path))
    for item in items:
        if not isinstance(item, dict) or not all(isinstance(item.get(k), str) and item[k] for k in ('id', 'path', 'mimeType')):
            raise ValueError('Every item needs id, path and mimeType: ' + str(path))
        if type(item.get('active')) is not bool:
            raise ValueError('Every item needs an explicit active boolean: ' + str(path))
    return {'name': data.get('name') or Path(path).stem, 'items': items}


def check(inventories):
    groups, skipped, seen = defaultdict(list), 0, set()
    for inventory in inventories:
        for item in inventory['items']:
            if item['mimeType'] == 'application/vnd.google-apps.folder' or item.get('active') is not True:
                continue
            checksum, size = item.get('md5Checksum'), item.get('size')
            if not checksum or size is None:
                skipped += 1
                continue
            key = (str(size), checksum)
            if (inventory['name'], item['id']) in seen:
                raise ValueError('Duplicate inventory ID ' + item['id'])
            seen.add((inventory['name'], item['id']))
            groups[key].append({'inventory': inventory['name'], 'id': item['id'], 'path': item['path'], 'dependency': item.get('dependency')})
    issues = []
    for (size, checksum), group in sorted(groups.items(), key=lambda pair: pair[0][1]):
        if len(group) < 2:
            continue
        if not documented_dependency_group(group):
            issues.append({'type': 'cross_inventory_exact_duplicates', 'md5Checksum': checksum, 'size': int(size),
                           'items': [{k: row[k] for k in ('inventory', 'id', 'path')} for row in group],
                           'next_action': 'Reuse one original. Replace the others with shortcuts, or record a demonstrated production dependency that points at the original'})
    return {'passed': not issues, 'inventories': [i['name'] for i in inventories],
            'checked_files': sum(len(i['items']) for i in inventories) - skipped,
            'identical_groups': sum(1 for g in groups.values() if len(g) > 1),
            'skipped_without_checksum': skipped, 'issues': issues,
            'scope': 'Active binary files with size and checksum. Native Google documents, shortcuts and inactive files are not compared.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventories', nargs='+', type=Path)
    args = parser.parse_args()
    try:
        result = check([load(p) for p in args.inventories])
    except (OSError, ValueError) as error:
        print(json.dumps({'passed': False, 'input_error': str(error)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
