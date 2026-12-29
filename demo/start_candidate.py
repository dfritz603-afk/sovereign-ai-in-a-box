"""Start the isolated Qwen candidate by full verified image ID, never a tag."""
from pathlib import Path
import re
import sys
from start import main
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'benchmark'))
from accept_candidate import validate_image, QWEN

if __name__ == '__main__':
    if len(sys.argv) != 2 or not re.fullmatch('[0-9a-f]{64}', sys.argv[1]):
        sys.exit('Usage: python3 demo/start_candidate.py FULL_IMAGE_ID')
    image = sys.argv[1]
    try:
        print('Verifying offline model checksum...', flush=True)
        main(image, 'sai-rc-' + image[:16], QWEN, validate_running=validate_image)
    except KeyboardInterrupt:
        print('Closed. Uploaded files remain in the candidate container.')
    except Exception as exc:
        sys.exit(f'Candidate failed: {exc}')
