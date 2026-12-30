"""Local corpus publication and guest telemetry."""
import base64
import io
import os
import platform
import socket
import stat
import tempfile
from pathlib import Path

MAX_BYTES = 5 * 1024**2
MAX_BODY = 4 * ((MAX_BYTES + 2) // 3) + 4096
SUFFIXES = {'.md', '.txt', '.pdf'}
BUNDLED = ('GR-2026-042.md', 'BS-2026-019.md')
RESERVED = frozenset(name.casefold() for name in BUNDLED)


def _validate_name(name):
    if (not isinstance(name, str)
            or name != name.strip() or not name.isprintable()
            or any(c in name for c in '/\\:') or len(name.encode()) > 255
            or Path(name).suffix.lower() not in SUFFIXES):
        raise ValueError


def _validate_content(name, data):
    if name.lower().endswith('.pdf'):
        if not data.startswith(b'%PDF-'):
            raise ValueError
        from pypdf import PdfReader
        try:
            readable = False
            for page in PdfReader(io.BytesIO(data)).pages:
                if (page.extract_text() or '').strip():
                    readable = True
        except Exception as exc:
            raise ValueError from exc
    else:
        readable = b'\x00' not in data and data.decode('utf-8-sig').strip()
    if not readable:
        raise ValueError


def _document(root, name):
    _validate_name(name)
    path = Path(root) / name
    try:
        if path.parent.is_symlink() or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError
        with open(path, 'rb', opener=lambda p, flags: os.open(
                p, flags | os.O_NOFOLLOW | os.O_NONBLOCK)) as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError
            data = stream.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ValueError from exc
    if len(data) > MAX_BYTES:
        raise ValueError
    _validate_content(name, data)
    return path, info, data


def preview_document(root, name):
    _, _, data = _document(root, name)
    return dict(name=name, data_base64=base64.b64encode(data).decode('ascii'))


def remove_document(root, name):
    path, info, _ = _document(root, name)
    try:
        for bundled in BUNDLED:
            if name.casefold() == bundled.casefold():
                raise ValueError
            try:
                if os.path.samestat(info, (path.parent / bundled).lstat()):
                    raise ValueError
            except FileNotFoundError:
                pass
        if not os.path.samestat(info, path.lstat()):
            raise ValueError
        path.unlink()
    except OSError as exc:
        raise ValueError from exc
    return dict(removed=name)


def publish(root, payload):
    name = payload['name']
    encoded = payload['data_base64']
    _validate_name(name)
    if name.casefold() in RESERVED:
        raise FileExistsError(name)
    if not isinstance(encoded, str):
        raise ValueError
    data = base64.b64decode(encoded, validate=True)
    if len(data) > MAX_BYTES:
        raise OverflowError
    _validate_content(name, data)
    # Retrieval ignores .part; link publishes complete bytes without replacement.
    with tempfile.NamedTemporaryFile(dir=root, suffix='.part') as tmp:
        tmp.write(data)
        tmp.flush()
        os.link(tmp.name, root / name)
    return dict(name=name, bytes=len(data))


def memory():
    def cgroup(name):
        try:
            return (Path('/sys/fs/cgroup') / name).read_text().strip()
        except OSError:
            return ''

    current, maximum = cgroup('memory.current'), cgroup('memory.max')
    total = used = None
    try:
        fields = {line.split(':')[0]: int(line.split()[1]) * 1024
                  for line in Path('/proc/meminfo').read_text().splitlines()
                  if line.startswith(('MemTotal:', 'MemAvailable:'))}
        total = fields['MemTotal']
        used = total - fields['MemAvailable']
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return dict(host_memory_total_bytes=total, host_memory_used_bytes=used,
                memory_used_bytes=int(current) if current.isdecimal() else None,
                memory_limit_bytes=int(maximum) if maximum.isdecimal() else None,
                memory_unlimited=maximum == 'max' if maximum else None)


def status(root, model):
    documents = []
    for path in sorted(root.rglob('*')):
        if path.suffix.lower() in SUFFIXES and not path.is_symlink() and path.is_file():
            try:
                item = dict(name=path.relative_to(root).as_posix(), bytes=path.stat().st_size)
                if path.parent == root and path.name.casefold() not in RESERVED:
                    item['removable'] = True
                documents.append(item)
            except FileNotFoundError:
                continue
    try:
        interfaces = sorted(name for _, name in socket.if_nameindex())
    except (AttributeError, OSError):
        interfaces = None
    ready = False
    directory = os.getenv('SCOUT_BGE_DIR')
    if directory:
        try:
            from .semantic import _load
            _load(directory)
            ready = True
        except Exception:
            pass
    removable = [item['name'] for item in documents if item.pop('removable', False)]
    return dict(documents=documents, removable=removable, model=model, os=platform.system() or None,
                network_interfaces=interfaces, semantic_ready=ready, **memory())