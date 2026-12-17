import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('checker', Path(__file__).parents[1] / 'scripts/check_inventory.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def item(fid='a', path='venture-file.png', active=True):
    return dict(id=fid, path=path, active=active, mimeType='image/png', md5Checksum='a'*32)


class InventoryTests(unittest.TestCase):
    def run_check(self, rows, **kwargs):
        return module.check({'complete': True, 'items': rows}, 'Drive/Venture', **kwargs)

    def test_retained_archive_duplicate_is_allowed(self):
        self.assertTrue(self.run_check([item(), item('b', 'Archive/file.png', False)])['passed'])

    def test_identical_active_versions_fail(self):
        result = self.run_check([item(), item('b', 'venture-file-02.png')])
        self.assertEqual(result['issues'][0]['type'], 'active_exact_duplicates')

    def test_documented_dependency_copy_is_allowed(self):
        copy_row = item('b', 'Assignment/Assembly/script-data/file.png')
        copy_row['dependency'] = {'reason': 'editing script loads this path', 'for_id': 'a'}
        result = self.run_check([item(), copy_row])
        self.assertTrue(result['passed'], result['issues'])
        self.assertEqual(len(result['allowed_dependency_copies']), 1)

    def test_unexplained_dependency_copy_fails(self):
        copy_row = item('b', 'Assignment/Assembly/script-data/file.png')
        copy_row['dependency'] = {'reason': '  ', 'for_id': 'a'}
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([item(), copy_row])['issues']])

    def test_dependency_pointing_outside_group_fails(self):
        copy_row = item('b', 'Assignment/Assembly/script-data/file.png')
        copy_row['dependency'] = {'reason': 'editing script loads this path', 'for_id': 'other'}
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([item(), copy_row])['issues']])

    def test_all_dependents_without_anchor_fails(self):
        a = item(); a['dependency'] = {'reason': 'x', 'for_id': 'b'}
        b = item('b', 'other/file.png'); b['dependency'] = {'reason': 'y', 'for_id': 'a'}
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([a, b])['issues']])

    def test_third_undocumented_copy_fails(self):
        b = item('b', 'Assignment/Assembly/data/file.png'); b['dependency'] = {'reason': 'script path', 'for_id': 'a'}
        c = item('c', 'Other/file.png')
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([item(), b, c])['issues']])

    def test_copies_cannot_justify_each_other(self):
        b = item('b', 'Assignment/Assembly/data/file.png'); b['dependency'] = {'reason': 'script path', 'for_id': 'a'}
        c = item('c', 'Other/file.png'); c['dependency'] = {'reason': 'other path', 'for_id': 'b'}
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([item(), b, c])['issues']])

    def test_two_documented_copies_of_one_original_pass(self):
        b = item('b', 'Assignment/Assembly/data/file.png'); b['dependency'] = {'reason': 'script path', 'for_id': 'a'}
        c = item('c', 'Other/file.png'); c['dependency'] = {'reason': 'second script path', 'for_id': 'a'}
        self.assertTrue(self.run_check([item(), b, c])['passed'])

    def test_copy_pointing_at_another_copy_fails(self):
        b = item('b', 'Assignment/Assembly/data/file.png'); b['dependency'] = {'reason': 'script path', 'for_id': 'c'}
        c = item('c', 'Other/file.png'); c['dependency'] = {'reason': 'other path', 'for_id': 'a'}
        self.assertIn('active_exact_duplicates', [x['type'] for x in self.run_check([item(), b, c])['issues']])

    def test_archive_path_is_included(self):
        self.assertFalse(self.run_check([item(path='Archive/'+'x'*240, active=False)])['passed'])

    def test_missing_checksum_fails_for_binary(self):
        row = item(); row.pop('md5Checksum')
        self.assertFalse(self.run_check([row])['passed'])

    def test_native_document_needs_separate_content_review(self):
        row = item(); row['mimeType']='application/vnd.google-apps.document'; row.pop('md5Checksum')
        self.assertTrue(self.run_check([row])['passed'])

    def test_incomplete_or_unclassified_input_rejected(self):
        with self.assertRaises(ValueError): module.check({'complete':False,'items':[]}, 'Drive')
        row=item(); row.pop('active')
        with self.assertRaises(ValueError): self.run_check([row])

    def test_duplicate_ids_and_ambiguous_paths_rejected(self):
        with self.assertRaises(ValueError): self.run_check([item(),item()])
        with self.assertRaises(ValueError): self.run_check([item(path='../file.png')])


if __name__ == '__main__': unittest.main()
