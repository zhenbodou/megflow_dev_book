"""Ensure reading inventories cannot automatically turn into claims of mastery."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('source_study', Path(__file__).with_name('source_study.py'))
study = importlib.util.module_from_spec(spec); spec.loader.exec_module(study)


class SourceStudyTests(unittest.TestCase):
    def setUp(self):
        self.inventory = {'files': [{'repo': 'megflow', 'path': 'src/example.rs', 'sha256': 'new'}]}

    def test_inventory_alone_has_no_completion_credit(self):
        errors, counts = study.assess(self.inventory, {}, Path('/tmp'))
        self.assertFalse(errors)
        self.assertEqual(counts, {'unrecorded': 1})

    def test_verified_without_patch_and_validation_fails(self):
        entry = {'state': 'verified', 'sha256': 'new'}
        errors, _ = study.assess(self.inventory, {'megflow::src/example.rs': entry}, Path('/tmp'))
        self.assertTrue(any('no patch' in e for e in errors))
        self.assertTrue(any('no validation' in e for e in errors))

    def test_changed_source_invalidates_old_record(self):
        errors, _ = study.assess(self.inventory, {'megflow::src/example.rs': {'state': 'unread', 'sha256': 'old'}}, Path('/tmp'))
        self.assertTrue(any('source changed' in e for e in errors))

    def test_note_path_is_required_even_when_fields_exist(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry = {'state': 'traced', 'sha256': 'new', 'explanation': 'why', 'call_chain': 'where', 'invariants': ['boundary'], 'note': 'missing.md'}
            errors, _ = study.assess(self.inventory, {'megflow::src/example.rs': entry}, Path(tmp))
            self.assertTrue(any('missing learner note' in e for e in errors))


if __name__ == '__main__': unittest.main()
