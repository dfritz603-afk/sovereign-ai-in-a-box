import tempfile
from pathlib import Path
from unittest import TestCase, mock
import run


class Portable(TestCase):
    @mock.patch('run.platform.machine', return_value='arm64')
    def test_m_series(self, machine):
        self.assertEqual(run.check_host('arm64', 8<<30, 4), 'arm64')
        with self.assertRaises(RuntimeError):
            run.check_host('amd64', 8<<30, 4)

    def test_defaults_insufficient(self):
        for memory, cpus in [(2<<30,4),(8<<30,1)]:
            with self.assertRaises(RuntimeError):
                run.check_host('arm64', memory, cpus)

    @mock.patch('run.subprocess.run')
    def test_reject_bad_download(self, cmd):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'model'
            f.write_bytes(b'old')
            cmd.side_effect = lambda args, **kw: Path(args[-2]).write_bytes(b'bad')
            with self.assertRaisesRegex(RuntimeError, 'Checksum'):
                run.fetch(f, 'https://example.invalid', '0'*64)
            self.assertEqual(f.read_bytes(), b'old')

    @mock.patch('run.subprocess.run')
    def test_cached(self, cmd):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'model'
            f.write_bytes(b'example')
            run.fetch(f, '', run.digest(f))
            cmd.assert_not_called()
