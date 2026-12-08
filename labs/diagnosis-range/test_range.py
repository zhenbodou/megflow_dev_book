import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('diagnosis_range', Path(__file__).with_name('range.py'))
lab = importlib.util.module_from_spec(spec); spec.loader.exec_module(lab)


class DiagnosisTests(unittest.TestCase):
    def test_each_mutation_has_observable_failure_and_reference_repairs_it(self):
        for index in range(13):
            with self.subTest(index=index):
                label, data, reference, _ = lab.make_case(index)
                actual = lab.execute(data); expected = lab.execute(reference)
                self.assertNotEqual((actual['exit'], actual['events'], actual['dumps']),
                                    (expected['exit'], expected['events'], expected['dumps']), label)
                self.assertEqual(expected['exit'], 0)
                self.assertEqual(len(expected['events']), 2)

    def test_normal_zero_is_not_runtime_failure(self):
        _, data, _, _ = lab.make_case(13)
        result = lab.execute(data)
        self.assertEqual(result['exit'], 0)
        self.assertEqual(result['events'], [])
        self.assertEqual(len(result['dumps']), 2)

    def test_compound_is_not_repaired_by_one_fix(self):
        _, data, reference, _ = lab.make_case(12)
        data['output'] = copy.deepcopy(reference['output'])
        self.assertNotEqual(lab.execute(data)['events'], lab.execute(reference)['events'])

    def test_session_reproducible_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            one, two = Path(tmp) / 'one', Path(tmp) / 'two'
            lab.create_session(one, 37); lab.create_session(two, 37)
            self.assertEqual((one/'session.json').read_bytes(), (two/'session.json').read_bytes())
            self.assertEqual(len(json.loads((one/'session.json').read_text())), 15)
            with self.assertRaises(FileExistsError): lab.create_session(one, 38)


if __name__ == '__main__': unittest.main()
