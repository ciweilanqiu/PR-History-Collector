from html.parser import HTMLParser
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
URL = "https://the-peretz.github.io/PR-History-Collector/"
REPO = "https://github.com/the-peretz/PR-History-Collector"


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.feed((SITE / "index.html").read_text())

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class SiteTests(TestCase):
    def test_site_links_and_media(self):
        page = Page()
        ids = {attrs["id"] for _, attrs in page.tags if "id" in attrs}
        links = {attrs["href"] for tag, attrs in page.tags if tag == "a"}
        assert {REPO, REPO + "/releases/latest", "#quickstart"} <= links
        for link in links:
            if link.startswith("#"):
                assert link[1:] in ids
            elif link.startswith(REPO + "/blob/main/"):
                assert (ROOT / link.removeprefix(REPO + "/blob/main/")).is_file()
            else:
                assert link in {REPO, REPO + "/releases/latest"}
        assert ("link", {"rel": "canonical", "href": URL}) in page.tags
        assert ("link", {"rel": "stylesheet", "href": "style.css"}) in page.tags
        assert (SITE / "style.css").is_file()
        assert ("meta", {"property": "og:image", "content": URL + "social.png"}) in page.tags
        assert (SITE / "social.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        assert all(tag != "script" for tag, _ in page.tags)
        (video,) = [attrs for tag, attrs in page.tags if tag == "video"]
        assert video["poster"] == "social.png"
        assert "controls" in video and video["src"] == "demo.mp4"
        assert (ROOT / "docs/images/demo.mp4").stat().st_size > 0
        workflow = (ROOT / ".github/workflows/pages.yml").read_text()
        assert "cp docs/images/demo.mp4 site/demo.mp4" in workflow

    def test_quickstart_matches_example(self):
        command = "uv run --frozen python examples/demo.py --output demo-history"
        assert command in (SITE / "index.html").read_text()
        assert command in (ROOT / "examples/README.md").read_text()

    def test_social_image_alt_text(self):
        page = Page()
        meta = {
            attrs.get("property") or attrs.get("name"): attrs.get("content", "")
            for tag, attrs in page.tags
            if tag == "meta"
        }
        og_alt = meta.get("og:image:alt", "")
        twitter_alt = meta.get("twitter:image:alt", "")
        assert og_alt.strip(), "og:image:alt must be present and nonempty"
        assert twitter_alt.strip(), "twitter:image:alt must be present and nonempty"
        assert og_alt == twitter_alt, "og:image:alt and twitter:image:alt must match"
