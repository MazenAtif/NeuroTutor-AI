"""Generate NeuroTutor's English intent dataset. Run with Python 3.10+."""
import csv
import random
import re
from collections import Counter
from pathlib import Path

SEED = 42
DEST = Path(__file__).resolve().parent / "datasets"
TOPICS = [
    "convolutional neural networks", "recurrent neural networks",
    "gradient descent", "backpropagation", "attention mechanisms",
    "transformers", "transfer learning", "batch normalization",
    "dropout", "activation functions", "autoencoders", "GANs",
    "word embeddings", "LSTMs", "regularization", "pooling",
    "loss functions", "optimizers", "data augmentation", "overfitting",
    "CNNs", "RNNs", "deep learning", "neural networks", "self-attention",
]
PAIRS = [
    ("CNNs", "RNNs"), ("LSTMs", "GRUs"), ("ReLU", "sigmoid"),
    ("Adam", "SGD"), ("dropout", "batch normalization"),
    ("max pooling", "average pooling"), ("precision", "recall"),
    ("training loss", "validation loss"), ("overfitting", "underfitting"),
    ("L1 regularization", "L2 regularization"), ("GANs", "VAEs"),
    ("encoders", "decoders"), ("classification", "regression"),
    ("supervised learning", "unsupervised learning"), ("bias", "variance"),
    ("fine-tuning", "feature extraction"), ("tanh", "ReLU"),
    ("a batch", "an epoch"), ("attention", "self-attention"),
    ("transformers", "RNNs"), ("softmax", "sigmoid"),
    ("gradient descent", "stochastic gradient descent"),
    ("padding", "striding"), ("MSE", "MAE"), ("a perceptron", "an MLP"),
]

# Each row is a separate wording pattern. Each pattern has 25 examples.
# Keep related phrasings together and split BEFORE filling in topics.
PATTERNS = {
    "explain": {
        "train": [
            "Explain {a} in plain English.",
            "Can you explain the idea behind {a}?",
            "Walk me through {a} step by step.",
            "Help me understand {a}.",
            "I don't understand {a} yet.",
            "Teach me the basics of {a}.",
            "What does the term {a} mean?",
            "Give me an intuitive example of {a}.",
            "Could you illustrate {a} with a real application?",
            "Why do we need {a}?",
            "How would you describe {a} to a beginner?",
            "Break down the concept of {a} for me.",
            "Show me how {a} works in practice.",
            "I'm confused about the part on {a}.",
        ],
        "validation": [
            "Give me a detailed explanation of {a}.",
            "What is the intuition behind {a}?",
            "Can you clarify the section on {a}?",
        ],
        "test": [
            "How would you introduce {a} to someone new?",
            "Use an analogy to make sense of {a}.",
            "What problem does the use of {a} solve?",
        ],
    },
    "summarize": {
        "train": [
            "Summarize the lecture on {a}.",
            "Can you summarize {a} in five lines?",
            "Give me a short summary of {a}.",
            "List the key points from the slides on {a}.",
            "What are the main takeaways from {a}?",
            "Condense my notes on {a} into one paragraph.",
            "Give me a quick recap of {a}.",
            "Recap the chapter on {a} for me.",
            "Create brief revision notes on {a}.",
            "Outline the main ideas in the section on {a}.",
            "Turn the material on {a} into bullet points.",
            "Give me a concise overview of {a}.",
            "Shorten the reading on {a}.",
            "Extract the highlights of the lesson on {a}.",
        ],
        "validation": [
            "Boil the lecture on {a} down to three ideas.",
            "What should I remember from the chapter on {a}?",
            "Give me the essentials of {a} in one minute.",
        ],
        "test": [
            "I only have a minute. What's the gist of {a}?",
            "Make a one-page cheat sheet for {a}.",
            "Trim the slides on {a} to the most important facts.",
        ],
    },
    "quiz": {
        "train": [
            "Quiz me on {a}.",
            "Create a short quiz about {a}.",
            "Test my knowledge of {a}.",
            "Give me a practice test on {a}.",
            "Ask me five questions about {a}.",
            "Generate multiple choice questions on {a}.",
            "Make a mock exam covering {a}.",
            "Check my understanding of {a}.",
            "Can I practice {a} with some MCQs?",
            "Give me a true or false exercise on {a}.",
            "Challenge me with a hard question on {a}.",
            "Prepare a set of exam questions about {a}.",
            "Ask me about {a} one question at a time.",
            "I want to test myself on {a}.",
        ],
        "validation": [
            "Set a timed assessment on {a}.",
            "Can you evaluate what I know about {a}?",
            "Write three problems on {a} for me to solve.",
        ],
        "test": [
            "Let's do a round of MCQs on {a}.",
            "Find out how much I learned about {a}.",
            "Give me a fill-in-the-blank task about {a}.",
        ],
    },
    "compare": {
        "train": [
            "Compare {a} and {b}.",
            "Can you compare {a} with {b} in a table?",
            "What is the difference between {a} and {b}?",
            "List the differences between {a} and {b}.",
            "How does {a} differ from {b}?",
            "Contrast {a} with {b}.",
            "Show me {a} and {b} side by side.",
            "What do {a} and {b} have in common?",
            "How are {a} and {b} similar?",
            "When should I choose {a} over {b}?",
            "{a} vs {b}: which one should I use?",
            "Explain the trade-offs between {a} and {b}.",
            "Give me a comparison of {a} and {b}.",
            "What are the pros and cons of {a} versus {b}?",
        ],
        "validation": [
            "How can I tell {a} apart from {b}?",
            "Where do {a} and {b} overlap?",
            "Distinguish between {a} and {b} using examples.",
        ],
        "test": [
            "What sets {a} apart from {b}?",
            "Is {a} the same thing as {b}?",
            "Why would someone use {a} instead of {b}?",
        ],
    },
}

def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()

def generate():
    rng = random.Random(SEED)
    rows = []
    seen_text, seen_patterns = set(), set()
    for split, expected in [("train", 350), ("validation", 75), ("test", 75)]:
        batch = []
        for intent, groups in PATTERNS.items():
            slots = PAIRS if intent == "compare" else [(t, "") for t in TOPICS]
            for pattern in groups[split]:
                key = normalize(pattern)
                if key in seen_patterns:
                    raise ValueError(f"Repeated pattern: {pattern}")
                seen_patterns.add(key)
                for a, b in slots:
                    text = pattern.format(a=a, b=b)
                    key = normalize(text)
                    if key in seen_text:
                        raise ValueError(f"Duplicate: {text}")
                    seen_text.add(key)
                    batch.append((text, intent, split))
        counts = Counter(row[1] for row in batch)
        if counts != {label: expected for label in PATTERNS}:
            raise ValueError(f"Invalid counts: {counts}")
        rng.shuffle(batch)
        rows.extend(batch)
        print(f"{split}: {len(batch)} rows, {expected} per intent")
    return rows

if __name__ == "__main__":
    rows = generate()
    DEST.mkdir(parents=True, exist_ok=True)
    path = DEST / "intents.csv"
    # Exclusive creation protects any manual edits from accidental overwrites.
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["text", "intent", "split"])
        writer.writerows(rows)
    print(f"Saved {len(rows)} unique examples to {path}")
