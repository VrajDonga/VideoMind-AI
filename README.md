# VideoMind AI 🧠🎥

VideoMind AI is an advanced, AI-powered Video Analysis, Knowledge Management, and Document Generation platform. It enables users to transcribe video content (such as YouTube videos or local video files), summarize transcriptions into structured notes, build customizable knowledge bases/collections, perform context-aware semantic searches (RAG), chat directly with their video library, and generate professional PDF/Word reports.

---

## 🚀 Key Features

*   🔐 **Passwordless OTP Authentication:** Safe and secure login via email-based OTP using Resend API or SMTP configurations.
*   📝 **AI Video Transcription & Summarization:** Extracts transcriptions directly from YouTube or processes local audio/video using FFmpeg. Generates structural summaries, translation, and key takeaways powered by the Gemini API.
*   💬 **Interactive RAG-Powered Chat:** Chunking and indexing of transcripts using a **FAISS Vector Store** enabling instant, semantic Q&A/chatbot queries directly over your processed video library.
*   📂 **Knowledge Bases & Collections:** Seamlessly group relevant videos and topics into curated collections to manage large amounts of video references.
*   📊 **Actionable Analytics Dashboard:** Visual insights showing processing history, event logs, and usage details.
*   📄 **Dynamic Document Export:** Generate detailed summaries and export them as publication-ready **PDFs** (via ReportLab) or **Word documents** (via python-docx).

---

## 🛠️ Architecture & Tech Stack

### Frontend
*   **Framework:** React 18 (Vite, TypeScript)
*   **Routing:** React Router v6
*   **Styling:** Tailwind CSS (configured for high-quality dark mode and custom animations)
*   **Icons:** Lucide React
*   **Build Tool:** Vite

### Backend
*   **API Framework:** FastAPI (Python 3.10+)
*   **Web Server:** Uvicorn ASGI Server
*   **Database ORM:** SQLAlchemy 2.0
*   **Database Migrations:** Alembic
*   **Database:** PostgreSQL
*   **Vector Database:** FAISS (Flat L2 index for quick CPU-based similarity search)
*   **AI Models:** Google Gemini API (used for summaries, translations, embeddings, and chat interaction)
*   **Document Engines:** ReportLab (PDF generation) & python-docx (Word file generation)
*   **Audio/Video Processing:** FFmpeg & FFprobe (system-level dependency)

---

## 📁 Project Structure

```text
VideoMind AI/
├── backend/
│   ├── api/                  # API Routers (auth, video, history, collections, analytics, reports)
│   ├── database/             # SQLAlchemy configurations, Repositories, Schemas & Models
│   ├── migrations/           # Alembic database migration scripts
│   ├── services/             # Core business logic (chunking, embedding, email, summary, youtube)
│   ├── vector_store/         # FAISS vector store managers and stored indices
│   ├── main.py               # Main entrypoint for FastAPI
│   ├── requirements.txt      # Python dependencies list
│   └── .env                  # Backend environment variables configuration
├── frontend/
│   ├── public/               # Static public assets
│   ├── src/
│   │   ├── components/       # Reusable React components (Sidebar, ThemeToggle, OtpVerification)
│   │   ├── pages/            # View pages (Dashboard, Analytics, VideoWorkspace, KnowledgeBase, Reports, Login/Signup)
│   │   ├── context/          # React contexts (Theme, Auth)
│   │   ├── App.tsx           # Application route definitions
│   │   └── main.tsx          # Frontend entrypoint
│   ├── package.json          # Node dependencies and scripts
│   ├── tsconfig.json         # TypeScript configuration
│   └── vite.config.ts        # Vite configuration (port 3000, proxies /api to port 8000)
```

---

## ⚙️ Prerequisites

Before setting up and running VideoMind AI, ensure you have the following installed on your machine:

1.  **Node.js** (v18.0.0 or higher)
2.  **Python** (v3.10.0 or higher)
3.  **PostgreSQL Database Server** (running locally or remotely)
4.  **FFmpeg & FFprobe:** Must be installed and available in your system's `PATH`, or placed inside the `backend/bin/` folder.
    *   *Windows:* Install via Chocolatey (`choco install ffmpeg`) or download from [ffmpeg.org](https://ffmpeg.org) and add it to your system environment variables.
    *   *macOS:* Install via Homebrew (`brew install ffmpeg`).
    *   *Linux:* Install via APT (`sudo apt install ffmpeg`).

---

## 🔧 Installation & Setup

### 1. Database Configuration
Create a PostgreSQL database named `videomind_ai`:
```sql
CREATE DATABASE videomind_ai;
```

---

### 2. Backend Setup
1.  Navigate to the `backend` directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment:
    ```bash
    python -m venv .venv
    ```
3.  Activate the virtual environment:
    *   **Windows (PowerShell):**
        ```powershell
        .venv\Scripts\Activate.ps1
        ```
    *   **macOS / Linux:**
        ```bash
        source .venv/bin/activate
        ```
4.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
5.  Create a `.env` file inside the `backend/` directory by copying `.env.example` (or use the template below):
    ```env
    # Resend Email Integration API Key (Option A)
    RESEND_API_KEY=your_resend_api_key
    RESEND_FROM_EMAIL=onboarding@resend.dev

    # SMTP Configuration (Option B - alternative to Resend)
    SMTP_HOST=
    SMTP_PORT=587
    SMTP_USERNAME=
    SMTP_PASSWORD=
    SMTP_SENDER=

    # Database Connection String
    DATABASE_URL=postgresql://postgres:password@localhost:5432/videomind_ai

    # Google Gemini API Key
    GEMINI_API_KEY=your_gemini_api_key
    ```
6.  Run database migrations using Alembic:
    ```bash
    alembic upgrade head
    ```
7.  Start the FastAPI backend server:
    ```bash
    python main.py
    ```
    The server will start running at `http://127.0.0.1:8000`.

---

### 3. Frontend Setup
1.  Open a new terminal and navigate to the `frontend` directory:
    ```bash
    cd frontend
    ```
2.  Install dependencies:
    ```bash
    npm install
    ```
3.  Start the development server:
    ```bash
    npm run dev
    ```
    The frontend will launch automatically on `http://localhost:3000` (or the fallback configured in `vite.config.ts`).

---

## 🧪 Testing & Verification

*   **API Health:** Check the health status of the backend API by visiting `http://127.0.0.1:8000/`.
*   **Mail Delivery:** Verify your email credentials by sending a test OTP through `POST http://127.0.0.1:8000/api/test-email` with a payload:
    ```json
    {
      "email": "your_email@example.com"
    }
    ```
*   **AI Integration:** Run script utilities under the `backend/scratch/` directory to test Gemini completions and FAISS indices locally.

---

## 📄 License
This project is proprietary and confidential. All rights reserved.
