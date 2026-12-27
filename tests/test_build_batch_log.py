import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / 'scripts'))

spec = importlib.util.spec_from_file_location('builder', Path(__file__).parents[1] / 'scripts/build_batch_log.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def file_row(fid, path, md5='a' * 32, size=100, name=None):
    return dict(id=fid, path=path, mimeType='video/mp4', active=True, md5Checksum=md5, size=size, name=name or path.rsplit('/', 1)[-1])


PLAN = {'recorded_at': '2026-12-17T12:00:00-07:00', 'target_tree': ['Review-Files'], 'file_plan': [
    dict(source_id='a', planned_path='Review-Files/ep05.mp4', purpose='episode under review', classification_reason='waiting for approval',
         inspection_method='frames', inspection_evidence='viewed 3 frames'),
    dict(source_id='b', planned_path='Working-Files/Audio/voice-test.m4a', purpose='voice test', classification_reason='worth keeping',
         inspection_method='audio', inspection_evidence='listened'),
    dict(source_id='c', planned_path='HOLD', purpose='unclear owner', classification_reason='unknown', inspection_method='text', inspection_evidence='read')]}
BEFORE = {'complete': True, 'items': [file_row('a', 'ep05.mp4'), file_row('b', 'voice-test.m4a', md5='b' * 32), file_row('c', 'x.png', md5='c' * 32)]}
AFTER = {'complete': True, 'items': [file_row('a', 'Review-Files/ep05.mp4'), file_row('b', 'Working-Files/Audio/voice-test.m4a', md5='b' * 32)]}
OTHER = {'complete': True, 'items': [file_row('z', 'Mini-Episode-Vids/ep05-final.mp4')]}


class BatchLogTests(unittest.TestCase):
    def test_outputs_and_flags(self):
        rows, report, manifest = module.build(PLAN, AFTER, BEFORE, {'mini': OTHER}, 'Paradise-Fishing')
        self.assertEqual(len(rows), 3)
        self.assertEqual(report['verified'], 2)
        self.assertEqual(len(report['errors']), 0)
        self.assertEqual(len(report['outstanding_decisions']), 1)  # 'c' is on HOLD
        self.assertEqual(len(report['duplicate_groups']), 1)  # ep05 also lives in Mini-Episode-Vids
        with tempfile.TemporaryDirectory() as tmp:
            module.write(rows, report, manifest, Path(tmp))
            log = list(csv.DictReader(open(Path(tmp) / 'batch-log.csv')))
            self.assertEqual(len(log), 3)
            self.assertEqual(log[0]['verification_result'], 'checksum and size match')
            self.assertIn('Mini-Episode-Vids/ep05-final.mp4', (Path(tmp) / 'report.md').read_text())
            self.assertEqual(len(json.loads((Path(tmp) / 'completion-manifest.draft.json').read_text())['file_evidence']), 3)

    def test_checksum_mismatch_is_an_error(self):
        after = {'complete': True, 'items': [file_row('a', 'Review-Files/ep05.mp4', md5='f' * 32)]}
        _, report, _ = module.build({'file_plan': PLAN['file_plan'][:1]}, after, BEFORE)
        self.assertTrue(report['errors'])

    def test_no_duplicates_when_only_one_copy(self):
        _, report, _ = module.build({'file_plan': PLAN['file_plan'][:2]}, AFTER, BEFORE)
        self.assertEqual(report['duplicate_groups'], [])


if __name__ == '__main__':
    unittest.main()


class EmptyFolderTests(unittest.TestCase):
    def test_empty_folders_are_reported_not_removed(self):
        folder = {'id': 'f', 'path': '', 'mimeType': 'application/vnd.google-apps.folder'}
        after = dict(AFTER)
        after['items'] = AFTER['items'] + [dict(folder, id='f1', path='Review-Files'), dict(folder, id='f2', path='Empty'), dict(folder, id='f3', path='Working-Files')]
        rows, report, manifest = module.build(PLAN, after, BEFORE)
        self.assertEqual(report['empty_folders'], ['Empty'])
        with tempfile.TemporaryDirectory() as tmp:
            module.write(rows, report, manifest, Path(tmp))
            text = (Path(tmp) / 'report.md').read_text()
        self.assertIn('Empty folders to report for cleanup', text)
        self.assertIn('- Empty', text)
