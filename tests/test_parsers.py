"""Tests for document parsers."""

from structx.extractors.parsers import parse_html, parse_text, parse_document


class TestParsers:
    def test_parse_text(self):
        assert parse_text("  hello world  ") == "hello world"

    def test_parse_html_strips_tags(self):
        html = "<html><body><h1>Title</h1><p>Content here.</p></body></html>"
        text = parse_html(html)
        assert "Title" in text
        assert "Content here." in text
        assert "<h1>" not in text

    def test_parse_html_removes_scripts(self):
        html = "<body><script>alert('xss')</script><p>Safe content</p></body>"
        text = parse_html(html)
        assert "alert" not in text
        assert "Safe content" in text

    def test_parse_html_removes_nav_footer(self):
        html = "<nav>Menu</nav><main>Main content</main><footer>Footer</footer>"
        text = parse_html(html)
        assert "Menu" not in text
        assert "Footer" not in text
        assert "Main content" in text

    def test_parse_document_dispatch(self):
        assert "hello" in parse_document("hello", "text")
        assert "content" in parse_document("<p>content</p>", "html")
        assert "# heading" in parse_document("# heading", "markdown")
