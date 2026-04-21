# EduMentor

EduMentor is a full-stack AI tutoring platform designed for Grade 1–12 students. It delivers adaptive, conversational learning with subject-aware guidance, hint-based assistance, and visual learning support.

---

## Overview

EduMentor provides a structured tutoring experience that adapts to student responses in real time. It combines pedagogical strategies with modern LLM capabilities to simulate a supportive, context-aware tutor.

### Key Capabilities

* Personalized learning sessions (grade, subject, topic)
* Adaptive tutoring with lesson-phase progression
* Frustration-aware responses and tone adjustment
* Guided hints
* End-of-session summaries
* Math (KaTeX) and diagram (Mermaid) rendering

---

## Architecture

```
React Frontend (Vite)
        │
        ▼
FastAPI Backend
        │
        ├── Tutor Agent (logic + prompts + NLP)
        ├── LLM Manager (Hugging Face + Groq)
        └── SQLite Database (sessions, messages, profiles)
```

---

## Tech Stack

| Layer         | Technology                              |
| ------------- | --------------------------------------- |
| Frontend      | React 18, Vite, Tailwind CSS, Axios     |
| Backend       | FastAPI, Uvicorn, SQLAlchemy, Pydantic  |
| NLP           | TextBlob                                |
| LLM Providers | Hugging Face, Groq                      |
| Database      | SQLite                                  |
| Visualization | KaTeX, Mermaid                          |

---

## API Overview

| Method | Endpoint                | Description              |
| ------ | ----------------------- | ------------------------ |
| POST   | `/session/start`        | Start a learning session |
| POST   | `/chat`                 | Generate tutor response  |
| POST   | `/hint`                 | Provide contextual hint  |
| GET    | `/session/{id}/summary` | Retrieve session summary |

---

## Setup

### Prerequisites

* Python 3.10+
* Node.js 18+
* Hugging Face API Key

---

### Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Update `.env`:

```
HUGGINGFACE_API_KEY=your_key
GROQ_API_KEY=optional
```

Optional:

```bash
python -m textblob.download_corpora
```

---

### Frontend Setup

```bash
cd frontend
npm install
copy .env.example .env
```

---

## Running Locally

### Start Backend

```bash
cd backend
.venv\Scripts\activate
python main.py
```

### Start Frontend

```bash
cd frontend
npm run dev
```

Access: `http://localhost:5173`

---
