import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_completion import check_completion, check_file_plan


def manifest():
    f = {'id': 'source', 'mimeType': 'image/png', 'md5Checksum': 'a' * 32, 'size': '12'}
    return {'root_ancestry': [{'id': 'drive', 'name': 'Shared-Drive'}, {'id': 'venture', 'name': 'Venture'}],
            'before': {'complete': True, 'root_ancestry': [{'id': 'drive', 'name': 'Shared-Drive'}, {'id': 'venture', 'name': 'Venture'}], 'items': [f]},
            'after': {'complete': True, 'items': [dict(f, path='Archive/source.png', active=False), dict(f, id='copy', path='venture-picture.png', active=True)]},
            'plan': {'recorded_at': '2026-09-16T10:00:00Z', 'first_write_at': '2026-09-16T10:01:00Z', 'evidence_path': 'private/plan.json', 'file_plan': [{'source_id': 'source', 'planned_path': 'venture-picture.png', 'purpose': 'website graphic', 'classification_reason': 'finished website graphic', 'inspection_method': 'image viewer', 'inspection_evidence': 'private/view.json'}]},
            'file_evidence': [{'source_id': 'source', 'inspected': True, 'inspection_method': 'successful image viewer', 'inspection_evidence': 'private/view.json', 'purpose': 'website graphic', 'planned_path': 'venture-picture.png', 'classification_reason': 'finished website graphic', 'active_id': 'copy', 'match_method': 'binary', 'match_evidence': 'private/hash.json'}]}


class CompletionTests(unittest.TestCase):
    def test_complete(self):
        self.assertTrue(check_completion(manifest())['passed'])

    def test_folder_only_plan_rejected(self):
        d = manifest(); d['plan']['file_plan'] = []
        self.assertIn('prewrite_file_coverage', [x['type'] for x in check_completion(d)['issues']])

    def test_checksum_is_not_content_inspection(self):
        d = manifest(); d['file_evidence'][0]['inspection_method'] = 'binary'
        self.assertIn('content_not_inspected', [x['type'] for x in check_completion(d)['issues']])
        d['plan']['file_plan'][0]['inspection_method'] = 'download'
        self.assertIn('content_not_inspected', [x['type'] for x in check_file_plan(d['plan'], d['before'])])

    def test_explicit_failed_inspection_cannot_pass_in_a_long_description(self):
        methods = [
            'local file size/type plus sibling Word brand-guide text; PDF pages not rasterized by pdf tool path restriction',
            'PDF viewer failed; file not found',
            'assumed from image',
            'content inspection unavailable',
        ]
        for method in methods:
            with self.subTest(method=method):
                d = manifest()
                d['file_evidence'][0]['inspection_method'] = method
                self.assertIn('content_not_inspected', [x['type'] for x in check_completion(d)['issues']])
                d['plan']['file_plan'][0]['inspection_method'] = method
                self.assertIn('content_not_inspected', [x['type'] for x in check_file_plan(d['plan'], d['before'])])

    def test_cli_reads_saved_plan_instead_of_claimed_rows(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/check_completion.py'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); d = manifest()
            d['plan']['evidence_path'] = 'plan.json'
            (root/'manifest.json').write_text(json.dumps(d))
            saved = copy.deepcopy(d['plan']); saved['file_plan'] = []
            (root/'plan.json').write_text(json.dumps(saved))
            command = [sys.executable, str(script), str(root/'manifest.json'), '--plan-only']
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            saved['file_plan'] = d['plan']['file_plan']
            (root/'plan.json').write_text(json.dumps(saved))
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(command[:-1], capture_output=True).returncode, 0)
            (root/'plan.json').unlink()
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)

    def test_missing_file_inspection(self):
        d = manifest(); d['file_evidence'] = []
        self.assertIn('evidence_coverage', [x['type'] for x in check_completion(d)['issues']])

    def test_sibling_jpeg_is_not_psd_inspection(self):
        d = manifest(); f = dict(d['before']['items'][0], id='psd', mimeType='image/x-photoshop', md5Checksum='b'*32)
        d['before']['items'].append(f)
        d['after']['items'] += [dict(f, path='Archive/source.psd', active=False), dict(f, id='psd-copy', path='venture-editable.psd', active=True)]
        row = copy.deepcopy(d['file_evidence'][0]); row.update(source_id='psd', active_id='psd-copy', inspection_source_id='source')
        d['file_evidence'].append(row)
        self.assertIn('unsupported_inspection_reuse', [x['type'] for x in check_completion(d)['issues']])

    def test_every_original_checked(self):
        d = manifest(); d['after']['items'][0]['md5Checksum'] = 'c'*32
        self.assertIn('original_integrity', [x['type'] for x in check_completion(d)['issues']])

    def test_late_plan(self):
        d = manifest(); d['plan']['recorded_at'] = '2026-09-16T10:02:00Z'
        self.assertIn('missing_prewrite_plan', [x['type'] for x in check_completion(d)['issues']])

    def test_includes_parent_prefix(self):
        d = manifest(); d['root_ancestry'][0]['name'] = 'D'*220
        r = check_completion(d)
        self.assertFalse(r['passed']); self.assertTrue(r['root_path'].startswith('D'*220))

    def test_pixel_equivalence_requires_evidence(self):
        d = manifest(); d['after']['items'][1]['md5Checksum'] = 'b'*32
        self.assertFalse(check_completion(d)['passed'])
        d['file_evidence'][0].update(match_method='decoded_pixels', match_evidence='private/pixel-proof.json')
        self.assertTrue(check_completion(d)['passed'])
        d['file_evidence'][0]['match_evidence'] = ''
        self.assertFalse(check_completion(d)['passed'])


if __name__ == '__main__':
    unittest.main()


class PlanPathAndCleanupTests(unittest.TestCase):
    def plan_issues(self, d):
        return [x['type'] for x in check_file_plan(d['plan'], d['before'])]

    def test_windows_path_is_measured_with_full_base(self):
        d = manifest(); d['plan']['file_plan'][0]['planned_path'] = 'a' * 200 + '.png'
        self.assertIn('planned_path_too_long', self.plan_issues(d))
        d['plan']['file_plan'][0]['planned_path'] = 'a' * 220 + '.png'
        self.assertIn('planned_path_over_absolute_max', self.plan_issues(d))

    def test_drive_label_uses_real_folder_name(self):
        d = manifest(); row = d['plan']['file_plan'][0]
        row['planned_path'] = 'Z1GC:Owner/Assignments/' + 'a' * 150 + '.png'
        self.assertEqual(self.plan_issues(d), ['unresolved_drive_label'])
        d['plan']['drive_roots'] = {'Z1GC': ''}
        self.assertEqual(self.plan_issues(d), ['unresolved_drive_label'])
        d['plan']['drive_roots'] = {'Z1GC': 'Z1GC-Graphic-Creation-Files-Long-Name'}
        self.assertEqual(self.plan_issues(d), [])
        d['plan']['file_plan'][0]['planned_path'] = 'Z1GC:Owner/Assignments/' + 'a' * 260 + '.png'
        self.assertIn('planned_path_over_absolute_max', self.plan_issues(d))

    def test_missing_extension_and_junk(self):
        d = manifest(); row = d['plan']['file_plan'][0]
        row['planned_path'] = 'Owner/no-extension'
        self.assertIn('missing_extension', self.plan_issues(d))
        row['extension_exception'] = 'type verified as PNG by the viewer'
        self.assertEqual(self.plan_issues(d), [])
        row['planned_path'] = 'Owner/Thumbs.db'
        self.assertIn('junk_in_plan', self.plan_issues(d))
        row['cleanup_candidate'] = True
        self.assertEqual(self.plan_issues(d), [])

    def test_plan_group_rows_take_group_evidence(self):
        d = manifest(); row = d['plan']['file_plan'][0]
        row['group_id'] = 'quote-series'; row.pop('inspection_method'); row.pop('inspection_evidence')
        self.assertIn('incomplete_prewrite_decision', self.plan_issues(d))
        d['plan']['groups'] = {'quote-series': {'inspection_method': 'contact sheet viewer', 'inspection_evidence': 'private/sheet.json', 'members': ['source']}}
        self.assertEqual(self.plan_issues(d), [])
        d['plan']['groups']['quote-series']['members'] = ['other']
        self.assertIn('invalid_inspection_group', self.plan_issues(d))

    def test_evidence_group_rows_take_group_evidence(self):
        d = manifest(); row = d['file_evidence'][0]
        row['group_id'] = 'quote-series'; row.pop('inspection_method'); row.pop('inspection_evidence')
        self.assertIn('incomplete_file_evidence', [x['type'] for x in check_completion(d)['issues']])
        d['groups'] = {'quote-series': {'inspection_method': 'contact sheet viewer', 'inspection_evidence': 'private/sheet.json', 'members': ['source']}}
        self.assertTrue(check_completion(d)['passed'])
        d['groups']['quote-series']['members'] = ['other']
        self.assertIn('invalid_evidence_group', [x['type'] for x in check_completion(d)['issues']])

    def removed(self, approval='Jack approved 2026-12-17, Drive trash'):
        d = manifest()
        d['after']['items'] = [x for x in d['after']['items'] if x['id'] != 'source']
        d['approved_removals'] = [{'id': 'source', 'path': 'source.png', 'reason': 'Thumbs.db junk', 'approval': approval}]
        return d

    def test_missing_original_still_fails_without_approval(self):
        d = self.removed(); del d['approved_removals']
        self.assertIn('missing_original', [x['type'] for x in check_completion(d)['issues']])

    def test_approved_removal_is_allowed(self):
        d = self.removed()
        result = check_completion(d)
        self.assertTrue(result['passed'], result['issues'])
        self.assertEqual(result['approved_removals'], 1)

    def test_approved_removal_needs_reason_and_approval(self):
        for approval in ('', '   '):
            with self.subTest(approval=approval):
                d = self.removed(approval=approval)
                types = [x['type'] for x in check_completion(d)['issues']]
                self.assertIn('invalid_approved_removal', types)
                self.assertIn('missing_original', types)
        d = self.removed(); d['approved_removals'][0]['id'] = 'not-a-file'
        self.assertIn('invalid_approved_removal', [x['type'] for x in check_completion(d)['issues']])

    def test_approved_item_still_present_is_flagged(self):
        d = manifest()
        d['approved_removals'] = [{'id': 'source', 'path': 'source.png', 'reason': 'junk', 'approval': 'Jack approved 2026-12-17'}]
        self.assertIn('approved_removal_still_present', [x['type'] for x in check_completion(d)['issues']])


class RegressionTests(unittest.TestCase):
    """Regressions found by Cody's independent review of e75208d."""

    def plan_issues(self, d):
        return [x['type'] for x in check_file_plan(d['plan'], d['before'])]

    def test_plan_check_uses_full_root_names(self):
        d = manifest()
        # Full Windows path = 17 + 'Shared-Drive\Venture' (21) + 1 + 209 = 248 characters.
        d['plan']['file_plan'][0]['planned_path'] = 'a' * 205 + '.png'
        self.assertIn('planned_path_too_long', self.plan_issues(d))

    def test_plan_cli_measures_full_path_from_manifest_ancestry(self):
        script = Path(__file__).resolve().parents[1] / 'scripts/check_completion.py'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); d = manifest()
            d['plan']['evidence_path'] = 'plan.json'
            d['plan']['file_plan'][0]['planned_path'] = 'a' * 205 + '.png'
            (root / 'manifest.json').write_text(json.dumps(d))
            saved = copy.deepcopy(d['plan'])
            (root / 'plan.json').write_text(json.dumps(saved))
            result = subprocess.run([sys.executable, str(script), str(root / 'manifest.json'), '--plan-only'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn('planned_path_too_long', result.stdout)

    def test_plan_without_root_ancestry_fails_closed(self):
        d = manifest(); d['before'].pop('root_ancestry')
        self.assertIn('missing_root_ancestry_for_path_check', self.plan_issues(d))

    def test_inventory_length_is_the_full_windows_path(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
        from check_inventory import check
        path = 'a' * 210 + '.png'  # 17 + len('Drive/Venture') + 1 + 214 = 245
        report = check({'complete': True, 'items': [{'id': 'a', 'path': path, 'mimeType': 'image/png', 'active': False}]}, 'Drive/Venture', 230)
        self.assertEqual(report['maximum_path_length'], 245)
        self.assertIn('path_too_long', [x['type'] for x in report['issues']])

    def test_destination_must_match_the_saved_plan(self):
        d = manifest()
        d['after']['items'][1]['path'] = 'Wrong-Folder/file.png'
        result = check_completion(d)
        self.assertIn('destination_mismatch', [x['type'] for x in result['issues']])

    def test_approved_empty_folder_removal_is_allowed(self):
        folder = {'id': 'folder', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty'}
        d = manifest(); d['before']['items'].append(folder)
        d['approved_removals'] = [{'id': 'folder', 'path': 'Empty', 'reason': 'empty folder', 'approval': 'Jack approved 2026-12-17, Drive trash'}]
        result = check_completion(d)
        self.assertTrue(result['passed'], result['issues'])
        self.assertEqual(result['approved_removals'], 1)

    def test_approved_folder_with_children_needs_fresh_empty_evidence(self):
        d = manifest()
        d['before']['items'] += [{'id': 'folder', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty'},
                                 {'id': 'sub', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty/Sub'}]
        d['approved_removals'] = [{'id': 'folder', 'path': 'Empty', 'reason': 'empty folder', 'approval': 'Jack approved 2026-12-17'}]
        self.assertIn('invalid_approved_removal', [x['type'] for x in check_completion(d)['issues']])
        d['approved_removals'][0]['empty_evidence'] = 'fresh listing on 2026-12-17 showed no children'
        self.assertIn('missing_original', [x['type'] for x in check_completion(d)['issues']])
        d['approved_removals'].append({'id': 'sub', 'path': 'Empty/Sub', 'reason': 'empty folder inside approved folder', 'approval': 'Jack approved 2026-12-17'})
        self.assertTrue(check_completion(d)['passed'])

    def test_approved_folder_still_present_is_flagged(self):
        d = manifest()
        d['before']['items'].append({'id': 'folder', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty'})
        d['after']['items'].append({'id': 'folder', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty', 'active': False})
        d['approved_removals'] = [{'id': 'folder', 'path': 'Empty', 'reason': 'empty folder', 'approval': 'Jack approved 2026-12-17'}]
        self.assertIn('approved_removal_still_present', [x['type'] for x in check_completion(d)['issues']])


    def test_approved_folder_does_not_cover_its_child_files(self):
        folder = {'id': 'folder', 'mimeType': 'application/vnd.google-apps.folder', 'path': 'Empty'}
        child = {'id': 'kid', 'mimeType': 'image/png', 'md5Checksum': 'b' * 32, 'size': '9', 'path': 'Empty/file.png'}
        d = manifest(); d['before']['items'] += [folder, child]
        d['plan']['file_plan'].append({'source_id': 'kid', 'planned_path': 'Empty/file.png', 'purpose': 'old copy', 'classification_reason': 'duplicate', 'inspection_method': 'image viewer', 'inspection_evidence': 'private/kid.json'})
        d['file_evidence'].append({'source_id': 'kid', 'inspected': True, 'inspection_method': 'image viewer', 'inspection_evidence': 'private/kid.json',
                                   'purpose': 'old copy', 'planned_path': 'Empty/file.png', 'classification_reason': 'duplicate', 'active_id': 'kid', 'match_method': 'binary', 'match_evidence': 'private/hash.json'})
        d['approved_removals'] = [{'id': 'folder', 'path': 'Empty', 'reason': 'empty folder', 'approval': 'Jack approved 2026-12-17', 'empty_evidence': 'fresh listing showed no children'}]
        result = check_completion(d)
        self.assertIn('kid', [x.get('id') for x in result['issues'] if x['type'] == 'missing_original'])
        d['approved_removals'].append({'id': 'kid', 'path': 'Empty/file.png', 'reason': 'identical duplicate, trash', 'approval': 'Jack approved 2026-12-17'})
        self.assertTrue(check_completion(d)['passed'], check_completion(d)['issues'])
