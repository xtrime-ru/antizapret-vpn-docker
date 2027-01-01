# Run from this directory: python3 -B -m unittest -v test_lists.py

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class IPListTests(unittest.TestCase):
    def test_exclude_before_adding_prefix_and_preserve_lists_on_error(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            for sub in ('config/custom', 'temp', 'result'):
                (base / sub).mkdir(parents=True)
            shutil.copy(ROOT / 'parse.sh', base)
            shutil.copytree(ROOT / 'scripts', base / 'scripts')
            (base / 'scripts/publish-state.sh').write_text('#!/bin/sh\n')
            for name in ('ips', 'ips-world', 'asn', 'asn-world'):
                (base / f'config/custom/exclude-{name}-custom.txt').touch()
                (base / f'config/custom/include-{name}-custom.txt').touch()
                (base / f'config/include-{name}-dist.txt').touch()
            (base / 'config/custom/include-ips-custom.txt').write_text('192.0.2.1\n192.0.2.2\n192.0.2.0/24\n')
            exclude = base / 'config/custom/exclude-ips-custom.txt'
            exclude.write_bytes(b'\r\n# comment\n^192\\.0\\.2\\.1$\r\n')
            def generate():
                return subprocess.run(['bash', 'parse.sh'], cwd=base, capture_output=True, text=True)
            result = generate()
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = '192.0.2.0/24\n192.0.2.2/32\n'
            self.assertEqual((base / 'result/ips.txt').read_text(), expected)
            self.assertEqual((base / 'result/ips-world.txt').read_text(), '')
            exclude.write_text('(\n')
            self.assertNotEqual(generate().returncode, 0)
            self.assertEqual((base / 'result/ips.txt').read_text(), expected)


if __name__ == '__main__':
    unittest.main()
