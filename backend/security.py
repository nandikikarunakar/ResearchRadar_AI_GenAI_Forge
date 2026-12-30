import os
import time
from collections import OrderedDict

import settings
from database import engine
from fastapi import HTTPException, Request
from pydantic import ValidationError
from routes.accounts import identity
from services.gemini import Context, Question
from sqlalchemy import text

# One Uvicorn process. The durable daily budgets below also apply across restarts.
windows = OrderedDict()


def limited(ip, group, limit):
    slot = int(time.time() // 60)
    key = (ip, group, slot)
    windows[key] = windows.get(key, 0) + 1
    if len(windows) > 10000:
        windows.popitem(last=False)
    return windows[key] > limit


async def budget(request: Request):
    from starlette.concurrency import run_in_threadpool

    try:
        schema = Question if request.url.path.endswith("/chat") else Context
        schema.model_validate(await request.json())
    except (ValidationError, ValueError):
        return  # The route validator will return 422 without charging a request.
    await run_in_threadpool(charge, request)


def charge(request):
    user = identity(request)
    if settings.HOSTED and not user:
        raise HTTPException(401, "Sign in to use the research tutor.")
    if not os.getenv("GEMINI_API_KEY", "").strip():
        if settings.HOSTED:
            raise HTTPException(503, "The site owner has not enabled Gemini yet.")
        return
    day = int(time.time() // 86400)
    with engine.begin() as db:
        for who, cap in (
            ("site", settings.SITE),
            (user["id"] if user else "local", settings.DAILY),
        ):
            used = db.execute(
                text("""INSERT INTO daily_requests(scope,day,used) VALUES(:who,:day,1)
            ON CONFLICT(scope,day) DO UPDATE SET used=daily_requests.used+1
            WHERE daily_requests.used<:cap RETURNING used"""),
                {"who": who, "day": day, "cap": cap},
            ).scalar()
            if not used:
                raise HTTPException(
                    429,
                    "Daily AI request limit reached. It resets at 5:30 AM IST (00:00 UTC).",
                )
            if used == 1 and who == "site":
                db.execute(
                    text("DELETE FROM daily_requests WHERE day<:day"), {"day": day - 7}
                )
