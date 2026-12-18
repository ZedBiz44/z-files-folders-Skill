import importlib.util
from pathlib import Path
import unittest
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))

spec = importlib.util.spec_from_file_location('cross', Path(__file__).parents[1] / 'scripts/check_cross_duplicates.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def item(fid, path, md5='a' * 32, size=100, active=True, dependency=None):
    row = dict(id=fid, path=path, active=active, mimeType='video/mp4', md5Checksum=md5, size=size)
    if dependency:
        row['dependency'] = dependency
    return row


def inv(name, *items):
    return {'name': name, 'items': list(items)}


class CrossDuplicateTests(unittest.TestCase):
    def run_check(self, *inventories):
        return module.check(list(inventories))

    def test_same_content_in_two_assignments_fails(self):
        result = self.run_check(inv('VideoAssignment', item('a', 'Review-Files/ep05.mp4')),
                                inv('MiniEpisodes', item('b', 'Mini-Episode-Vids/ep05-final.mp4')))
        self.assertFalse(result['passed'])
        self.assertEqual(result['issues'][0]['type'], 'cross_inventory_exact_duplicates')

    def test_same_name_different_content_passes(self):
        result = self.run_check(inv('A', item('a', 'file.mp4')), inv('B', item('b', 'file.mp4', md5='b' * 32)))
        self.assertTrue(result['passed'])

    def test_same_content_different_name_fails(self):
        result = self.run_check(inv('A', item('a', 'one.mp4')), inv('B', item('b', 'two.mp4')))
        self.assertFalse(result['passed'])

    def test_documented_dependency_across_inventories_passes(self):
        copy = item('b', 'Assembly/script-data/clip.mp4', dependency={'reason': 'editing script loads this path', 'for_id': 'a'})
        self.assertTrue(self.run_check(inv('A', item('a', 'Source-Files/clip.mp4')), inv('B', copy))['passed'])

    def test_dependency_pointing_at_copy_fails(self):
        anchor = item('a', 'Source-Files/clip.mp4', dependency={'reason': 'copy of b', 'for_id': 'b'})
        copy = item('b', 'Assembly/clip.mp4', dependency={'reason': 'copy of a', 'for_id': 'a'})
        self.assertFalse(self.run_check(inv('A', anchor), inv('B', copy))['passed'])

    def test_archive_copy_ignored(self):
        self.assertTrue(self.run_check(inv('A', item('a', 'file.mp4')), inv('A', item('b', 'Archive/file.mp4', active=False)))['passed'])

    def test_incomplete_inventory_rejected(self):
        import json, tempfile, os
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as handle:
            json.dump({'items': []}, handle)
        try:
            with self.assertRaises(ValueError):
                module.load(handle.name)
        finally:
            os.unlink(handle.name)


if __name__ == '__main__':
    unittest.main()
