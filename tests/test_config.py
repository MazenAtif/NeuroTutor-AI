from backend.app.core.config import get_settings


def test_settings():

    settings = get_settings()

    print("=" * 55)
    print("NeuroTutor Configuration Test")
    print("=" * 55)

    print("\nApplication Settings")

    print("App Name:", settings.APP_NAME)
    print("Version:", settings.APP_VERSION)
    print("Debug:", settings.DEBUG)

    print("\nProject Paths")

    print("Base Directory:", settings.BASE_DIR)
    print("Storage:", settings.STORAGE_DIR)
    print("Artifacts:", settings.ARTIFACTS_DIR)
    print("Database:", settings.DATABASE_PATH)

    print("\nAI Models")

    print("LLM:", settings.LLM_MODEL)
    print("Intent Embedding:", settings.INTENT_EMBEDDING_MODEL)
    print("RAG Embedding:", settings.RAG_EMBEDDING_MODEL)

    print("\nIntent Classifier")

    print("Model Path:", settings.INTENT_MODEL_PATH)
    print("Model Exists:", settings.INTENT_MODEL_PATH.is_file())

    print("\nRAG Settings")

    print("Chunk Size:", settings.CHUNK_SIZE)
    print("Overlap:", settings.CHUNK_OVERLAP)
    print("Top K:", settings.TOP_K)

    assert settings.INTENT_MODEL_PATH.is_file()
    assert settings.CHUNK_OVERLAP < settings.CHUNK_SIZE
    assert settings is get_settings()

    print("\nAll configuration tests passed!")


if __name__ == "__main__":
    test_settings()