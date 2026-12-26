"""Local demonstration API. A profile selector is not authentication."""

import os
from pathlib import Path
from functools import lru_cache
from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from backend.catalog import ROOT, DATA, BOOK
from backend import store, workflow

app = FastAPI(title="Grove Workforce Assistant", version="2.0")
DB = Path(os.getenv("GROVE_DB", ROOT / "plan.sqlite3"))


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    question: str = Field(min_length=1, max_length=800)
    role: str
    weekly: int = Field(default=4, ge=1, le=40)


@lru_cache
def ready(path):
    store.initialize(path)


def profile(employee: str = "mira"):
    if employee not in DATA["people"]:
        raise HTTPException(404, "Unknown profile")
    ready(DB)
    return employee


def plan(employee, key=None, status=None):
    if key is not None and key not in DATA["courses"]:
        raise HTTPException(404, "Unknown course")
    try:
        return store.snapshot(DB, employee, key, status)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@app.get("/api/health")
def health():
    ready(DB)
    return dict(status="ok", version=BOOK.version, policies=len(BOOK.entries))


@app.get("/api/context")
def context(employee: str = Depends(profile)):
    return dict(
        employee=employee,
        profiles={k: v["name"] for k, v in DATA["people"].items()},
        person=DATA["people"][employee],
        roles=DATA["roles"],
        courses=DATA["courses"],
        requires=DATA["requires"],
        handbook=BOOK,
        mode=workflow.MODEL or "Local demo",
        embedding=workflow.EMBED,
        **plan(employee),
    )


@app.post("/api/ask")
def ask(body: Question, employee: str = Depends(profile)):
    if body.role not in DATA["roles"]:
        raise HTTPException(422, "Unknown role")
    return workflow.assistant.invoke(
        dict(
            **body.model_dump(),
            employee=employee,
            completed=plan(employee)["completed"],
        )
    )


@app.put("/api/plan/{key}")
def enroll(key: str, employee: str = Depends(profile)):
    return plan(employee, key, "saved")["saved"]


@app.delete("/api/plan/{key}")
def remove(key: str, employee: str = Depends(profile)):
    return plan(employee, key)["saved"]


@app.put("/api/plan/{key}/complete")
def complete(key: str, employee: str = Depends(profile)):
    return plan(employee, key, "completed")


app.mount("/", StaticFiles(directory=ROOT / "static", html=True))
