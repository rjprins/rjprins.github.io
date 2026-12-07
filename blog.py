"""A small static blog generator.

    uv run blog.py build              Render content/ into site/
    uv run blog.py serve              Build, then serve site/ on localhost:8000
    uv run blog.py publish NOTE...    Copy Obsidian notes into content/posts/, commit and push
    uv run blog.py publish            Re-copy every published post from its vault note

Posts are markdown files with YAML frontmatter (title, date, optional slug,
description). Notes are written in the Obsidian vault; `publish` copies them
here, together with any embedded images.
"""

from __future__ import annotations

import datetime as dt
import functools
import http.server
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

import jinja2
import markdown
import yaml

ROOT = Path(__file__).parent
CONTENT = ROOT / "content"
POSTS = CONTENT / "posts"
MEDIA = CONTENT / "media"
STATIC = ROOT / "static"
TEMPLATES = ROOT / "templates"
OUT = ROOT / "site"
VAULT = Path(os.environ.get("BLOG_VAULT", "~/notes/notes")).expanduser()

SITE = {
    "title": "Rutger Prins",
    "url": "https://rjprins.github.io",
    "author": "Rutger Prins",
}

FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n?", re.S)
WIKI_EMBED = re.compile(r"!\[\[([^\]|#]+)(?:\|([^\]]*))?\]\]")
MD_IMAGE = re.compile(r"!\[([^\]]*)\]\((?!https?://|/)([^)\s]+)\)")
WIKI_LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]*))?\]\]")
OBSIDIAN_COMMENT = re.compile(r"%%.*?%%", re.S)
LEADING_H1 = re.compile(r"\A\s*# (.+)\n")


@dataclass
class Post:
    title: str
    date: dt.date
    slug: str
    description: str
    source: str
    body: str
    html: str = ""

    @property
    def url(self) -> str:
        return f"/posts/{self.slug}/"


# --- parsing -----------------------------------------------------------------


def split_frontmatter(text: str) -> tuple[dict, str]:
    m = FRONTMATTER.match(text)
    if not m:
        return {}, text
    return yaml.safe_load(m.group(1)) or {}, text[m.end() :]


def join_frontmatter(meta: dict, body: str) -> str:
    head = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True).strip()
    return f"---\n{head}\n---\n\n{body.lstrip()}"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def to_date(value) -> dt.date:
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value))


def load_post(path: Path) -> Post:
    meta, body = split_frontmatter(path.read_text())
    return Post(
        title=meta["title"],
        date=to_date(meta["date"]),
        slug=meta.get("slug") or path.stem,
        description=meta.get("description", ""),
        source=meta.get("source", ""),
        body=body,
    )


def render_markdown(text: str) -> str:
    return markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "footnotes", "sane_lists", "smarty"],
        output_format="html",
    )


# --- build -------------------------------------------------------------------


def build() -> None:
    posts = sorted(
        (load_post(p) for p in POSTS.glob("*.md")),
        key=lambda p: p.date,
        reverse=True,
    )
    by_note = {Path(p.source).stem.lower(): p for p in posts if p.source}

    def resolve_wikilink(m: re.Match) -> str:
        target, alias = m.group(1).strip(), m.group(2)
        post = by_note.get(target.lower())
        label = alias or (post.title if post else target)
        return f"[{label}]({post.url})" if post else label

    for post in posts:
        post.html = render_markdown(WIKI_LINK.sub(resolve_wikilink, post.body))

    env = jinja2.Environment(loader=jinja2.FileSystemLoader(TEMPLATES), autoescape=True)
    env.globals["site"] = SITE

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(STATIC, OUT, dirs_exist_ok=True)
    if MEDIA.exists():
        shutil.copytree(MEDIA, OUT / "media")
    (OUT / ".nojekyll").touch()

    meta, about = split_frontmatter((CONTENT / "index.md").read_text())
    write(
        OUT / "index.html",
        env.get_template("index.html").render(
            about=render_markdown(about), description=meta.get("description", ""), posts=posts
        ),
    )
    for post in posts:
        write(OUT / "posts" / post.slug / "index.html", env.get_template("post.html").render(post=post))

    write(OUT / "feed.xml", atom_feed(posts))
    write(OUT / "sitemap.xml", sitemap(posts))
    print(f"Built {len(posts)} post(s) into {OUT.relative_to(ROOT)}/")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def atom_feed(posts: list[Post]) -> str:
    def stamp(d: dt.date) -> str:
        return f"{d.isoformat()}T00:00:00Z"

    updated = stamp(posts[0].date) if posts else stamp(dt.date.today())
    entries = "".join(
        f"""
  <entry>
    <title>{escape(p.title)}</title>
    <link href="{SITE['url']}{p.url}"/>
    <id>{SITE['url']}{p.url}</id>
    <updated>{stamp(p.date)}</updated>
    <content type="html">{escape(p.html)}</content>
  </entry>"""
        for p in posts[:20]
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{escape(SITE['title'])}</title>
  <link href="{SITE['url']}/"/>
  <link rel="self" href="{SITE['url']}/feed.xml"/>
  <id>{SITE['url']}/</id>
  <updated>{updated}</updated>
  <author><name>{escape(SITE['author'])}</name></author>{entries}
</feed>
"""


def sitemap(posts: list[Post]) -> str:
    urls = [f"{SITE['url']}/"] + [f"{SITE['url']}{p.url}" for p in posts]
    body = "".join(f"\n  <url><loc>{escape(u)}</loc></url>" for u in urls)
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}\n</urlset>\n'
    )


def serve() -> None:
    build()
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)
    print("Serving on http://localhost:8000 (Ctrl-C to stop)")
    http.server.ThreadingHTTPServer(("localhost", 8000), handler).serve_forever()


# --- publish -----------------------------------------------------------------


def find_in_vault(name: str) -> Path | None:
    for path in VAULT.rglob(Path(name).name):
        if ".obsidian" not in path.parts and path.is_file():
            return path
    return None


def copy_media(name: str, note: Path) -> str:
    """Copy an embedded file into content/media/ and return its site URL."""
    local = (note.parent / name).resolve()
    src = local if local.is_file() else find_in_vault(name)
    if src is None:
        sys.exit(f"{note.name}: cannot find embedded file {name!r} in {VAULT}")
    MEDIA.mkdir(parents=True, exist_ok=True)
    dest_name = slugify(src.stem) + src.suffix.lower()
    shutil.copy2(src, MEDIA / dest_name)
    return f"/media/{dest_name}"


def publish_note(note: Path) -> Path:
    meta, body = split_frontmatter(note.read_text())
    body = OBSIDIAN_COMMENT.sub("", body)

    title = meta.get("title")
    if not title and (m := LEADING_H1.match(body)):
        title = m.group(1).strip()
    if LEADING_H1.match(body):
        body = LEADING_H1.sub("", body, count=1)
    title = title or note.stem

    try:
        source = str(note.relative_to(VAULT))
    except ValueError:
        source = str(note)

    slug = meta.get("slug") or slugify(title)
    dest = POSTS / f"{slug}.md"
    previous = split_frontmatter(dest.read_text())[0] if dest.exists() else {}
    # A post from the same note under an old slug (the title changed): take its
    # date and remove it, so the post moves instead of being duplicated.
    for old in POSTS.glob("*.md"):
        old_meta = split_frontmatter(old.read_text())[0]
        if old != dest and old_meta.get("source") == source:
            previous = previous or old_meta
            old.unlink()
            print(f"Renamed {old.name} -> {dest.name}")
    date = meta.get("date") or previous.get("date") or dt.date.today()

    body = WIKI_EMBED.sub(lambda m: f"![{m.group(2) or ''}]({copy_media(m.group(1).strip(), note)})", body)
    body = MD_IMAGE.sub(lambda m: f"![{m.group(1)}]({copy_media(m.group(2), note)})", body)

    out = {"title": title, "date": to_date(date)}
    if meta.get("description"):
        out["description"] = meta["description"]
    out["source"] = source

    POSTS.mkdir(parents=True, exist_ok=True)
    dest.write_text(join_frontmatter(out, body))
    print(f"{note.name} -> {dest.relative_to(ROOT)}")
    return dest


def resolve_note(arg: str) -> Path:
    for candidate in (Path(arg).expanduser(), VAULT / arg, VAULT / f"{arg}.md"):
        if candidate.is_file():
            return candidate.resolve()
    sys.exit(f"Note not found: {arg}")


def publish(args: list[str]) -> None:
    push = "--no-push" not in args
    args = [a for a in args if a != "--no-push"]

    if args:
        notes = [resolve_note(a) for a in args]
    else:
        notes = [VAULT / p.source for p in map(load_post, POSTS.glob("*.md")) if p.source]
        notes = [n for n in notes if n.is_file()]
    if not notes:
        sys.exit("Nothing to publish.")

    for note in notes:
        publish_note(note)
    build()

    git = functools.partial(subprocess.run, cwd=ROOT, check=True)
    git(["git", "add", "content"])
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        print("No changes.")
        return
    titles = ", ".join(note.stem for note in notes)
    git(["git", "commit", "-q", "-m", f"Publish: {titles}"])
    if push:
        git(["git", "push", "-q"])
        print(f"Pushed. Live in a minute or two at {SITE['url']}/")
    else:
        print("Committed, not pushed.")


def main() -> None:
    command, *args = sys.argv[1:] or ["build"]
    if command == "build":
        build()
    elif command == "serve":
        serve()
    elif command == "publish":
        publish(args)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
