# NeuroTutor AI

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB) ![FastAPI](https://img.shields.io/badge/API-FastAPI-009688) ![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B) ![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-214B47) ![Qdrant](https://img.shields.io/badge/Search-Qdrant-B12D52) ![Ollama](https://img.shields.io/badge/Local_inference-Ollama-343841)

**Turn an English lecture PDF into a study session.** Ask a question, check the cited page, then take a quiz that adjusts its difficulty after each answer. NeuroTutor runs locally with Qwen 2.5 and MiniLM through Ollama.

[Installation](#install-from-github) · [Architecture](#how-it-works) · [Model results](#model-results) · [Training notebook](ml/notebooks/intent_classification.ipynb)

![Study room showing a question about hierarchical features and a reference to page 3](docs/media/study.png)

| Adaptive quiz | Learning dashboard |
| --- | --- |
| ![Multiple-choice question with four answer buttons](docs/media/quiz.png) | ![Dashboard showing accuracy and recent quiz scores](docs/media/dashboard.png) |
| Answer one question at a time and review the explanation. | Track accuracy across completed quizzes and revisit recent results. |

*Screenshots show the Streamlit interface with simulated responses and sample student data. The classifier results below come from the training experiments.*

## Install from GitHub

Use **64-bit Python 3.12** and [Ollama](https://ollama.com/download). The application uses SQLite and local Qdrant storage. No separate database server, Docker container, API key, or model training is required.

Clone the repository, then run the setup commands from its root directory.

```bash
git clone https://github.com/MazenAtif/NeuroTutor-AI.git
cd NeuroTutor-AI
```

### 1. Prepare Ollama

Start Ollama. On Linux, run `ollama serve` in a separate terminal if the service is not running. Download each missing model once.

```sh
ollama pull qwen2.5:3b
ollama pull all-minilm:22m
ollama list
```

The two models take approximately 2 GB of downloads, in addition to Ollama and Python packages. The default Ollama address is `http://localhost:11434`.

### 2. Install the application

The root `requirements.txt` includes both the backend and frontend. Use one virtual environment for both. The commands below use its Python executable directly, so activation is optional.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
```

If `py` is unavailable, use `python` after confirming that `python --version` reports Python 3.12.

**macOS or Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
test -f backend/.env || cp backend/.env.example backend/.env
```

The default configuration uses the models listed above. Keep `INTENT_EMBEDDING_MODEL` aligned with the trained classifier. The required file is `ml/artifacts/intent_ensemble_v2.joblib`. Only load model files from a trusted source.

### 3. Start NeuroTutor

**Windows** — Run this command from the project root each time you start the app.

```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

The launcher prefers `.venv`. On the original laptop, if `.venv` is absent, it uses the existing `agentic_ai` and `base` environments under `$HOME\anaconda3`. If Streamlit asks for an email, press Enter to skip it.

**macOS or Linux** — Open two terminals in the project root. Start FastAPI in the first.

```bash
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Once the backend is ready, start Streamlit in the second.

```bash
.venv/bin/python -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

Keep the terminals open and visit [NeuroTutor AI](http://127.0.0.1:8501). The backend creates the database and storage directories on first launch. A fresh clone has no student profiles or lecture index. Bring an English PDF with selectable text.

| Service | Local address |
| --- | --- |
| Student interface | [Streamlit](http://127.0.0.1:8501) |
| Interactive API documentation | [Swagger UI](http://127.0.0.1:8000/docs) |
| Backend status | [Health check](http://127.0.0.1:8000/health) |

Press `Ctrl+C` in each running terminal to stop the app. On subsequent launches, start Ollama and repeat step 3. Reinstall dependencies only when the environment or requirements change.

## Try your first lecture

1. In the sidebar, select **Create a profile** and enter your name, or select an existing profile.
2. Open **Study**. You can say `Hi` or ask `What can you do?` before uploading a lecture.
3. Under **Upload lecture**, select an English PDF with selectable text, up to 32 MiB, and click **Index lecture**. Try `storage/documents/Lecture1.pdf` if available.
4. Check the **Lecture** selection. Try these prompts one at a time.

```text
What is deep learning?
Summarize this lecture.
Compare CNN and RNN.
```

5. Set **Questions per quiz** and click **Start quiz**. Choose A, B, C, or D for each question. The difficulty changes based on your answers.
6. Open **Quiz history** to review your answers and explanations. The **Dashboard** shows your progress. Overall accuracy is the number of correct answers divided by the total number of questions across completed quizzes.

## How it works

```mermaid
flowchart TD
    UI[Streamlit] --> API[FastAPI controllers]
    API --> DB[(SQLite via SQLAlchemy)]
    API -->|Upload PDF| PDF[PyMuPDF and page-aware chunking]
    PDF --> EMB[MiniLM embeddings] --> V[(Qdrant)]
    API -->|Ask a question| G[LangGraph tutor]
    G -->|Greeting| L[Qwen 2.5 via Ollama]
    G -->|Study request| C[Two MLPs with soft voting]
    C -->|Low confidence| F[Qwen intent fallback]
    C -->|High confidence| R{Study route}
    F --> R
    R -->|Explain or compare| H[Hybrid retrieval]
    R -->|Summarize| S[Lecture sections]
    R -->|Quiz| Q[Adaptive quiz graph]
    Q --> H
    V --> H
    V --> S
    H --> L
    S --> L
```

Hybrid retrieval combines semantic similarity with TF-IDF keyword matching using **reciprocal rank fusion**. For example, a question about feature learning can match a passage by meaning while exact terms help prioritize relevant slide headings.

### Intent classification

A separate route handles greetings and questions about the assistant. For study requests, two neural networks classify the student's intent as `explain`, `summarize`, `compare`, or `quiz`. Both classifiers were trained on English examples generated for this project.

| Classifier | Input representation | Layer sizes |
| --- | --- | --- |
| Character-based MLP | Character TF-IDF | 2771 → 128 → 64 → 4 |
| Embedding-based MLP | MiniLM embeddings | 384 → 128 → 64 → 4 |

The ensemble combines the class probabilities using **soft voting**. When confidence falls below the configured threshold, Qwen helps select the study route. The two classifiers have **421,128 trainable parameters** in total. The project uses pretrained MiniLM for embeddings and pretrained Qwen for generation without fine-tuning either model.

### Model results

The dataset contains 2,000 generated requests across four intents. The table compares the models on the same 300 validation examples, with 75 examples per class.

| Model | Validation accuracy | Macro F1 | Validation loss |
| --- | ---: | ---: | ---: |
| Word TF-IDF + MLP | 59.00% | 0.5264 | 0.9042 |
| Character TF-IDF + MLP | 89.67% | 0.8941 | 0.3872 |
| MiniLM + MLP | 85.33% | 0.8506 | 0.3059 |
| **Soft voting ensemble** | **91.33%** | **0.9110** | **0.2914** |

![Validation confusion matrix for the ensemble](ml/evaluation/ensemble_confusion_matrix.png)

The ensemble classified **274 of 300** validation requests correctly. Its main error was routing 25 explanation requests to summarization. On a separate [40-prompt evaluation](ml/evaluation/ensemble_evaluation.csv), it classified 36 correctly.

These scores measure intent routing on generated examples. They do not establish how accurately the system answers lecture questions or cites evidence.

[Compare all experiments](ml/evaluation/all_experiments.png) · [View metrics as CSV](ml/evaluation/final_comparison.csv) · [Inspect the dataset generator](ml/generate_dataset.py)

### Retrieval-augmented generation

1. PyMuPDF extracts text from each page. The chunking service splits it into passages and retains the source filename and page number.
2. MiniLM converts passages into vectors. Qdrant stores them locally. A file hash helps avoid indexing identical content twice.
3. Hybrid search combines semantic similarity with keyword matching. Qwen uses retrieved passages to answer questions and cite sources. The assistant can decline to answer when the lecture lacks sufficient evidence.
4. LangGraph routes requests and manages quiz interruptions. It pauses for each student choice, grades the answer, and adjusts the difficulty of the next question.

## Project structure

| Path | Purpose |
| --- | --- |
| `start.ps1` | Starts the backend and frontend |
| `backend/app/main.py` | Initializes FastAPI and shared AI services |
| `backend/app/routes/` | HTTP endpoints |
| `backend/app/schemas/` | Request validation and response formats |
| `backend/app/controllers/` | Application logic and persistence |
| `backend/app/agents/` | Tutor and quiz graphs |
| `backend/app/services/` | PDF extraction, indexing, retrieval, and generation |
| `backend/app/repositories/` | Database queries |
| `frontend/` | Streamlit views and API client |
| `ml/notebooks/intent_classification.ipynb` | Training and experiment comparisons |
| `ml/artifacts/intent_ensemble_v2.joblib` | Saved intent ensemble |
| `backend/.env` | Local configuration |
| `tests/` | Component and integration tests |

## What survives a restart?

SQLite stores profiles, messages, document metadata, and completed quiz results in `storage/neurotutor.db`. Qdrant keeps its index in `storage/indexes/qdrant`. Preserve both along with the trained model artifact. A normal restart requires no retraining or reindexing.

**Finish active quizzes before stopping the server.** LangGraph keeps unfinished quiz state in memory. Keep your original PDFs because the upload endpoint uses temporary files. Student profiles are intended for a local demo and have no password authentication.

## Troubleshooting

- **Connection refused.** Keep the launcher terminal open and check the [backend status](http://127.0.0.1:8000/health). If the backend responds but the interface is unavailable, run only the frontend command below.
- **Slow first response.** Ollama may need to load the model into memory. Before a demo, warm it up with `ollama run qwen2.5:3b "Hello"`.
- **Missing model.** Run only the command for the missing model. Downloads require internet access.

```powershell
ollama pull qwen2.5:3b
ollama pull all-minilm:22m
```

- **Qdrant storage lock.** Stop any other backend or test using the same local index. Run a single backend process.

### Manual startup on Windows

If you installed into `.venv`, run the following commands in separate PowerShell terminals from the repository root. Skip any service that is already running.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py --server.address 127.0.0.1 --server.port 8501
```

## Optional training notebook

The application loads the saved classifier directly. To explore the training experiments, install the notebook dependencies in the same environment. With the virtual environment activated, run these commands from the repository root.

```sh
python -m pip install -r ml/requirements.txt
python -m jupyter lab ml/notebooks/intent_classification.ipynb
```

Keep Ollama running for the embedding cells. Back up the saved classifier before rerunning export cells.
