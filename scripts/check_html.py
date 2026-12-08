#!/usr/bin/env python3
"""Validate rendered local HTML links/assets/fragments, including generated mdBook IDs."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class Document(HTMLParser):
    def __init__(self):
        super().__init__(); self.ids = set(); self.links = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs: self.ids.add(attrs['id'])
        if tag == 'a' and 'name' in attrs: self.ids.add(attrs['name'])
        for key in ('href', 'src'):
            if key in attrs: self.links.append(attrs[key])


def check(root):
    docs = {}
    for p in root.rglob('*.html'):
        doc = Document(); doc.feed(p.read_text(encoding='utf-8')); docs[p.resolve()] = doc
    if not docs: return ['no rendered HTML found']
    errors = []
    for path, doc in docs.items():
        for link in doc.links:
            url = urlsplit(link)
            if url.scheme or url.netloc or not link: continue
            target = ((root / unquote(url.path.lstrip('/'))) if url.path.startswith('/') else path.parent / unquote(url.path)).resolve() if url.path else path
            if target.is_dir(): target = target / 'index.html'
            if not target.exists(): errors.append(f'{path.relative_to(root)}: missing {link}'); continue
            if url.fragment and target.suffix == '.html' and target in docs and unquote(url.fragment) not in docs[target].ids:
                errors.append(f'{path.relative_to(root)}: missing fragment {link}')
    return sorted(set(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parents[1] / 'book')
    args = parser.parse_args(); root = args.root.resolve(); errors = check(root)
    for error in errors: print('FAIL', error)
    print(f'HTML CHECK: {len(errors)} missing link/asset/fragment(s)')
    return bool(errors)


if __name__ == '__main__': raise SystemExit(main())
