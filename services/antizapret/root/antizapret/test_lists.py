# Run from this directory: python3 -B -m unittest -v test_lists.py

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class BuildListTests(unittest.TestCase):
    def build(self, name, custom='', dist='', exclude=''):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / 'config'
            (config / 'custom').mkdir(parents=True)
            for file, text in ((f'custom/include-{name}-custom.txt', custom),
                               (f'custom/exclude-{name}-custom.txt', exclude), (f'include-{name}-dist.txt', dist)):
                if text is not None:
                    (config / file).write_bytes(text.encode())
            return subprocess.run([str(ROOT / 'scripts/build-list.sh'), name], cwd=directory,
                                  capture_output=True, text=True, timeout=10)

    def assertList(self, result, expected):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, ''.join(line + '\n' for line in expected))

    def test_networks_are_canonical(self):
        # A bare address is the README example; BIRD and OpenVPN also reject host bits.
        result = self.build('ips', custom='192.0.2.10\r\n198.51.100.7/24 # office\n\n', dist='192.0.2.10/32\n17.0.0.0/8\n')
        self.assertList(result, ['17.0.0.0/8', '192.0.2.10/32', '198.51.100.0/24'])

    def test_invalid_networks_are_reported_and_skipped(self):
        invalid = ['example.com', '2001:db8::/32', '192.0.2.0/33', '192.0.2.256', '192.0.2', '192.0.2.0/24/8', '192.0.2.0/']
        result = self.build('ips-world', custom='\n'.join(invalid), dist='91.108.4.0/22\n')
        self.assertList(result, ['91.108.4.0/22'])
        for entry in invalid:
            self.assertIn('Ignoring invalid IPv4 network: ' + entry + '\n', result.stderr)

    def test_blank_lines_comments_and_crlf_in_exclusions(self):
        # An empty grep pattern used to match, and remove, the whole list.
        result = self.build('ips-world', dist='17.0.0.0/8\n91.108.4.0/22\n192.0.2.10\n',
                            exclude='# Apple\r\n^17\\.0\\.0\\.0/8$\r\n\r\n^192\\.0\\.2\\.10$ # README example\n\n')
        self.assertList(result, ['91.108.4.0/22'])

    def test_no_entries_left_is_an_empty_list(self):
        for name in ('ips', 'asn'):
            with self.subTest(name=name):
                # A blank line would become an invalid route in ocserv and BIRD.
                self.assertList(self.build(name, dist='\n'), [])
        self.assertList(self.build('ips', dist='17.0.0.0/8\n', exclude='.*\n'), [])

    def test_broken_exclusion_is_reported_and_skipped(self):
        # grep rejects all patterns because of one, which used to clear the list.
        result = self.build('ips', dist='17.0.0.0/8\n91.108.4.0/22\n', exclude='(17\n^91\\.\n[a\n')
        self.assertList(result, ['17.0.0.0/8'])
        for pattern in ('(17', '[a'):
            self.assertIn(f'Ignoring invalid pattern in exclude-ips-custom.txt: {pattern}\n', result.stderr)

    def test_missing_files_are_empty(self):
        self.assertList(self.build('ips', custom='192.0.2.0/24\n', dist=None, exclude=None), ['192.0.2.0/24'])
        self.assertList(self.build('asn', custom=None, dist='OVH\n'), ['OVH'])

    def test_asn_rules_keep_text_and_ignore_case(self):
        result = self.build('asn-world', custom='as13335\nTelegram Messenger, Inc. # name\n', dist='AS13335\nAS15169\nOVH\n',
                            exclude='\nas15169\n')
        self.assertList(result, ['AS13335', 'OVH', 'Telegram Messenger, Inc.'])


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
