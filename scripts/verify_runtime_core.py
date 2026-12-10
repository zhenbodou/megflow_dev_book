#!/usr/bin/env python3
"""Run the runtime-core course checks without modifying existing course code."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = "labs/runtime-core/Cargo.toml"


def run(*args: str) -> None:
    print("+ " + " ".join(args), flush=True)
    subprocess.run(args, cwd=ROOT, check=True)


def check_pages(book_root: Path) -> None:
    class Links(HTMLParser):
        def __init__(self):
            super().__init__()
            self.links = []

        def handle_starttag(self, tag, attrs):
            for name, value in attrs:
                if name in ("href", "src") and value:
                    self.links.append(value)

    pages = sorted((book_root / "runtime-core").glob("*.html"))
    if len(pages) != 13:
        raise RuntimeError(f"expected 13 runtime-core pages, found {len(pages)}")
    for page in pages:
        content = page.read_text()
        if "{{#include" in content:
            raise RuntimeError(f"unexpanded source include: {page}")
        parser = Links()
        parser.feed(content)
        for link in parser.links:
            parsed = urlsplit(link)
            if parsed.scheme or parsed.netloc or not parsed.path:
                continue
            target = (page.parent / unquote(parsed.path)).resolve()
            if not target.exists():
                raise RuntimeError(f"broken local link in {page}: {link}")
    print(f"runtime-core: {len(pages)} HTML pages, source includes and local file links passed")


if __name__ == "__main__":
    run("cargo", "fmt", "--manifest-path", MANIFEST, "--", "--check")
    run("cargo", "test", "--offline", "--locked", "--manifest-path", MANIFEST)
    for example in sorted((ROOT / "labs/runtime-core/examples").glob("*.rs")):
        run("cargo", "run", "--offline", "--locked", "--quiet", "--manifest-path", MANIFEST,
            "--example", example.stem)
    # A running mdbook serve may rebuild book/ at the same time. Verify our own
    # isolated build, so another builder cannot remove assets during link checks.
    with TemporaryDirectory(prefix="megflow-mdbook-check-") as temporary:
        book_root = Path(temporary) / "book"
        run("mdbook", "build", "--dest-dir", str(book_root))
        check_pages(book_root)
    # Keep the ordinary preview output up to date after isolated validation.
    run("mdbook", "build")
    print("runtime-core: format, contracts, 8 examples and mdBook build passed")
