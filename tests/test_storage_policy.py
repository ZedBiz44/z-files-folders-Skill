import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('policy', Path(__file__).parents[1] / 'scripts/storage_policy.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

NO = dict(continue_=None)


def answers(**yes):
    base = {'continue': 'no', 'reproduce': 'no', 'deliverable': 'no', 'evidence': 'no', 'reusable': 'no'}
    base.update(yes)
    return base


class StoragePolicyTests(unittest.TestCase):
    def folder(self, role, **kwargs):
        return module.decide(role, **kwargs)['folder']

    def test_inspection_never_reaches_drive(self):
        self.assertEqual(self.folder('inspection'), module.WORKSPACE)
        self.assertEqual(self.folder('preview'), module.WORKSPACE)

    def test_useful_inspection_evidence_goes_to_records(self):
        self.assertEqual(self.folder('inspection', ongoing_value=True), 'Assignment-Records')

    def test_reusable_voice_goes_to_shared_assets(self):
        self.assertEqual(self.folder('voice'), 'Shared-Assets')

    def test_voice_test_kept_or_discarded(self):
        self.assertEqual(self.folder('voice-test'), module.WORKSPACE)
        self.assertEqual(self.folder('voice-test', keep=True), 'Working-Files/Audio')

    def test_graphics_split_by_use(self):
        self.assertEqual(self.folder('graphic-standalone'), 'Z1GC assignment')
        self.assertEqual(self.folder('graphic-video-component'), 'Z1VC assignment')

    def test_web_version_follows_approval_not_name_or_size(self):
        self.assertEqual(self.folder('deliverable', approved=False), 'Review-Files')
        self.assertEqual(self.folder('deliverable', approved=True), 'Approved-Files')

    def test_master_follows_approval(self):
        self.assertEqual(self.folder('deliverable'), 'Review-Files')

    def test_source_and_records(self):
        self.assertEqual(self.folder('source'), 'Source-Files')
        self.assertEqual(self.folder('record'), 'Assignment-Records')

    def test_unknown_role_rejected(self):
        with self.assertRaises(ValueError):
            module.decide('junk')

    def test_save_check_needs_all_answers(self):
        with self.assertRaises(ValueError):
            module.deserves_storage(**{'continue': 'yes'})

    def test_nothing_useful_stays_in_workspace(self):
        self.assertFalse(module.deserves_storage(**answers()))

    def test_one_yes_is_enough(self):
        self.assertTrue(module.deserves_storage(**answers(reusable='yes')))

    def test_cli_save_check(self):
        import subprocess, sys
        script = str(Path(__file__).parents[1] / 'scripts/storage_policy.py')
        out = subprocess.run([sys.executable, script, '--save-check', 'continue=no', 'reproduce=no', 'deliverable=no',
                              'evidence=no', 'reusable=no'], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0)
        self.assertIn('"save": false', out.stdout)


if __name__ == '__main__':
    unittest.main()
