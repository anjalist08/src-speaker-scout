from scout.judge import context


def test_context_finds_quote_and_neighbours():
    page = "Hood Museum of Art. Elizabeth is the Curator of European Art. She joined in 2019."
    ctx = context("the curator of european art", page, width=20)
    assert "Hood Museum" in ctx or "Elizabeth" in ctx
    assert context("not on this page at all", page) == ""
