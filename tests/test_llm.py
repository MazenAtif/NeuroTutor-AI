import asyncio
import json
import time

from backend.app.core.config import get_settings
from backend.app.services.llm_service import LLMService


async def main():

    settings = get_settings()

    llm = LLMService(settings)

    print("=" * 55)
    print("NeuroTutor LLM Service Test")
    print("=" * 55)

    # Test 1: Health Check

    status = await llm.health_check()

    print("\nModel:", settings.LLM_MODEL)
    print("Model Available:", status)

    if not status:
        print("Ollama or model unavailable.")
        return

    # Test 2: Text Generation

    print("\nTesting Text Generation...\n")

    start = time.perf_counter()

    response = await llm.generate(
        system_prompt=(
            "You are a university deep learning tutor. "
            "Explain concepts clearly and accurately."
        ),
        prompt=(
            "Explain the difference between CNN and RNN "
            "in exactly three short bullet points."
        )
    )

    duration = time.perf_counter() - start

    print(response)

    print(f"\nResponse Time: {duration:.2f} seconds")

    # Test 3: JSON Generation

    print("\n" + "=" * 55)
    print("Testing JSON Generation")
    print("=" * 55)

    response = await llm.generate(
        system_prompt=(
            "You are an examination generator. "
            "Return valid JSON only."
        ),
        prompt="""
        Generate one easy MCQ about neural networks.

        Return a JSON object with these keys:
        - question: string
        - options: array of four strings
        - correct_answer: one of the options
        - difficulty: easy
        """,
        temperature=0,
        json_mode=True
    )

    question = json.loads(response)

    print(json.dumps(question, indent=4))

    assert isinstance(question["question"], str)
    assert isinstance(question["options"], list)
    assert len(question["options"]) == 4
    assert question["correct_answer"] in question["options"]
    assert question["difficulty"] == "easy"

    print("\nAll LLM service tests passed!")


if __name__ == "__main__":
    asyncio.run(main())