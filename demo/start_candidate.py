"""Start the isolated Qwen candidate by full verified image ID, never a tag."""
import argparse
from pathlib import Path
import re
import sys
import start
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmark'))
from accept_candidate import validate_image, QWEN

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', help='Full verified image ID')
    parser.add_argument('--port', type=int, default=18082, help='Host loopback port')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535 or not re.fullmatch('[0-9a-f]{64}', args.image):
        parser.error('Expected a full image ID and an unprivileged TCP port')
    image = args.image
    start.ADDR = ('127.0.0.1', args.port)
    try:
        print('Verifying offline model checksum...', flush=True)
        start.main(image, 'sai-rc-' + image[:16], QWEN, validate_running=validate_image)
    except KeyboardInterrupt:
        print('Closed. Uploaded files remain in the candidate container.')
    except Exception as exc:
        sys.exit(f'Candidate failed: {exc}')
