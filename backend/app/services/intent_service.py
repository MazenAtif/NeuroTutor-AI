import joblib
import numpy as np

from backend.app.core.config import Settings

from backend.app.services.embedding_service import (
    EmbeddingService
)

from backend.app.schemas.intent_schema import (
    IntentResponse,
    IntentType
)


class IntentService:

    def __init__(
        self,
        settings: Settings,
        embedding_service: EmbeddingService
    ):

        self.settings = settings
        self.embedding_service = embedding_service

        self.threshold = settings.CONFIDENCE_THRESHOLD

        self._load_model()

    def _load_model(self) -> None:

        model_path = self.settings.INTENT_MODEL_PATH

        if not model_path.is_file():

            raise FileNotFoundError(
                f"Intent model not found: {model_path}"
            )

        bundle = joblib.load(model_path)

        self.char_model = bundle["char_model"]

        self.char_vectorizer = bundle["char_vectorizer"]

        self.embedding_classifier = bundle[
            "embedding_classifier"
        ]

        self.label_encoder = bundle["label_encoder"]

        self.weights = np.asarray(
            bundle["weights"],
            dtype=np.float64
        )

        self.version = bundle["version"]

        trained_embedding_model = bundle[
            "embedding_model_name"
        ]

        if (
            trained_embedding_model
            != self.settings.INTENT_EMBEDDING_MODEL
        ):

            raise ValueError(
                "Embedding model does not match "
                "the model used during training."
            )

        if not np.array_equal(
            self.char_model.classes_,
            self.embedding_classifier.classes_
        ):

            raise ValueError(
                "Classifier classes are not aligned."
            )

        if (
            self.weights.shape != (2,)
            or not np.isfinite(self.weights).all()
            or np.any(self.weights < 0)
            or not np.isclose(self.weights.sum(), 1)
        ):

            raise ValueError("Invalid ensemble weights.")

    async def predict(
        self,
        text: str
    ) -> IntentResponse:

        text = text.strip()

        if not text:

            raise ValueError(
                "Input text cannot be empty."
            )

        # Character TF-IDF Features

        char_features = self.char_vectorizer.transform(
            [text]
        )

        # Semantic Features

        semantic_features = (
            await self.embedding_service.embed_intent(
                text
            )
        )

        # Validate embedding dimensions

        expected_features = (
            self.embedding_classifier.n_features_in_
        )

        if semantic_features.shape != (1, expected_features):

            raise ValueError(
                "Unexpected embedding dimensions."
            )

        # Character MLP Prediction

        char_probs = self.char_model.predict_proba(
            char_features
        )[0].astype(np.float64)

        # Semantic MLP Prediction

        semantic_probs = (
            self.embedding_classifier.predict_proba(
                semantic_features
            )[0].astype(np.float64)
        )

        # Weighted Soft Voting

        probabilities = (
            self.weights[0] * char_probs
            + self.weights[1] * semantic_probs
        )

        probabilities /= probabilities.sum()

        # Decode class labels

        labels = self.label_encoder.inverse_transform(
            self.char_model.classes_
        )

        best_index = int(np.argmax(probabilities))

        predicted_intent = IntentType(
            labels[best_index]
        )

        confidence = float(
            probabilities[best_index]
        )

        # Convert probabilities to dictionary

        probability_map = {
            str(label): float(prob)
            for label, prob in zip(
                labels,
                probabilities
            )
        }

        return IntentResponse(
            intent=predicted_intent,
            confidence=confidence,
            probabilities=probability_map,
            requires_fallback=(
                confidence < self.threshold
            )
        )