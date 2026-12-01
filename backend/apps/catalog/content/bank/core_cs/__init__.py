"""
Hand-written Core CS questions, one module per topic, appended to the topics
in content/core_cs.py by `extend_core_cs()`.

Each module defines QUESTIONS, built with the two helpers below so the
lists stay readable:

    mcq(slug, title, statement, options, answer_letter, explanation, difficulty="easy")
    concept(slug, title, statement, explanation, difficulty="easy")

For a concept question the explanation is the model answer the student
compares against (and what the AI feedback is grounded in).
"""

from importlib import import_module

# topic slug -> module name in this package
MODULES = {
    "dbms": "dbms",
    "operating-systems": "operating_systems",
    "computer-networks": "networks",
    "oop": "oop",
    "sql": "sql",
    "software-engineering": "software_engineering",
}


def mcq(slug, title, statement, options, answer, explanation, difficulty="easy"):
    return {
        "slug": slug, "title": title, "type": "mcq", "difficulty": difficulty,
        "statement": statement, "options": options, "answer": answer, "explanation": explanation,
    }


def concept(slug, title, statement, explanation, difficulty="easy", **extra):
    return {
        "slug": slug, "title": title, "type": "concept", "difficulty": difficulty,
        "statement": statement, "explanation": explanation, **extra,
    }


def questions_for(topic_slug: str) -> list[dict]:
    name = MODULES.get(topic_slug)
    return list(import_module(f"{__name__}.{name}").QUESTIONS) if name else []


def extend_core_cs(category: dict) -> None:
    for topic in category["topics"]:
        topic["questions"] = topic["questions"] + questions_for(topic["slug"])
