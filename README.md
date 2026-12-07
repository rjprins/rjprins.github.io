# rjprins.github.io

Personal site and blog: https://rjprins.github.io

Built by `blog.py`, a small static site generator (markdown + Jinja2).
Pushing to `main` builds the site and deploys it to the `gh-pages` branch.

## Layout

- `content/index.md`: the home page text
- `content/posts/`: published posts (markdown with `title` and `date` frontmatter)
- `content/media/`: images used in posts
- `templates/`: Jinja2 templates
- `static/`: files copied to the site root as-is

## Writing

Write in the Obsidian vault (default `~/notes/notes`, override with `BLOG_VAULT`), then:

```bash
uv run blog.py publish "Blog/My note.md"   # copy note + images here, commit, push
uv run blog.py publish                     # re-copy all published posts from the vault
uv run blog.py publish --no-push NOTE      # commit only
```

Publishing takes the title from frontmatter `title`, else the first `# heading`,
else the file name. The date is today, unless set in frontmatter or already published.
`[[wikilinks]]` to other published notes become links; others become plain text.
`![[image.png]]` embeds are copied to `content/media/`. `%% comments %%` are dropped.

## Local preview

```bash
uv run blog.py serve   # http://localhost:8000
```
