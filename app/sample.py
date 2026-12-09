"""A built-in sample post so you can test rendering without any API keys."""

SAMPLE_POST = {
    "title": "Circuit Breaker Pattern",
    "slides": [
        {"type": "cover", "heading": "Your service keeps calling a dead dependency. Here's the fix.",
         "subtitle": "The circuit breaker pattern in 6 slides"},
        {"type": "content", "heading": "The problem",
         "bullets": ["A downstream service slows down or fails",
                     "Callers keep retrying and pile up waiting threads",
                     "One slow dependency can take the whole system down"]},
        {"type": "diagram", "heading": "How it works",
         "nodes": [{"id": "c", "label": "Client"}, {"id": "o", "label": "Order Service"},
                   {"id": "cb", "label": "Circuit Breaker"}, {"id": "p", "label": "Payment Service"},
                   {"id": "f", "label": "Fallback"}],
         "edges": [{"from": "c", "to": "o", "label": "request"},
                   {"from": "o", "to": "cb", "label": "call"},
                   {"from": "cb", "to": "p", "label": "closed"},
                   {"from": "cb", "to": "f", "label": "open"}],
         "caption": "Closed: calls pass through. Open: calls fail fast to a fallback."},
        {"type": "content", "heading": "The three states",
         "bullets": ["Closed: normal traffic, failures are counted",
                     "Open: calls are rejected immediately for a cool-down period",
                     "Half-open: a few trial calls decide whether to close again"]},
        {"type": "content", "heading": "Trade-offs",
         "bullets": ["Adds config to tune: thresholds, timeouts, cool-down",
                     "A fallback must be safe, not just fast",
                     "Not a fix for a dependency that is always slow; fix capacity too"]},
        {"type": "cta", "heading": "Save this for your next design review",
         "subtitle": "Follow for one architecture pattern every day"},
    ],
    "caption": ("Circuit breakers stop one failing dependency from taking down everything that calls it. "
                "Which resilience pattern do you use most: retries, timeouts or bulkheads? "
                "Tell me in the comments."),
    "hashtags": ["#systemdesign", "#softwarearchitecture", "#microservices", "#java", "#cloudcomputing"],
}
