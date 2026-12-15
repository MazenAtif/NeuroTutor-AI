import re

from langchain_core.messages import HumanMessage


def is_general(text: str) -> bool:
    words = re.sub(r"[^\w]+", " ", text.casefold()).strip()
    return bool(re.fullmatch(
        r"(?:(?:hi+|hey+|hello+|good (?:morning|afternoon|evening))"
        r"(?: there| neurotutor(?: ai)?)?(?: |$))?"
        r"(?:how are you(?: doing)?|who are you|what can you do(?: for me)?|"
        r"what is your name|what s your name|introduce yourself|how can you help me|"
        r"thanks(?: a lot)?|thank you(?: very much)?|bye|goodbye|help)?", words
    ) and words)


async def general_reply(state, llm):
    text = state["question"].strip()
    answer = await llm.generate(
        prompt=text,
        system_prompt=(
            "You are NeuroTutor AI, a friendly study assistant. Respond naturally "
            "to the user's greeting, thanks, farewell or question about yourself "
            "in one or two short English sentences. Introduce yourself on greetings. "
            "You can explain, summarize, compare and give interactive quizzes based "
            "on uploaded PDF lectures. Do not invent other abilities. "
            + ("A lecture is selected." if state.get("document_id")
               else "No lecture selected. On greetings invite them to upload a PDF.")
        ),
        temperature=0.3,
    )
    return {"intent": "general_chat", "confidence": None, "requires_fallback": False,
            "answer": answer, "sources": [], "history": [],
            "messages": [HumanMessage(content=text)]}
