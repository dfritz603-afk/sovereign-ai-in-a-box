"""Local CPU adapter for the standalone Rocky build."""
from pathlib import Path
import os
import threading
import time

from llama_cpp import Llama
from sovereign.server import make_server
from sovereign.retrieval import retrieve
from sovereign.semantic import _load


class Local:
    default_model = Path(os.environ['SCOUT_LLM_MODEL_PATH']).name

    def __init__(self):
        self.lock = threading.Lock()
        self.llm = Llama(model_path=os.environ['SCOUT_LLM_MODEL_PATH'], n_ctx=4096,
                         n_threads=2, n_threads_batch=2, verbose=False)

    def complete(self, *, system, messages, timeout_seconds, **options):
        deadline = time.monotonic() + timeout_seconds
        if not self.lock.acquire(timeout=timeout_seconds):
            raise TimeoutError
        try:
            if time.monotonic() >= deadline:
                raise TimeoutError
            result = self.llm.create_chat_completion(
                messages=[dict(role='system', content=system), *messages], **options)
            if time.monotonic() >= deadline:
                raise TimeoutError
            return result['choices'][0]['message']['content']
        finally:
            self.lock.release()


if __name__ == '__main__':
    _load(os.environ['SCOUT_BGE_DIR'])
    with make_server(Path('/app/documents'), 8080, Local(), retrieve) as server:
        server.serve_forever()
