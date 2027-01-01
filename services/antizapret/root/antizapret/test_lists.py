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


class DownloadTests(unittest.TestCase):
    URLS = {'IPS_URL': 'ips', 'IPS_WORLD_URL': 'ips-world', 'ASN_URL': 'asn', 'ASN_WORLD_URL': 'asn-world'}

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / 'config').mkdir()
        (self.root / 'bin').mkdir()
        shutil.copy(ROOT / 'download.sh', self.root)
        curl = self.root / 'bin/curl'
        curl.write_text('#!/bin/bash\n'
                        '[ -f "${!#}" ] && cat "${!#}"\n')
        curl.chmod(0o755)

    def download(self, **lists):
        for name, text in lists.items():
            path = self.root / self.URLS[name]
            path.unlink(missing_ok=True) if text is None else path.write_text(text)
        environment = {**os.environ, 'PATH': f'{self.root}/bin:{os.environ["PATH"]}',
                       **{name: str(self.root / source) for name, source in self.URLS.items()}}
        return subprocess.run(['bash', str(self.root / 'download.sh')], env=environment,
                              capture_output=True, text=True, timeout=10).returncode

    def cached(self, name):
        path = self.root / f'config/include-{name}-dist.txt'
        return path.read_text() if path.exists() else None

    def test_failures_keep_cached_lists_and_do_not_stop_the_others(self):
        # The bundled asn.txt is a single newline: a valid, blank list.
        self.assertEqual(self.download(IPS_URL='17.0.0.0/8\n', IPS_WORLD_URL='91.108.4.0/22\n',
                                       ASN_URL='\n', ASN_WORLD_URL='OVH\n'), 0)
        self.assertEqual(self.cached('asn'), '')

        self.assertNotEqual(self.download(IPS_URL=None, ASN_WORLD_URL='Akamai\n'), 0)
        self.assertEqual(self.cached('ips'), '17.0.0.0/8\n')
        self.assertEqual(self.cached('asn-world'), 'Akamai\n')
        self.assertEqual(list(self.root.glob('config/*.tmp')), [])

    def test_failed_first_download_leaves_no_cached_file(self):
        self.assertNotEqual(self.download(IPS_URL=None, IPS_WORLD_URL='91.108.4.0/22\n',
                                          ASN_URL='\n', ASN_WORLD_URL='OVH\n'), 0)
        self.assertIsNone(self.cached('ips'))


if __name__ == '__main__':
    unittest.main()
