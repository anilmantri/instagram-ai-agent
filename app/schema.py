"""Validation for the post JSON that the writer/reviewer produce."""

SLIDE_TYPES = {"cover", "content", "diagram", "cta"}


def validate_post(post: dict) -> dict:
    if not isinstance(post, dict):
        raise ValueError("post must be an object")
    for key in ("title", "slides", "caption", "hashtags"):
        if key not in post:
            raise ValueError(f"missing key: {key}")
    slides = post["slides"]
    if not 3 <= len(slides) <= 10:
        raise ValueError("a carousel needs 3-10 slides")
    for i, s in enumerate(slides, 1):
        t = s.get("type")
        if t not in SLIDE_TYPES:
            raise ValueError(f"slide {i}: bad type {t!r}")
        if not s.get("heading"):
            raise ValueError(f"slide {i}: missing heading")
        if t == "content":
            bullets = s.get("bullets") or []
            if not 1 <= len(bullets) <= 4:
                raise ValueError(f"slide {i}: content slides need 1-4 bullets")
        if t == "diagram":
            nodes, edges = s.get("nodes") or [], s.get("edges") or []
            if not 2 <= len(nodes) <= 8:
                raise ValueError(f"slide {i}: diagram needs 2-8 nodes")
            ids = [n.get("id") for n in nodes]
            if len(set(ids)) != len(ids):
                raise ValueError(f"slide {i}: duplicate node ids")
            for e in edges:
                if e.get("from") not in ids or e.get("to") not in ids:
                    raise ValueError(f"slide {i}: edge references unknown node")
    if not isinstance(post["hashtags"], list):
        raise ValueError("hashtags must be a list")
    return post
