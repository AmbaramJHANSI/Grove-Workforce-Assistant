"""Validate the sample workforce graph before serving requests."""

import json
from pathlib import Path
from pydantic import BaseModel, PositiveInt

ROOT = Path(__file__).resolve().parents[1]


class Person(BaseModel):
    name: str
    role: str
    skills: list[str]


class Catalog(BaseModel):
    people: dict[str, Person]
    roles: dict[str, list[str]]
    courses: dict[str, tuple[str, str, PositiveInt]]
    requires: dict[str, list[str]]


class Entry(BaseModel):
    id: str
    title: str
    keywords: str
    text: str


class Handbook(BaseModel):
    version: str
    scope: str
    entries: list[Entry]


DATA = Catalog.model_validate_json(
    (ROOT / "data/catalog.json").read_bytes()
).model_dump()
BOOK = Handbook.model_validate_json((ROOT / "data/handbook.json").read_bytes())
if len({d.id for d in BOOK.entries}) != len(BOOK.entries):
    raise ValueError("Duplicate policy ID")
BY_SKILL = {course[1]: key for key, course in DATA["courses"].items()}
if (
    len(BY_SKILL) != len(DATA["courses"])
    or DATA["requires"].keys() - DATA["courses"].keys()
):
    raise ValueError("Expected one course per distinct skill and valid course IDs")


def sequence(skills, known):
    """Depth-first prerequisite expansion. A suggested skill is never recorded as earned."""
    seen = set(known)
    order = []

    def visit(skill, path):
        if skill in path or skill not in BY_SKILL:
            raise ValueError(f"Invalid prerequisite chain {path} -> {skill}")
        if skill in seen:
            return
        key = BY_SKILL[skill]
        for other in DATA["requires"].get(key, []):
            visit(other, path + [skill])
        order.append(key)
        seen.add(skill)

    for skill in skills:
        visit(skill, [])
    return order


sequence(BY_SKILL, [])
for skills in DATA["roles"].values():
    sequence(skills, [])
