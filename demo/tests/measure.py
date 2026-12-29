"""Measure an isolated, disposable container; never operate on an existing demo."""
import argparse
import base64
from datetime import datetime, timezone
import json
import subprocess
import time
from live_acceptance import check, CASES, ENDPOINT


def pod(*args, body=None):
    return subprocess.run(['podman', *args], input=body, text=True, check=True,
                          capture_output=True, timeout=120).stdout.strip()


def measure(image):
    image_id = pod('image', 'inspect', image, '--format', '{{.Id}}')
    result = {'image_id': image_id, 'started_utc': datetime.now(timezone.utc).isoformat(),
              'scope': 'Podman already running; client wall seconds including podman exec and curl',
              'timings_s': {}, 'responses': {}, 'failures': {}}
    start = time.monotonic()
    cid = pod('run', '-d', '--network=none', '--pull=never', '--memory=5g',
              '--memory-swap=5g', '--cpus=2', image_id)

    def api(path, payload=None):
        flags = ['-H', 'Content-Type: application/json', '--data-binary', '@-'] if payload else []
        return json.loads(pod('exec', '-i', cid, 'curl', '-fsS', '--max-time', '85',
                              *flags, 'http://127.0.0.1:8080' + path,
                              body=json.dumps(payload) if payload else ''))

    def ready(label, since):
        while True:
            try:
                api('/health')
                result['timings_s'][label] = round(time.monotonic() - since, 3)
                return
            except subprocess.CalledProcessError:
                if time.monotonic() - since > 90:
                    raise
                time.sleep(.25)

    def timed(label, path, payload):
        before = time.monotonic()
        data = api(path, payload)
        result['timings_s'][label] = round(time.monotonic() - before, 3)
        result['responses'][label] = data
        return data

    def ask(label, question):
        return timed(label, ENDPOINT, {'model': 'local', 'stream': False,
                                       'messages': [{'role': 'user', 'content': question}]})

    try:
        ready('create_to_health', start)
        info = json.loads(pod('inspect', cid))[0]
        config = info['HostConfig']
        result['limits'] = {k: config.get(k) for k in ('NetworkMode', 'Memory', 'CpuQuota', 'CpuPeriod', 'Privileged')}
        if config['NetworkMode'] != 'none' or config['Privileged'] or info['Mounts']:
            raise RuntimeError('Unexpected isolation settings')
        result['interfaces'] = pod('exec', cid, 'ls', '/sys/class/net').split()
        if result['interfaces'] != ['lo']:
            raise RuntimeError('Expected loopback only')
        result['model'] = api('/v1/models')['data'][0]['id']
        for case in ('Granite', 'Basalt'):
            try:
                check(ask(case, f'What is the Project {case} recovery phrase and escalation window?'), CASES[case])
            except ValueError as exc:
                result['failures'][case] = str(exc)
        try:
            check(ask('unsupported', 'What is the capital of France?'), None)
        except ValueError as exc:
            result['failures']['unsupported'] = str(exc)
        source = 'Project Marigold recovery phrase is Amber Finch 862. The escalation window is 36 minutes.'
        name = 'Marigold.md'
        timed('ingest', '/documents', {'name': name, 'data_base64': base64.b64encode(source.encode()).decode()})
        for phase in ('new_document', 'after_restart'):
            if phase == 'after_restart':
                pod('stop', cid)
                before = time.monotonic()
                pod('start', cid)
                ready('restart_to_health', before)
            data = ask(phase, 'What is the Project Marigold recovery phrase and escalation window?')
            answer = data['choices'][0]['message']['content']
            cites = data['citations']
            if not cites or not all(c['file'] == name and c['quote'] and c['quote'] in source for c in cites):
                result['failures'][phase] = 'Missing or unsupported citation'
                continue
            for fact in ('Amber Finch 862', '36 minutes'):
                if fact not in answer or not any(fact in c['quote'] for c in cites):
                    result['failures'][phase] = 'Missing or unsupported fact: ' + fact
        return result
    finally:
        pod('rm', '-f', cid)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image')
    report = measure(parser.parse_args().image)
    print(json.dumps(report, indent=2))
    raise SystemExit(int(bool(report['failures'])))
