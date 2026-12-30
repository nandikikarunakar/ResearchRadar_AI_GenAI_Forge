import asyncio
import re
import time
from collections import OrderedDict
from datetime import UTC, date, datetime, timedelta, timezone

import httpx
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException
from fastapi import HTTPException
from pydantic import BaseModel, Field

URL = "https://export.arxiv.org/api/query"
SUBJECTS = {
    "ai": (
        "Artificial Intelligence",
        ["cs.AI", "cs.LG", "cs.CV", "cs.CL", "cs.NE", "stat.ML"],
    ),
    "cs": (
        "Computer Science",
        [
            "cs.DS",
            "cs.DB",
            "cs.DC",
            "cs.SE",
            "cs.IR",
            "cs.HC",
            "cs.OS",
            "cs.PL",
            "cs.AR",
        ],
    ),
    "security": ("Cybersecurity", ["cs.CR"]),
    "robotics": ("Robotics", ["cs.RO"]),
    "science": ("Science", ["physics.*", "quant-ph", "astro-ph.*", "cond-mat.*"]),
    "health": ("Healthcare", ["q-bio.*", "physics.med-ph"]),
}
PICKS = ["1706.03762", "1512.03385", "2005.11401"]
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"
SEARCH = "{http://a9.com/-/spec/opensearch/1.1/}"


class Paper(BaseModel):
    id: str
    title: str = Field(min_length=1)
    authors: list[str] = Field(min_length=1)
    published: date
    submitted_at: datetime | None = None
    abstract: str = Field(min_length=1)
    category: str
    group: str
    groups: list[str]
    code: str
    source: str = "arXiv"
    url: str


class Topic(BaseModel):
    name: str
    count: int


class Feed(BaseModel):
    items: list[Paper]
    more: bool = False
    topics: list[Topic] = Field(default_factory=list)
    sample_size: int = 0


def group_for(code: str):
    for key in ("health", "ai", "security", "robotics", "science", "cs"):
        if any(
            code == s or (s.endswith("*") and code.startswith(s[:-1]))
            for s in SUBJECTS[key][1]
        ):
            return key
    return "cs" if code.startswith("cs.") else "science"


def clean(text):
    return " ".join((text or "").split())


def parse(content: bytes):
    root = ElementTree.fromstring(content)
    if root.tag != ATOM + "feed":
        raise ValueError("Invalid Atom feed")
    rows = []
    for entry in root.findall(ATOM + "entry"):
        raw = entry.findtext(ATOM + "id", "").split("/abs/")[-1].strip()
        if not re.fullmatch(r"(?:[\w.-]+/\d{7}|\d{4}\.\d{4,5})(?:v\d+)?", raw):
            raise ValueError("arXiv returned an error or unexpected identifier")
        subject = entry.find(ARXIV + "primary_category")
        if subject is None:
            subject = entry.find(ATOM + "category")
        if subject is None:
            raise ValueError("Missing category")
        code = subject.attrib["term"]
        group = group_for(code)
        codes = [c.get("term", "") for c in entry.findall(ATOM + "category")]
        groups = sorted({group} | {group_for(c) for c in codes if c})
        submitted = datetime.fromisoformat(entry.findtext(ATOM + "published", ""))
        if submitted.tzinfo is None:
            submitted = submitted.replace(tzinfo=UTC)
        submitted = submitted.astimezone(UTC)
        rows.append(
            Paper(
                id=re.sub(r"v\d+$", "", raw),
                url="https://arxiv.org/abs/" + raw,
                published=submitted.date(),
                submitted_at=submitted,
                title=clean(entry.findtext(ATOM + "title")),
                abstract=clean(entry.findtext(ATOM + "summary")),
                authors=[
                    clean(n.text)
                    for n in entry.findall(ATOM + "author/" + ATOM + "name")
                    if clean(n.text)
                ],
                category=SUBJECTS[group][0],
                group=group,
                groups=groups,
                code=code,
            )
        )
    total = root.findtext(SEARCH + "totalResults")
    if total is None and not rows:
        raise ValueError("Missing result count")
    return rows, int(total) if total is not None else len(rows)


_cache = OrderedDict()
_lock = asyncio.Lock()
_next_request = 0.0


async def fetch(params):
    """One request at a time, spaced by at least three seconds, with a small TTL cache."""
    global _next_request
    key = tuple(sorted(params.items()))
    # Cache hits must not wait behind an unrelated slow provider request.
    cached = _cache.get(key)
    if cached and cached[0] > time.monotonic():
        return cached[1]
    async with _lock:
        cached = _cache.get(key)
        if cached and cached[0] > time.monotonic():
            return cached[1]
        await asyncio.sleep(max(0, _next_request - time.monotonic()))
        _next_request = time.monotonic() + 3.1
        try:
            async with httpx.AsyncClient(
                timeout=16,
                follow_redirects=True,
                headers={
                    "User-Agent": "ResearchRadarAI/1.0 (student research browser)"
                },
            ) as client:
                response = await client.get(URL, params=params)
                response.raise_for_status()
                result = parse(response.content)
        except httpx.TimeoutException as e:
            raise HTTPException(
                504, "arXiv took too long to respond. Please retry."
            ) from e
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise HTTPException(
                    429, "arXiv is limiting requests. Wait a moment and retry."
                ) from e
            raise HTTPException(
                502, "arXiv could not complete that request. Please retry."
            ) from e
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            DefusedXmlException,
            ElementTree.ParseError,
        ) as e:
            raise HTTPException(
                502,
                "Could not retrieve valid research records from arXiv. Please retry.",
            ) from e
        _cache[key] = (time.monotonic() + 600, result)
        _cache.move_to_end(key)
        if len(_cache) > 64:
            _cache.popitem(last=False)
        return result


INDIA = timezone(timedelta(hours=5, minutes=30))


def expression(query, category, day=None, zone="UTC"):
    if category and category not in SUBJECTS:
        raise HTTPException(422, "Choose a valid research category.")
    clauses = []
    if category or not query:
        groups = [SUBJECTS[category]] if category else SUBJECTS.values()
        terms = ["cat:" + code for _, codes in groups for code in codes]
        clauses.append("(" + " OR ".join(terms) + ")")
    if query:
        author = query.lower().startswith("author:")
        if author:
            query = query[7:].strip()
        words = re.findall(r"[\w]+(?:[.-][\w]+)*", query)
        if not words or len(words) > 18:
            raise HTTPException(422, "Enter a search term of 1–18 words.")
        if author:
            clauses.append('au:"' + " ".join(words) + '"')
        else:
            clauses.extend('all:"' + word + '"' for word in words)
    if day:
        if day < date(1991, 8, 1):
            raise HTTPException(422, "Choose a date from August 1991 onwards.")
        start = datetime.combine(
            day, datetime.min.time(), tzinfo=INDIA if zone == "IST" else UTC
        ).astimezone(UTC)
        end = start + timedelta(hours=23, minutes=59)
        clauses.append(f"submittedDate:[{start:%Y%m%d%H%M} TO {end:%Y%m%d%H%M}]")
    return " AND ".join(clauses)


PHRASES = [
    "Large Language Models",
    "Machine Learning",
    "Quantum Computing",
    "Computer Vision",
    "Robotics",
    "Artificial Intelligence",
    "Deep Learning",
    "Reinforcement Learning",
    "Diffusion Models",
    "Multimodal",
    "Neural Networks",
    "Transformers",
    "AI Agents",
    "Language Models",
    "Image Generation",
    "Medical Imaging",
    "Quantum",
    "Graph Neural Networks",
    "Optimization",
    "Superconductivity",
    "Black Holes",
    "Dark Matter",
    "Object Detection",
    "Reasoning",
    "Simulation",
    "Motion Planning",
    "Generative AI",
    "Segmentation",
    "Forecasting",
    "Retrieval",
    "Federated Learning",
    "Drug Discovery",
    "Classification",
]


def trending(papers):
    texts = [(p.title + " " + p.abstract).lower() for p in papers]
    counts = {
        phrase: sum(phrase.lower() in text for text in texts) for phrase in PHRASES
    }
    topics = []
    for name, n in sorted(counts.items(), key=lambda item: -item[1]):
        if n > 1 and not any(name in t.name or t.name in name for t in topics):
            topics.append(Topic(name=name, count=n))
    return topics[:5]


async def papers(query="", category="", sort="newest", page=1, day=None, zone="UTC"):
    sample = not day and not query and not category and page == 1 and sort == "newest"
    offset = (page - 1) * 10
    params = {
        "search_query": expression(query, category, day, zone),
        "start": offset,
        "max_results": 50 if sample else 10,
        "sortBy": "submittedDate",
        "sortOrder": "descending" if sort == "newest" else "ascending",
    }
    rows, total = await fetch(params)
    if total > offset and not rows:
        raise HTTPException(502, "arXiv returned an incomplete page. Please retry.")
    if category:
        # Cross-listed papers should carry the selected field in filtered views.
        rows = [
            p.model_copy(update={"group": category, "category": SUBJECTS[category][0]})
            for p in rows
        ]
    return Feed(
        items=rows[:10],
        more=total > offset + 10 and page < 100,
        sample_size=len(rows),
        topics=trending(rows) if sample else [],
    )
