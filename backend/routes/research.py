import asyncio
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Query
from services import arxiv

router = APIRouter()
Order = Literal["newest", "oldest"]


async def bounded(awaitable):
    try:
        return await asyncio.wait_for(awaitable, timeout=40)
    except TimeoutError as e:
        raise HTTPException(504, "arXiv is busy. Please retry in a moment.") from e


@router.get("/categories")
def categories() -> list[dict]:
    return [
        {"id": key, "label": label, "codes": codes}
        for key, (label, codes) in arxiv.SUBJECTS.items()
    ]


@router.get("/latest")
async def latest(
    category: str = "",
    sort: Order = "newest",
    page: int = Query(1, ge=1, le=100),
    day: date | None = None,
    zone: Literal["UTC", "IST"] = "UTC",
) -> arxiv.Feed:
    return await bounded(arxiv.papers("", category, sort, page, day, zone))


@router.get("/search")
async def search(
    q: str = Query(min_length=1, max_length=150),
    category: str = "",
    sort: Order = "newest",
    page: int = Query(1, ge=1, le=100),
    day: date | None = None,
    zone: Literal["UTC", "IST"] = "UTC",
) -> arxiv.Feed:
    if not q.strip():
        raise HTTPException(422, "Enter a keyword or author.")
    return await bounded(arxiv.papers(q.strip(), category, sort, page, day, zone))


@router.get("/picks")
async def picks() -> arxiv.Feed:
    rows, _ = await bounded(
        arxiv.fetch({"id_list": ",".join(arxiv.PICKS), "max_results": len(arxiv.PICKS)})
    )
    by_id = {p.id: p for p in rows}
    items = [by_id[key] for key in arxiv.PICKS if key in by_id]
    if not items:
        raise HTTPException(502, "Could not load the selected papers from arXiv.")
    return arxiv.Feed(items=items)
