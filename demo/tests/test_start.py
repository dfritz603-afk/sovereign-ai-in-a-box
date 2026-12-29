"""Offline unit checks for release identity and answer readiness."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import start


class ReleaseTests(unittest.TestCase):
    @patch('start.subprocess.run')
    @patch('start.ThreadingHTTPServer')
    @patch('start.pod')
    def test_bad_resumed_model_never_serves(self, pod, server, run):
        run.return_value.returncode = 0
        for already_running in (False, True):
            container = {'Id': 'candidate-id', 'Image': start.IMAGE, 'HostConfig': {
                'NetworkMode': 'none', 'Privileged': False}, 'Mounts': [],
                'State': {'Running': already_running}}
            pod.side_effect = [start.IMAGE, json.dumps([container]), '', '']
            with patch('start.threading.Thread') as thread, patch('start.request') as request:
                def reject(cid, running):
                    self.assertEqual(cid, 'candidate-id')
                    self.assertTrue(running)
                    raise SystemExit('checksum mismatch')
                with self.assertRaisesRegex(SystemExit, 'checksum mismatch'):
                    start.main(validate_running=reject)
                thread.assert_not_called()
                request.assert_not_called()
                self.assertEqual([c.args[0] for c in pod.call_args_list[2:]],
                                 [] if already_running else ['start', 'stop'])
            pod.reset_mock()

    def test_real_response_and_negative_controls(self):
        report = json.loads((Path(__file__).resolve().parents[2] / 'evidence/v1.2.1.json').read_text())
        self.assertEqual(start.IMAGE, report['image_id'])
        self.assertTrue(start.valid(report['responses']['Basalt']))
        for name in ('Granite', 'unsupported', 'new_document'):
            self.assertFalse(start.valid(report['responses'][name]))
        bad = report['responses']['Basalt']
        bad['citations'][0]['quote'] += ' unsupported'
        self.assertFalse(start.valid(bad))

    @patch('start.subprocess.run')
    @patch('start.ThreadingHTTPServer')
    @patch('start.pod')
    def test_refuse_stale_or_exposed_container(self, pod, server, run):
        run.return_value.returncode = 0
        for image, network, privileged, mounts in [(start.IMAGE, 'bridge', False, []), ('wrong', 'none', False, []),
                                                   (start.IMAGE, 'none', True, []), (start.IMAGE, 'none', False, ['data'])]:
            pod.side_effect = [start.IMAGE, json.dumps([{'Image': image, 'HostConfig': {
                'NetworkMode': network, 'Privileged': privileged}, 'Mounts': mounts}])]
            with self.assertRaisesRegex(RuntimeError, 'refusing'):
                start.main()
            self.assertEqual(pod.call_count, 2)
            pod.reset_mock()
