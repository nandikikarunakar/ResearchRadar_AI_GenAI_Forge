"""Optional local Gemini verification. Only the app server handles the secret."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

base = "http://127.0.0.1:8000/api/"
client = build_opener(ProxyHandler({}))


def api(path, body=None):
    req = Request(
        base + path,
        data=json.dumps(body).encode() if body else None,
        headers={"X-ResearchRadar": "1", "Content-Type": "application/json"},
    )
    with client.open(req, timeout=70) as r:
        return json.load(r)


def verify():
    if not api("health")["gemini_configured"]:
        raise SystemExit(
            "BLOCKED - Configure a fresh Gemini key in backend/.env and restart ResearchRadar."
        )
    if (
        input(
            "Send one public arXiv abstract for four Gemini requests? This may incur charges. Type YES to proceed. "
        )
        != "YES"
    ):
        raise SystemExit("NOT TESTED")
    item = api("research/picks")["items"][0]
    paper = {key: item[key] for key in ["title", "abstract"]}
    print("Paper", paper["title"])
    for action, keys, points in [
        (
            "understand",
            "simple problem method findings applications limitations relevance takeaways glossary",
            "takeaways",
        ),
        (
            "summarize",
            "sentence points problem solution terminology applications",
            "points",
        ),
    ]:
        obj = api("ai/" + action, paper)
        if not all(obj.get(k) for k in keys.split()) or len(obj[points]) != 5:
            raise SystemExit("FAIL - incomplete " + action)
        print("PASS", action, "structure")
    history = []
    for question in [
        "What problem does this research address?",
        "How does the method address that problem?",
    ]:
        response = api("ai/chat", dict(paper, question=question, history=history))
        if not response.get("answer", "").strip():
            raise SystemExit("FAIL - empty chat response")
        history += [
            dict(role="user", text=question),
            dict(role="assistant", text=response["answer"]),
        ]
    print(
        "PASS - Chat and follow-up returned text. Review the answers against the abstract in the app."
    )


if __name__ == "__main__":
    try:
        verify()
    except HTTPError as e:
        raise SystemExit(
            f"BLOCKED - request returned HTTP {e.code}. Check the app and provider settings."
        )
    except (URLError, TimeoutError, OSError):
        raise SystemExit(
            "BLOCKED - Start ResearchRadar and check the network connection."
        )
    except (ValueError, KeyError, IndexError, TypeError):
        raise SystemExit("FAIL - unexpected response format or missing paper.")
