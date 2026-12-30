from fastapi import APIRouter
from services.gemini import Answer, Context, Explanation, Question, Summary, generate

router = APIRouter()


@router.post("/understand")
async def understand(paper: Context) -> Explanation:
    return await generate(paper, Explanation)


@router.post("/summarize")
async def summarize(paper: Context) -> Summary:
    return await generate(paper, Summary)


@router.post("/chat")
async def chat(request: Question) -> Answer:
    return await generate(request, Answer)
