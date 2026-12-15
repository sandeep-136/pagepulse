"""The topics Pagepulse follows on Wikipedia.

Each entry is the article title as the Wikimedia API expects it, with the label
the dashboard shows. The set is deliberately narrow: these are the pages a
person looking at AI and software work would care about, not a general trend
list.
"""

TOPICS = [
    ("Artificial_intelligence", "Artificial intelligence", "ai"),
    ("Machine_learning", "Machine learning", "ai"),
    ("Large_language_model", "Large language model", "ai"),
    ("Deep_learning", "Deep learning", "ai"),
    ("Transformer_(deep_learning_architecture)", "Transformer architecture", "ai"),
    ("OpenAI", "OpenAI", "ai"),
    ("Python_(programming_language)", "Python", "software"),
    ("JavaScript", "JavaScript", "software"),
    ("Rust_(programming_language)", "Rust", "software"),
    ("Kubernetes", "Kubernetes", "software"),
    ("Data_science", "Data science", "data"),
    ("SQL", "SQL", "data"),
]
