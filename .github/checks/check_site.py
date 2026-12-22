"""Check the published entry points and their local links without network access."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

PAGES = {"index.html", "privacy.html", "terms.html", "data-deletion.html"}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.links = set()
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name not in {"href", "src"} or not value:
                continue
            target = urlsplit(value)
            if target.scheme or target.netloc or not target.path:
                continue
            self.links.add(unquote(target.path))

    def problems(self):
        for link in sorted(self.links):
            target = (self.path.parent / link).resolve()
            if not target.is_relative_to(Path.cwd()) or not target.is_file():
                yield f"{self.path} links to missing file {link}"
        for page in sorted(PAGES - self.links - {self.path.name}):
            yield f"{self.path} needs a navigation link to {page}"


if __name__ == "__main__":
    errors = [error for name in sorted(PAGES) for error in Page(Path(name)).problems()]
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked navigation and local assets on {len(PAGES)} pages.")
