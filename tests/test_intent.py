import asyncio
import time

from backend.app.core.config import get_settings

from backend.app.services.embedding_service import (
    EmbeddingService
)

from backend.app.services.intent_service import (
    IntentService
)


async def main():

    settings = get_settings()

    embedding_service = EmbeddingService(
        settings=settings
    )

    intent_service = IntentService(
        settings=settings,
        embedding_service=embedding_service
    )

    print("=" * 60)
    print("NeuroTutor Intent Classification Test")
    print("=" * 60)

    print("\nModel Version:", intent_service.version)

    print(
        "Confidence Threshold:",
        settings.CONFIDENCE_THRESHOLD
    )

    test_cases = [

        ("Explain CNN to me", "explain"),

        ("Summarize this lecture", "summarize"),

        ("Quiz me on deep learning", "quiz"),

        ("Compare CNN and RNN", "compare"),

        ("I don't understand backpropagation", "explain"),

        ("Generate 10 multiple choice questions", "quiz"),

        ("Give me the main points of this PDF", "summarize"),

        ("What is the difference between AI and ML?", "compare"),

        ("How does a computer recognize an image?", "explain"),

        ("Act as my examiner for the next ten minutes", "quiz")
    ]

    correct = 0
    fallback_count = 0

    for text, expected in test_cases:

        start = time.perf_counter()

        result = await intent_service.predict(text)

        duration = time.perf_counter() - start

        predicted = result.intent.value

        is_correct = predicted == expected

        correct += int(is_correct)

        fallback_count += int(result.requires_fallback)

        print("\n" + "-" * 60)

        print("Input:", text)
        print("Expected:", expected)
        print("Predicted:", predicted)
        print(f"Confidence: {result.confidence:.2%}")
        print("Fallback:", result.requires_fallback)
        print("Correct:", is_correct)
        print(f"Time: {duration:.3f}s")

        print("\nProbabilities:")

        for label, probability in result.probabilities.items():

            print(
                f"  {label:<12} {probability:.2%}"
            )

        assert len(result.probabilities) == 4

        assert abs(
            sum(result.probabilities.values()) - 1
        ) < 1e-6

        assert result.requires_fallback == (
            result.confidence < settings.CONFIDENCE_THRESHOLD
        )

    print("\n" + "=" * 60)

    print("SUMMARY")

    print(
        f"Correct Predictions: {correct}/{len(test_cases)}"
    )

    print(
        f"Accuracy: {correct / len(test_cases):.2%}"
    )

    print(
        f"Fallback Requests: {fallback_count}"
    )

    print("\nIntent service integration checks passed!")


if __name__ == "__main__":
    asyncio.run(main())