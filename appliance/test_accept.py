import io
import json
import subprocess
import sys
import unittest

if __package__:
    from . import accept
else:
    import accept

A = '309cbfe9-dc20-47d4-9570-9919d8f476b7'
B = '909cbfe9-dc20-47d4-9570-9919d8f476b7'
LO = "Interfaces: ['lo']\r\n"
OK = LO + '{"status":"ok","model":"local"}\r\n'
BANNER = 'SOVEREIGN CONSOLE | Built with Llama | '
MARK = '\r\nPrevious PASS boot: '
FACTS = 'The Project Granite recovery phrase is Copper Falcon 731 and the escalation window is 47 minutes.'


def answer(boot, quote=FACTS, text=FACTS):
    data = {'choices': [{'message': {'content': text}}],
            'citations': [{'file': 'GR-2026-042.md', 'quote': quote}]}
    return LO + json.dumps(data) + '\r\nSOVEREIGN PASS ' + boot + '\r\n'


class Acceptance(unittest.TestCase):
    def test_exact_model(self):
        model = 'Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
        self.assertTrue(accept.healthy(OK.replace('local', model), model))
        with self.assertRaisesRegex(ValueError, 'model'):
            accept.healthy(OK, model)
        with self.assertRaisesRegex(ValueError, 'model'):
            accept.validate(answer(A), A, model)
        frame = answer(A).replace('{"choices"', '{"model": "' + model + '", "choices"')
        accept.validate(frame, A, model)
        with self.assertRaisesRegex(ValueError, 'model'):
            accept.validate(frame.replace(model, model + '.other'), A, model)
        self.assertEqual(accept.boot_id(BANNER.replace('Built with Llama', 'Qwen') + A), A)

    def test_boot(self):
        self.assertEqual(accept.boot_id('kernel\r\n\x1bc' + BANNER + A + '\r\n'), A)
        self.assertEqual(accept.boot_id(BANNER + B + MARK + A, A), B)
        for bad in [BANNER + A + MARK + A, BANNER + B, BANNER + B + MARK + B,
                    BANNER + 'not-uuid' + MARK + A]:
            with self.assertRaises(ValueError):
                accept.boot_id(bad, A)

    def test_health(self):
        self.assertTrue(accept.healthy('health\r\n' + OK))
        for bad in [LO + 'Not ready or failed:', LO + '{}', LO + '{"status":"ok"}',
                    OK.replace('ok', 'loading'), LO + 'not json']:
            self.assertFalse(accept.healthy(bad))
        with self.assertRaises(ValueError):
            accept.healthy(OK.replace("'lo'", "'lo', 'eth0'"))

    def test_require_evidence(self):
        accept.validate(answer(A), A)
        for bad in [answer(B), answer(A, FACTS + ' invented'), answer(A, text='missing'),
                    answer(A).replace('GR-2026-042.md', 'wrong.md'), answer(A).replace(LO, ''),
                    answer(A).replace("'lo'", "'eth0'"), LO + 'SOVEREIGN PASS ' + A,
                    answer(A).replace('PASS', 'FAIL')]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                accept.validate(bad, A)

    def test_serial(self):
        # A pipe peer, not a guest: check command order and prompts without newlines.
        script = [(BANNER + A, 'health'), (LO + 'Not ready or failed:', 'health'),
                  (OK, 'test'), (answer(A), 'reboot'), (BANNER + B + MARK + A, 'health'),
                  (OK, 'test'), (answer(B), 'poweroff')]
        code = ('import sys\nfor reply, cmd in ' + repr(script) + ':\n'
                ' print(reply + "\\r\\nsai>", end="", flush=True)\n'
                ' print(" ", end="", flush=True)\n'
                ' if input() != cmd: sys.exit(1)\nprint("shutdown")')
        log = io.BytesIO()
        with subprocess.Popen([sys.executable, '-c', code], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as peer:
            accept.exercise(peer, log, 5, retry=0)
            self.assertEqual(peer.returncode, 0)
        self.assertIn(b'shutdown', log.getvalue())

    def test_timeout(self):
        with subprocess.Popen([sys.executable, '-c', 'input()'], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as peer:
            with self.assertRaises(TimeoutError):
                accept.exercise(peer, io.BytesIO(), 0.05)
            accept.cleanup(peer, None, None)
            self.assertIsNotNone(peer.returncode)

    def test_commands(self):
        native = accept.command('a,b.qcow2', None, 60, None)
        remote = accept.command(None, 'builder', 60, '/tmp/test.pid')
        self.assertEqual(remote[:4], ['podman', 'exec', '-i', 'builder'])
        self.assertIn('file=/sovereign.qcow2,', remote[remote.index('-drive') + 1])
        self.assertIn('a,,b.qcow2', native[native.index('-drive') + 1])
        for cmd in (native, remote):
            self.assertIn('-snapshot', cmd)
            self.assertNotIn('-no-reboot', cmd)
            for key, value in [('-nic', 'none'), ('-cpu', 'max'), ('-m', '5120'),
                               ('-accel', 'tcg'), ('-serial', 'stdio'), ('-display', 'none')]:
                self.assertEqual(cmd[cmd.index(key) + 1], value)
