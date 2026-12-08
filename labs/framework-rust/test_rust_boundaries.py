import shutil
import subprocess
from pathlib import Path
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


@unittest.skipUnless(shutil.which('rustc'), 'rustc unavailable; not validated')
class RustBoundaryTests(unittest.TestCase):
    def compile(self, name):
        with tempfile.TemporaryDirectory() as tmp:
            return subprocess.run(['rustc', '--edition=2021', str(HERE / name), '-o', str(Path(tmp) / 'example')], capture_output=True, text=True)

    def test_guard_released_before_await(self):
        result = self.compile('send_good.rs')
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_guard_crossing_await_rejects_send_bound(self):
        result = self.compile('send_bad.rs')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('MutexGuard', result.stderr)
        self.assertIn('Send', result.stderr)


if __name__ == '__main__': unittest.main()
