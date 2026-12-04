
# MathMind – AI-Powered Personalized Math Tutor

**Don't just find the answer. Understand your mistake.**

MathMind is an AI-powered personalized mathematics tutor designed to help Class 10 students understand their mistakes instead of simply showing them the correct answers.

Students upload a photograph of a handwritten mathematics question and their attempted solution. MathMind analyzes their work, identifies the first incorrect step, diagnoses the possible misconception, and guides them towards the correct solution through interactive questions and hints.

---

## 🎥 Project Demonstrations

### 1. Complete Application Walkthrough

A walkthrough of MathMind, including student sign-in, dashboard, handwritten solution upload, AI tutoring, practice, and learning progress.

**Paste your video URL below:**

<!-- PASTE COMPLETE APPLICATION VIDEO URL HERE -->


### 2. Quick Learner – Independent Understanding

Demonstrates a student who understands the mathematical mistake after a small hint and independently corrects it.

**Paste your video URL below:**

<!-- PASTE QUICK LEARNER VIDEO URL HERE -->


### 3. Struggling Learner – Adaptive Guidance

Demonstrates a student who continues to struggle after multiple hints and explanations. MathMind adapts its teaching approach and records the unresolved difficulty instead of falsely marking the student as successful.

**Paste your video URL below:**

<!-- PASTE STRUGGLING LEARNER VIDEO URL HERE -->


### 4. Similar Question Practice

Demonstrates how MathMind generates a related question to check whether the student can independently apply the concept.

**Paste your video URL below:**

<!-- PASTE SIMILAR QUESTION VIDEO URL HERE -->

---

## 🎯 Problem Statement

Traditional mathematics learning often focuses on obtaining the final answer rather than understanding the process used to reach it.

Students frequently struggle because:

- They do not know exactly where their solution went wrong.
- They repeat the same mathematical mistakes.
- Generic explanations do not address their individual learning difficulties.
- Students who struggle need different explanations and additional guidance.

Most AI mathematics tools focus on solving problems. MathMind takes a different approach: **it focuses on understanding the student's reasoning and correcting misconceptions.**

## 💡 Our Solution

MathMind acts as a personalized AI mathematics tutor.

Instead of immediately revealing the correct answer, it:

1. Reads the student's handwritten mathematical work.
2. Reconstructs the solution into individual steps.
3. Identifies the first incorrect step.
4. Diagnoses the possible mathematical misconception.
5. Asks guiding questions instead of revealing the answer.
6. Provides hints and alternative explanations when needed.
7. Evaluates whether the student has genuinely understood the concept.
8. Tracks learning progress and recurring mistakes.

---

## ✨ Key Features

### 1. Handwritten Math Recognition
Students upload photographs of their handwritten questions and attempted solutions. The Vision Agent interprets the mathematical expressions and reconstructs the work into structured steps.

### 2. ThinkTrace – First Mistake Detection
Examines the student's solution step by step and identifies the earliest incorrect mathematical step instead of simply checking the final answer.

### 3. Socratic AI Tutor
Uses guided questions to help students discover and correct their own mistakes rather than directly providing solutions.

### 4. Adaptive Learning
Adjusts tutoring according to student responses:
- Provides fewer hints when the student understands quickly.
- Gives additional hints when the student struggles.
- Tries alternative explanations when needed.
- Records unresolved difficulties instead of falsely claiming understanding.

### 5. Similar Question Practice
Generates related practice questions to check whether students can independently apply what they have learned.

### 6. Mistake Replay
Allows students to revisit previous mistakes and understand their learning progress.

### 7. Learning Progress Tracking
Tracks student activity, practice attempts, and evidence of understanding.

### 8. Individual Student Accounts
Maintains separate accounts and learning histories for individual students.

---

## ⚙️ How MathMind Works

1. **Upload:** The student uploads a photograph of a mathematical question and handwritten attempt.
2. **Vision Analysis:** The Vision Agent reads the image and reconstructs the student's mathematical steps.
3. **Mathematical Validation:** The Math Validator checks the mathematical expressions and steps.
4. **Mistake Diagnosis:** The Diagnosis Agent identifies the first incorrect step and possible misconception.
5. **Personalized Tutoring:** The Socratic Tutor generates a guiding question based on the identified mistake.
6. **Student Interaction:** The student responds, and the system decides whether to provide another hint, explain differently, or move forward.
7. **Learning Tracking:** Student progress and evidence of understanding are recorded.

---

## 🏗️ System Architecture

MathMind uses a multi-agent architecture orchestrated using **LangGraph**.

### Main Components

| Component | Responsibility |
|---|---|
| Vision Agent | Reads handwritten mathematical work |
| Math Validator | Validates mathematical expressions and steps |
| Diagnosis Agent | Identifies the first mistake and possible misconception |
| Socratic Tutor Agent | Generates guiding questions and hints |
| Student Intelligence Agent | Evaluates student understanding and adapts tutoring |
| Learning Tracker | Maintains learning progress and session information |
| LangGraph Orchestrator | Controls agent execution and conditional routing |

### Architecture Flow

```mermaid
flowchart TD
    A[Student Uploads Handwritten Solution] --> B[Vision Agent]
    B --> C[Extracted Mathematical Steps]
    C --> D[Math Validator]
    D --> E[Diagnosis Agent]
    E --> F[Identify First Incorrect Step]
    F --> G[Socratic Tutor Agent]
    G --> H[Student Responds]
    H --> I[Student Intelligence Agent]
    I --> J{Understanding Demonstrated?}
    J -->|Yes| K[Next Step or Similar Practice]
    J -->|Not Yet| L[Additional Hint or Alternative Explanation]
    L --> H
    K --> M[Learning Tracker]
    M --> N[Student Progress Dashboard]
```

### Agentic Behaviour

LangGraph manages:

- Shared state between components.
- Conditional routing based on mathematical validation.
- Iterative student-tutor interactions.
- Adaptive tutoring decisions.
- Learning progress tracking.

Mathematical validation uses deterministic tools such as SymPy to reduce reliance on an LLM for mathematical correctness.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Streamlit | Interactive user interface |
| LangGraph | Agent orchestration and workflow management |
| Azure AI Foundry – GPT-4.1 | AI-powered image understanding and tutoring |
| SymPy | Mathematical expression validation |
| Pillow | Image processing |
| SQLite | Local database and student information |
| pytest | Automated testing |
| python-dotenv | Environment variable management |

---

## 📁 Project Structure

```text
Seekho_Ai/
│
├── agents/
│   ├── vision_agent.py
│   ├── tutor_agent.py
│   ├── diagnosis_agent.py
│   └── ...
│
├── core/
│   └── tutoring_engine.py
│
├── services/
│   ├── azure_ai_service.py
│   ├── image_service.py
│   └── ...
│
├── ui/
│   ├── analysis.py
│   ├── styles.py
│   └── ...
│
├── tests/
│   ├── test_azure_ai_service.py
│   ├── test_practice_learning.py
│   ├── test_tutor.py
│   └── ...
│
├── videos/
│   ├── 01_quick_learner.mp4
│   ├── 02_struggling_learner.mp4
│   ├── 03_similar_question_practice.mp4
│   └── 04_complete_application_walkthrough.mp4
│
├── app.py
├── requirements.txt
├── README.md
├── .env.example
└── .gitignore
```

---

## 🚀 Installation and Setup

### Prerequisites

- Python 3.12 (64-bit recommended)
- Git
- Azure AI Foundry resource with a deployed GPT-4.1 model

### 1. Clone the Repository

```bash
git clone https://github.com/Karan2916/Seekho_Ai.git
cd Seekho_Ai
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure your Azure credentials:

```env
AZURE_AI_ENDPOINT=
AZURE_AI_API_KEY=
AZURE_AI_MODEL_DEPLOYMENT=gpt-4.1
AZURE_AI_API_VERSION=

AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT=
AZURE_DOCUMENT_INTELLIGENCE_KEY=

AZURE_KEY_VAULT_URL=

APP_ENV=development
APP_MODE=live
```

Replace the endpoint and API key with your own Azure credentials.

**Important:** Never upload your `.env` file or expose your API key on GitHub.

---

## ▶️ Running the Application

Run the following command:

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

```text
http://localhost:8501
```

Register or sign in to start using MathMind.

---

## 🧪 Running Tests

Run the automated test suite:

```bash
python -m pytest -v
```

Tests cover important components such as:

- Azure AI request construction.
- Tutor interactions and response handling.
- Practice question validation.
- Learning progress behaviour.
- Application authentication.

Live Azure integration should be tested separately using valid credentials and actual handwritten image uploads.

---

## 🎯 Project Objective

MathMind aims to make mathematics learning more personalized, interactive, and effective.

Rather than acting as an answer-generating machine, it works as a learning companion that helps students recognize their mistakes, understand the reasoning behind them, and develop the confidence to solve problems independently.

**MathMind – Every mistake is an opportunity to understand better.**

---

## 👨‍💻 Author

**Karan Balaji**

Developed as part of the **Seekho AI Internship – Stage 1 Assignment**.

**GitHub Repository:**  
https://github.com/Karan2916/Seekho_Ai
