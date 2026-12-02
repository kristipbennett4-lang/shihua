"""Read the competition's public GitHub Discussions Atom feeds."""
import fcntl
import gzip
import io
import json
import os
import re
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener


CATALOG = Path(__file__).with_name('public_sources.json')
CACHE = Path(os.environ.get('XDG_CACHE_HOME', Path.home() / '.cache')) / 'shihua' / 'public-feeds'
MAX_BYTES = 2 * 1024 * 1024
FRESH_SECONDS = 180
STALE_SECONDS = 7 * 86400
_memory = {}


class PublicReadError(RuntimeError):
    pass


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _excerpt(markup):
    parser = _PlainText()
    parser.feed(markup or '')
    text = ' '.join(' '.join(parser.parts).split())
    text = re.sub(r'https?://\S+|\b[^\s@]+@[^\s@]+\.[^\s@]+|(?<!\w)@[\w-]+', '', text)
    return ' '.join(text.split())[:650].strip()


def _utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec='seconds')


def _github(source, raw):
    root = ET.fromstring(raw)
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    prefix = re.escape(source['url']) + r'/([0-9]+)'
    events = []
    for entry in root.findall('a:entry', ns):
        link = entry.find("a:link[@rel='alternate']", ns)
        if link is None:
            link = entry.find('a:link', ns)
        url = link.get('href', '') if link is not None else ''
        match = re.fullmatch(prefix, url, re.IGNORECASE)
        title = (entry.findtext('a:title', '', ns) or '').strip()
        if match and title:
            events.append({'id': source['id'] + ':' + match[1], 'title': title[:350],
                           'url': url, 'time': entry.findtext('a:published', '', ns),
                           'text': _excerpt(entry.findtext('a:content', '', ns)) or title[:350]})
    return events


def _fetch(source):
    request = Request(source['feed_url'], headers={'User-Agent': 'Shihua-Competition/1.0 (public feed reader)',
                      'Accept': 'application/atom+xml', 'Accept-Encoding': 'identity'})
    with build_opener(_NoRedirect()).open(request, timeout=10) as response:
        raw = response.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise PublicReadError('公开来源响应过大')
    if raw.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as compressed:
            raw = compressed.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise PublicReadError('公开来源响应过大')
    return _github(source, raw)


def _save(path, data):
    fd, name = tempfile.mkstemp(dir=CACHE)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            json.dump(data, out, ensure_ascii=False)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _result(source_id, cache, cached):
    events = cache.get('events', [])
    if not events or time.time() - cache.get('fetched', 0) > STALE_SECONDS:
        raise PublicReadError('公开来源暂不可读，且没有七天内的既有条目')
    recent = _memory.get(source_id)
    if recent and recent[0] == cache['fetched'] and time.time() - recent[0] < FRESH_SECONDS:
        rows = [dict(row) for row in recent[1]]
        scope = 'excerpt'
    else:
        rows = [{**row, 'text': row['title']} for row in events]
        scope = 'title'
    return {'events': rows, 'fetched_at': _utc(cache['fetched']), 'cached': cached, 'text_scope': scope}


def read_source(source):
    """Return genuine public entries, their retrieval time and cache status.

    A fresh network read includes a short text excerpt in memory. Across
    restarts the disk fallback contains only the title, link, time and post ID.
    """
    catalog = json.loads(CATALOG.read_text(encoding='utf-8'))
    allowed = {item['id']: item for track in catalog['tracks'] for item in track['sources']}
    source_id = source.get('id')
    configured = allowed.get(source_id)
    if not configured or source.get('feed_url') != configured['feed_url']:
        raise PublicReadError('来源未列入比赛版公开入口')
    CACHE.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = CACHE / (source_id + '.json')
    with (CACHE / (source_id + '.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            cache = json.loads(path.read_text(encoding='utf-8'))
        except (FileNotFoundError, ValueError):
            cache = {}
        now = time.time()
        if now < cache.get('next_read', 0):
            return _result(source_id, cache, True)
        try:
            rows = _fetch(configured)
            if not rows:
                raise PublicReadError('公开来源本次没有可验证的主题链接')
        except (OSError, ValueError, ET.ParseError, PublicReadError) as exc:
            wait = FRESH_SECONDS
            if isinstance(exc, HTTPError):
                retry = exc.headers.get('Retry-After', '')
                if retry.isdigit():
                    wait = max(wait, int(retry))
            cache['next_read'] = now + wait
            _save(path, cache)
            return _result(source_id, cache, True)
        fetched = time.time()
        cache = {'fetched': fetched, 'next_read': fetched + FRESH_SECONDS,
                 'events': [{k: v for k, v in row.items() if k != 'text'} for row in rows]}
        _save(path, cache)
        _memory[source_id] = (fetched, rows)
        return _result(source_id, cache, False)
