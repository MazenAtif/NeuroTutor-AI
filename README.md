# NeuroTutor AI

NeuroTutor AI is a local study assistant for English lecture notes. Upload a PDF to ask questions, summarize a lecture, compare concepts, or take an adaptive multiple-choice quiz. The app cites lecture pages when available and saves conversations and completed quizzes for each student profile.

## Install from GitHub

Use **64-bit Python 3.12** and [Ollama](https://ollama.com/download). The application uses SQLite and local Qdrant storage. No separate database server, Docker container, API key, or model training is required.

Download and extract the repository ZIP, or use **Code → Local → HTTPS** on GitHub to copy the repository URL and run `git clone` with that URL. Open a terminal in the extracted or cloned folder containing `start.ps1` and `requirements.txt`.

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

```text
Streamlit -> FastAPI -> Controllers -> SQLAlchemy -> SQLite
                             |
                         LangGraph
                             |
              +--------------+---------------+
              |                              |
         General chat                  Study requests
              |                              |
             Qwen                    Intent classifier
                                             |
                              +--------------+-------------+
                              |                            |
                     Explain, summarize,              Adaptive quiz
                         or compare                        |
                              |                            |
                              +---- Lecture retrieval -----+
                                             |
                                    Qdrant and Qwen
```

### Intent classification

A separate route handles greetings and questions about the assistant. For study requests, two neural networks classify the student's intent as `explain`, `summarize`, `compare`, or `quiz`. Both classifiers were trained on English examples generated for this project.

| Classifier | Input representation | Layer sizes |
| --- | --- | --- |
| Character-based MLP | Character TF-IDF | 2771 → 128 → 64 → 4 |
| Embedding-based MLP | MiniLM embeddings | 384 → 128 → 64 → 4 |

The ensemble combines the class probabilities using **soft voting**. When confidence falls below the configured threshold, Qwen helps select the study route. The two classifiers have **421,128 trainable parameters** in total. The project uses pretrained MiniLM for embeddings and pretrained Qwen for generation without fine-tuning either model.

The ensemble achieved **91.33% validation accuracy** and **90% accuracy on 40 additional examples**. These figures measure intent classification. Answer quality and citation accuracy require separate evaluation.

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

## Before publishing

Include `backend/.env.example`, all four requirements files and `ml/artifacts/intent_ensemble_v2.joblib`. The trained model is required at startup. Do not commit `backend/.env`, virtual environments, personal PDFs, database files or local indexes. Inspect notebook outputs for private data before publishing.

