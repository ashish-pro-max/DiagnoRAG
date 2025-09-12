# DiagnoRAG

A **Gen-powered medical report diagnosis** application (Retrieval-Augmented Generation) — upload medical reports (PDF / text), build a vector index, and get a concise, source-grounded *suggested* diagnosis.
**Important:** outputs are suggestions for informational/demo purposes — **not medical advice**.

---

## Demo / Live
* https://diagnorag.streamlit.app/

If you wanna skip Signup → Login credentials for demo purpose:

 For patient ->
  Username: testpatient    |    Password: test123
 
 For doctor ->
  Username: testdoc    |    Password: test@

---

## Tech stack

* **Backend:** Python, FastAPI, Uvicorn
* **RAG / LLM tooling:** LangChain-style pipeline, Google generative embeddings (Google AI), OpenAI GPT4.1
* **Vector DB:** Pinecone (serverless index)
* **Persistent DB:** MongoDB (user, reports, diagnosis history)
* **Frontend:** Streamlit (single `app.py`)
* **File processing:** PDF loader, recursive text splitter, optional OCR for image PDFs
* **Deployment:** Render (backend), Streamlit Cloud (frontend)

---

## What this project does

* **Patients**

  * Sign up / login
  * Upload medical reports (PDF, text)
  * Ask for a diagnosis (default prompt available)
  * Receive a concise suggested diagnosis with:

    * One-line probable diagnosis
    * Key findings (bullet points)
    * Recommended next steps (tests/treatments)
    * Source citations (which PDF/chunk the answer used)

* **Doctors**

  * Sign up / login (doctor role)
  * Search patient by username and view that patient's diagnosis history and sources

---

## Security & Disclaimer

* Passwords are hashed before saving to MongoDB.
* The app provides **suggestions only** and clearly labels outputs as **not medical advice**. Do not use this tool as a replacement for professional medical diagnosis or treatment.

---

## Repo layout

```
DiagnoRAG/
├─ client/                   # Streamlit frontend (client/app.py)
├─ server/                   # FastAPI backend
│  ├─ o/                     # authentication logic
│  ├─ reports/               # upload + vector-store ingestion routes
│  ├─ diagnosis/             # RAG query routes
│  ├─ config/                # DB and env config
│  ├─ utils/                 # hashing, helpers
│  └─ main.py                # FastAPI app entry
├─ uploaded_dir/             # where uploaded files are stored (local)
├─ requirements.txt
├─ README.md
└─ .env.example
```

---

## Quickstart (local)

1. Clone repo

```bash
git clone https://github.com/ashish-pro-max/DiagnoRAG.git
cd DiagnoRAG
```

2. Create & activate venv, install deps

```bash
python -m venv venv
# mac / linux
source venv/bin/activate
# windows
venv\Scripts\activate

pip install -r requirements.txt
```

3. Copy `.env.example` → `.env` and set values (see next section).

4. Run backend (development)

```bash
# from repo root (server/ is placed at server/)
uvicorn server.main:app --reload --port 8000
```

5. Run frontend (Streamlit)

```bash
cd client
streamlit run app.py
```

---

## Example `.env` (required keys)

Create a `.env` file in repo root or configure these in your deployment provider.

```
MONGODB_URI="mongodb+srv://<user>:<password>@cluster0.mongodb.net/?retryWrites=true&w=majority"
DB_NAME="medical_diagnosis"

PINECONE_API_KEY="pinecone-key"
PINECONE_ENV="us-east1-gcp"         # your Pinecone env (lowercase)
PINECONE_INDEX_NAME="medical-diagnosis"  # recommended lowercase

GOOGLE_API_KEY="your-google-ai-key"   # embeddings
GRO_API_KEY="your-gro-api-key"        # generative model (Gro/Gemini)

UPLOADED_DIR="./uploaded_dir"         # location to store uploads
EMBEDDING_MODEL="models/embedding/001" # example Google embedding model
```

> **Never commit `.env` or your `venv` to git.** Add them to `.gitignore`.

---

## Key backend endpoints

All endpoints prefix as defined in routes. Example base URL: `http://localhost:8000`

### Authentication

* `POST /signup`
  Body JSON: `{ "username": "...", "password": "...", "role": "patient" | "doctor" }`
* `GET /login` (HTTP Basic auth)
  Uses HTTP Basic credentials to authenticate.

### Reports

* `POST /reports/upload` (multipart/form-data)
  Auth: patient (HTTP Basic)
  Fields: `files` (list of files)
  Response: `{ "message": "uploaded and indexed", "doc_id": "<uuid>" }`

### Diagnosis

* `POST /diagnosis/from_report` (form-data)
  Auth: patient
  Fields: `doc_id` (string), `question` (string; optional; default provided)
  Response: `{ "diagnosis": "<text>", "sources": ["<pdf_name>"], ... }`

* `GET /diagnosis/by_patient_name?patient=<username>`
  Auth: doctor
  Returns a list of diagnosis records for that patient.

---

## How it works (high-level RAG flow)

1. **Upload** — PDF/text uploaded by patient is saved to `UPLOADED_DIR`.
2. **Extract & chunk** — PDF pages or text are split into chunks (e.g., 500 chars, overlap 50).
3. **Embed** — Each chunk is converted to vector embeddings (Google embedding model).
4. **Index** — Vectors and chunk metadata are upserted into Pinecone.
5. **Query** — When patient asks, their question is embedded and top-k chunks retrieved.
6. **Generate** — Retrieved chunks + question are fed to the LLM (Gro/Gemini) using a controlled prompt template to produce concise diagnosis + sources.
7. **Persist** — Diagnosis + metadata saved to MongoDB for history & doctor access.

---

## Prompting & safety measures

* The chain uses a strict prompt template that instructs the model to:

  * Use only provided context (chunks from patient's report)
  * Produce concise diagnosis (1–2 lines), key findings, recommended next steps
  * Explicitly label output as a *suggestion* and **not medical advice**
* Temperature is typically set low (e.g., `0.0`) for deterministic outputs in the medical demo.

---

## Deployment notes

* Backend (Render):

  * Ensure all env vars set on Render.
  * Uvicorn command: `uvicorn server.main:app --host 0.0.0.0 --port $PORT`

* Frontend (Streamlit Cloud):

  * Set the `API_URL` in frontend config to your deployed backend.
  * Add required secrets (if any) as Streamlit secrets or env vars.

* MongoDB Atlas: If you use Atlas, allow inbound IPs (or `0.0.0.0/0` for testing) and set the connection string correctly.

* Pinecone: Index names must be lowercase; dimension must match embedding model (e.g., 768).

---

## Contributing

Contributions welcome! Suggested workflow:

1. Fork repository.
2. Create feature branch: `git checkout -b feat/your-feature`
3. Add tests where applicable.
4. Open a PR and explain the change.

---


