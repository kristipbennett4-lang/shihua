"""Preview genuine discussion entries from the public Shihua catalog."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import public_reader


def main():
    catalog = json.loads(public_reader.CATALOG.read_text(encoding='utf-8'))
    sources = {
        source['id']: (track['name'], source)
        for track in catalog['tracks']
        for source in track['sources']
    }
    parser = argparse.ArgumentParser(description='拾话公开讨论源预览')
    parser.add_argument('source', nargs='?', choices=sources)
    parser.add_argument('--list', action='store_true', help='离线查看公开来源目录')
    parser.add_argument('--limit', type=int, default=3, metavar='数量', help='显示 1–25 条主题，默认 3 条')
    args = parser.parse_args()

    if args.list:
        for source_id, (track, source) in sources.items():
            print(f"{source_id}  {track} · {source['name']}\n  {source['url']}")
        return 0
    if args.source is None:
        parser.error('请选择一个来源，或使用 --list 查看目录')
    if not 1 <= args.limit <= 25:
        parser.error('--limit 须为 1 到 25 的整数')

    track, source = sources[args.source]
    try:
        with TemporaryDirectory(prefix='shihua-preview-') as cache:
            public_reader.CACHE = Path(cache)
            result = public_reader.read_source(source)
    except (OSError, public_reader.PublicReadError):
        print('暂时无法读取 GitHub Discussions。请检查网络并稍后重试。', file=sys.stderr)
        return 1

    print(f"{track} · {source['name']}")
    print(f"读取时间 {result['fetched_at']}\n")
    for number, event in enumerate(result['events'][:args.limit], 1):
        print(f"{number}. {event['title']}\n   {event['url']}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
