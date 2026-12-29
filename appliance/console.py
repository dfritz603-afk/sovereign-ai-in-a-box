"""Serial appliance UI. No command interpreter or user-selected URLs."""
import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys

HELP = 'test | ask <question> | health | status | logs | reboot | poweroff'
SOURCE = 'GR-2026-042.md'
STATE = Path('/var/lib/sovereign-console/last-pass')


def question(cmd):
    if cmd == 'test':
        return 'What is the Project Granite recovery phrase and escalation window?'
    if cmd.startswith('ask ') and 4 < len(cmd) <= 516:
        return cmd[4:]


def supported(data, source):
    answer = data['choices'][0]['message']['content']
    cites = data['citations']
    return bool(cites) and all(
        c['file'] == SOURCE and c['quote'].strip() and
        ' '.join(c['quote'].split()) in ' '.join(source.split()) for c in cites
    ) and all(f in answer and any(f in c['quote'] for c in cites)
              for f in ('Copper Falcon 731', '47 minutes'))


def api(cmd):
    q = question(cmd)
    conn = http.client.HTTPConnection('127.0.0.1', 8080, timeout=1600 if q else 10)
    try:
        if q:
            payload = {'model':'local', 'messages':[{'role':'user', 'content':q}]}
            conn.request('POST', '/v1/chat/completions', json.dumps(payload),
                         {'Content-Type':'application/json'})
        else:
            conn.request('GET', '/' + cmd)
        res = conn.getresponse()
        if res.status != 200:
            raise ValueError('HTTP %d' % res.status)
        return json.loads(res.read(262144))
    finally:
        conn.close()


def main():
    boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    print('SOVEREIGN CONSOLE | Built with Llama |', boot)
    if STATE.exists():
        print('Previous PASS boot:', STATE.read_text().strip())
    print(HELP)
    while True:
        print('sai> ', end='', flush=True)
        raw = sys.stdin.readline(520)
        if not raw:
            return
        if not raw.endswith('\n'):
            while raw and not raw.endswith('\n'):
                raw = sys.stdin.readline(520)
            print('Input too long')
            continue
        cmd = raw.strip()
        try:
            if cmd in ('reboot', 'poweroff'):
                subprocess.run(['/usr/bin/systemctl', cmd], check=True, timeout=15)
                return
            if cmd == 'logs':
                log = subprocess.check_output(['/usr/bin/journalctl','--no-pager','-b','-u','sovereign.service','-n','12'], timeout=10)
                print(repr(log[:4096]))
            elif question(cmd) or cmd in ('health', 'status'):
                interfaces = [name for _, name in socket.if_nameindex()]
                print('Interfaces:', interfaces)
                if question(cmd):
                    print('Running local inference; software emulation may take several minutes.', flush=True)
                data = api(cmd)
                print(json.dumps(data)[:16384])
                if cmd == 'test':
                    source = (Path('/opt/sovereign/app/documents') / SOURCE).read_text()
                    if interfaces == ['lo'] and supported(data, source):
                        STATE.write_text(boot + '\n')
                        print('SOVEREIGN PASS', boot)
                    else:
                        print('SOVEREIGN FAIL')
            else:
                print(HELP)
        except Exception as exc:
            print('Not ready or failed:', ascii(exc), 'Try health or logs.')


if __name__ == '__main__':
    main()
