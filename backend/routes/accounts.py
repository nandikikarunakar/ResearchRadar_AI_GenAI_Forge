import hashlib
import json
import re
import secrets
import threading
import time
from typing import Annotated

import settings
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from database import engine
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from services.arxiv import SUBJECTS, Paper
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

router = APIRouter()
hasher = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
hash_slots = threading.BoundedSemaphore(3)
dummy = hasher.hash(secrets.token_urlsafe(18))
LIFETIME = 7 * 86400


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def session_id(request):
    return digest(request.cookies.get(settings.COOKIE, ""))


def identity(request: Request):
    if settings.COOKIE not in request.cookies:
        return None
    with engine.connect() as db:
        return (
            db.execute(
                text("""SELECT a.id,a.username,a.display_name FROM accounts a JOIN sessions s ON a.id=s.owner
            WHERE s.digest=:digest AND s.expires>:now"""),
                {"digest": session_id(request), "now": int(time.time())},
            )
            .mappings()
            .first()
        )


def require(request: Request):
    user = identity(request)
    if not user:
        raise HTTPException(401, "Sign in to access your reading list.")
    return user["id"]


def start_session(db, request, response, user):
    value = secrets.token_urlsafe(32)
    now = int(time.time())
    db.execute(
        text("DELETE FROM sessions WHERE expires<=:now OR digest=:old"),
        {"now": now, "old": session_id(request)},
    )
    db.execute(
        text("INSERT INTO sessions VALUES (:digest,:owner,:expiry)"),
        {"digest": digest(value), "owner": user, "expiry": now + LIFETIME},
    )
    response.set_cookie(
        settings.COOKIE,
        value,
        httponly=True,
        secure=settings.HOSTED,
        samesite="lax",
        max_age=LIFETIME,
        path="/",
    )


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Body):
    username: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            to_lower=True,
            min_length=3,
            max_length=32,
            pattern=r"^[a-zA-Z0-9_]+$",
        ),
    ]
    password: str = Field(min_length=12, max_length=128)


class Registration(Credentials):
    invite: str = Field(default="", max_length=256)


class Reset(Credentials):
    recovery: str = Field(min_length=10, max_length=128)


@router.get("/auth/me")
def profile(request: Request):
    user = identity(request)
    used = 0
    day = int(time.time() // 86400)
    if user:
        with engine.connect() as db:
            used = (
                db.execute(
                    text(
                        "SELECT used FROM daily_requests WHERE scope=:who AND day=:day"
                    ),
                    {"who": user["id"], "day": day},
                ).scalar()
                or 0
            )
    return {
        "user": dict(user) if user else None,
        "invite": bool(settings.CODE),
        "hosted": settings.HOSTED,
        "limit": settings.DAILY,
        "used": used,
        "reset_at": (day + 1) * 86400,
    }


class ProfileEdit(Body):
    display_name: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=60,
            pattern=r"^[^\x00-\x1F\x7F]+$",
        ),
    ]
    previous: str = Field(max_length=60)
    account_id: str = Field(min_length=1, max_length=64)


@router.post("/auth/profile")
def update_profile(body: ProfileEdit, owner: str = Depends(require)):
    if body.account_id != owner:
        raise HTTPException(409, "Account changed. Reopen your profile.")
    with engine.begin() as db:
        updated = db.execute(
            text("""UPDATE accounts SET display_name=:name
            WHERE id=:owner AND display_name=:previous"""),
            {"name": body.display_name, "owner": owner, "previous": body.previous},
        )
        if updated.rowcount != 1:
            raise HTTPException(
                409,
                "Your profile changed in another tab. Reopen it to edit the latest name.",
            )
    return {"ok": True, "display_name": body.display_name}


@router.post("/auth/register", status_code=201)
def register(body: Registration, request: Request, response: Response):
    if settings.CODE and not secrets.compare_digest(
        body.invite.encode(), settings.CODE.encode()
    ):
        raise HTTPException(403, "Ask the site owner for the correct invitation code.")
    user = secrets.token_hex(16)
    recovery = secrets.token_urlsafe(24)
    with hash_slots:
        password = hasher.hash(body.password)
    try:
        with engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO accounts(id,username,passhash,recovery,created) VALUES(:id,:name,:password,:recovery,:now)"
                ),
                {
                    "id": user,
                    "name": body.username,
                    "password": password,
                    "recovery": digest(recovery),
                    "now": int(time.time()),
                },
            )
            start_session(db, request, response, user)
    except IntegrityError as exc:
        raise HTTPException(409, "Choose a different username.") from exc
    return {"recovery": recovery}


@router.post("/auth/login")
def login(body: Credentials, request: Request, response: Response):
    with engine.connect() as db:
        row = db.execute(
            text("SELECT id,passhash FROM accounts WHERE username=:name"),
            {"name": body.username},
        ).first()
    try:
        with hash_slots:
            hasher.verify(row.passhash if row else dummy, body.password)
    except VerificationError:
        raise HTTPException(401, "Check your username and password.") from None
    with engine.begin() as db:
        if (
            not row
            or not db.execute(
                text(
                    "UPDATE accounts SET passhash=passhash WHERE id=:id AND passhash=:h"
                ),
                {"id": row.id, "h": row.passhash},
            ).rowcount
        ):
            raise HTTPException(401, "Sign in again.")
        start_session(db, request, response, row.id)
    return {"ok": True}


@router.post("/auth/recover")
def recover(body: Reset, request: Request, response: Response):
    new = secrets.token_urlsafe(24)
    with hash_slots:
        password = hasher.hash(body.password)
    with engine.begin() as db:
        user = db.execute(
            text("""UPDATE accounts SET passhash=:password,recovery=:new
        WHERE username=:name AND recovery=:old RETURNING id"""),
            {
                "password": password,
                "old": digest(body.recovery.strip()),
                "name": body.username,
                "new": digest(new),
            },
        ).scalar()
        if not user:
            raise HTTPException(400, "Check your username and recovery code.")
        db.execute(text("DELETE FROM sessions WHERE owner=:id"), {"id": user})
        start_session(db, request, response, user)
    return {"recovery": new}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    with engine.begin() as db:
        db.execute(
            text("DELETE FROM sessions WHERE digest=:digest"),
            {"digest": session_id(request)},
        )
    response.delete_cookie(
        settings.COOKIE, path="/", secure=settings.HOSTED, httponly=True, samesite="lax"
    )
    return {"ok": True}


class StoredPaper(Paper):
    @model_validator(mode="after")
    def validate_source(self):
        if not re.fullmatch(
            r"(?:[\w.-]+/\d{7}|\d{4}\.\d{4,5})", self.id
        ) or not re.fullmatch(
            r"https://arxiv\.org/abs/" + re.escape(self.id) + r"(?:v\d+)?", self.url
        ):
            raise ValueError("Invalid arXiv link")
        if (
            self.source != "arXiv"
            or self.group not in SUBJECTS
            or self.category != SUBJECTS[self.group][0]
        ):
            raise ValueError("Invalid collection")
        if (
            len(self.model_dump_json().encode()) > 96000
            or len(self.title) > 1500
            or len(self.abstract) > 16000
        ):
            raise ValueError("Paper too large")
        return self


class PaperId(Body):
    id: str = Field(min_length=1, max_length=100)
    revision: int = Field(ge=1)


class Note(PaperId):
    note: str = Field(max_length=6000)


@router.get("/library")
def library(owner: str = Depends(require)):
    with engine.connect() as db:
        rows = db.execute(
            text(
                "SELECT record,note,revision FROM papers WHERE owner=:owner ORDER BY saved_at DESC"
            ),
            {"owner": owner},
        )
        return {
            "items": [
                {**json.loads(r.record), "note": r.note, "revision": r.revision}
                for r in rows
            ]
        }


class Copy(Body):
    items: list[StoredPaper] = Field(min_length=1, max_length=30)


def save_batch(items, owner):
    with engine.begin() as db:
        # Serialize concurrent inserts by the same account when checking its paper limit.
        db.execute(
            text("UPDATE accounts SET username=username WHERE id=:owner"),
            {"owner": owner},
        )
        existing = set(
            db.execute(
                text("SELECT paper_id FROM papers WHERE owner=:owner"), {"owner": owner}
            ).scalars()
        )
        if len(existing | {p.id for p in items}) > 250:
            raise HTTPException(
                409, "The list can hold 250 papers. Remove some before copying more."
            )
        db.execute(
            text("""INSERT INTO papers(owner,paper_id,record,saved_at) VALUES(:owner,:paper,:body,:now)
           ON CONFLICT(owner,paper_id) DO NOTHING"""),
            [
                {
                    "owner": owner,
                    "paper": p.id,
                    "body": p.model_dump_json(),
                    "now": time.time_ns(),
                }
                for p in items
            ],
        )
    return {"ok": True}


@router.post("/library/save")
def save(paper: StoredPaper, owner: str = Depends(require)):
    return save_batch([paper], owner)


@router.post("/library/copy")
def copy(body: Copy, owner: str = Depends(require)):
    return save_batch(body.items, owner)


def change(sql, params):
    with engine.begin() as db:
        if (
            db.execute(
                text(
                    sql + " WHERE owner=:owner AND paper_id=:id AND revision=:revision"
                ),
                params,
            ).rowcount
            != 1
        ):
            raise HTTPException(
                409, "This paper changed or was removed. Refresh before editing again."
            )
    return {"ok": True}


@router.post("/library/note")
def update_note(body: Note, owner: str = Depends(require)):
    return change(
        "UPDATE papers SET note=:note,revision=revision+1",
        {"owner": owner, **body.model_dump()},
    )


@router.post("/library/remove")
def remove(body: PaperId, owner: str = Depends(require)):
    return change("DELETE FROM papers", {"owner": owner, **body.model_dump()})
