
# MathMind – AI-Powered Personalized Math Tutor

**Don't just find the answer. Understand your mistake.**

MathMind is an AI-powered personalized mathematics tutoring application designed to help Class 10 students understand their mistakes instead of simply showing them the correct answers.

Students can upload a photograph of a handwritten mathematics question and their attempted solution. MathMind analyzes their work, identifies the first incorrect step, explains the underlying misconception, and guides them toward the correct solution through interactive, step-by-step questions.

The goal is simple: **help students learn how to solve problems independently, not depend on AI for answers.**

---

## Table of Contents

- [Problem Statement](#-problem-statement)
- [Our Solution](#-our-solution)
- [Key Features](#-key-features)
- [How MathMind Works](#-how-mathmind-works)
- [System Architecture](#-system-architecture)
- [Student Demonstrations](#-student-demonstrations)
- [Technology Stack](#-technology-stack)
- [Project Structure](#-project-structure)
- [Installation and Setup](#-installation-and-setup)
- [Azure AI Configuration](#-azure-ai-configuration)
- [Running the Application](#-running-the-application)
- [Running Tests](#-running-tests)
- [Future Enhancements](#-future-enhancements)

---

## 🎯 Problem Statement

Traditional mathematics learning often focuses on obtaining the final answer rather than understanding the process used to reach it.

When students make mistakes:

- They may not know which step is incorrect.
- They may repeat the same mathematical misconception.
- Generic solutions do not address their individual learning difficulties.
- Students who struggle often need different explanations and more guidance.
- Simply revealing the correct answer does not guarantee understanding.

Most AI-powered mathematics tools focus on solving problems. MathMind takes a different approach: it focuses on identifying and correcting the student's reasoning.

## 💡 Our Solution

MathMind acts as a personalized AI mathematics tutor.

Instead of immediately providing the correct answer, it:

1. Reads the student's handwritten mathematical work.
2. Reconstructs the solution into individual steps.
3. Identifies the first incorrect mathematical step.
4. Diagnoses the possible misconception.
5. Asks a guiding question instead of revealing the answer.
6. Provides hints and alternative explanations when needed.
7. Evaluates the student's responses to understand whether they have genuinely understood the concept.
8. Tracks learning progress and recurring mistakes.

MathMind adapts its teaching approach according to the student's responses.

---

## ✨ Key Features

### 1. Handwritten Math Recognition

Students can upload photographs of their handwritten mathematical questions and attempted solutions.

The Vision Agent uses AI to interpret mathematical expressions and reconstruct the student's work into structured steps.

### 2. ThinkTrace – First Mistake Detection

MathMind does not simply compare the final answer.

It examines the student's solution step by step and identifies the earliest point where the mathematical reasoning becomes incorrect.

This helps students understand exactly where their mistake began.

### 3. Socratic AI Tutor

Instead of directly revealing the answer, MathMind uses guided questions.

For example:

**Student's mistake:**

2(x + 3) = 14

The student writes:

2x + 3 = 14

Rather than immediately correcting the student, the tutor asks:

*"When multiplying a number outside the bracket, should it multiply both terms inside the bracket?"*

The student is encouraged to recognize and correct the mistake independently.

### 4. Adaptive Learning

Every student learns differently.

MathMind observes student responses and adjusts its tutoring strategy.

- If the student understands quickly, the tutor moves forward.
- If the student struggles, it provides additional hints.
- If the student remains confused, it tries a different explanation.
- If the misconception remains unresolved, it records the difficulty rather than falsely marking the student as successful.

### 5. Similar Question Practice

After understanding a concept, students can attempt a similar question.

This helps determine whether they can apply the concept independently rather than simply repeat an explanation.

### 6. Mistake Replay

Students can revisit their previous mistakes and understand how their reasoning improved.

### 7. Learning Progress Tracking

MathMind tracks learning activity and evidence of understanding, helping students identify concepts that need more practice.

### 8. Individual Student Accounts

Each student has a separate account and learning history.

Their attempts, progress, and learning information are stored independently.

---

## ⚙️ How MathMind Works

The application follows this workflow:

**Step 1 – Upload**

The student uploads a photograph of a mathematical question and their handwritten attempt.

**Step 2 – Vision Analysis**

The Vision Agent interprets the image and reconstructs the mathematical expressions and solution steps.

**Step 3 – Mathematical Validation**

The Math Validator checks the reconstructed mathematical steps using deterministic mathematical validation.

**Step 4 – Mistake Diagnosis**

The Diagnosis Agent identifies the first incorrect step and determines the possible mathematical misconception.

**Step 5 – Personalized Tutoring**

The Socratic Tutor generates a guiding question based on the identified mistake.

**Step 6 – Student Interaction**

The student responds to the tutor. Based on the response, MathMind decides whether to move forward, provide another hint, or explain the concept differently.

**Step 7 – Learning Tracking**

The student's progress, practice attempts, and evidence of understanding are recorded.

---

## 🏗️ System Architecture

MathMind uses a multi-agent architecture orchestrated using LangGraph.

The agents work together through a shared state, allowing the application to process student work and adapt its tutoring strategy.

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

MathMind uses agent-based orchestration rather than treating the entire application as a single AI prompt.

LangGraph manages:

- Shared state between components.
- Conditional routing based on mathematical validation.
- Iterative student-tutor interactions.
- Adaptive tutoring decisions.
- Progress tracking across learning sessions.

Mathematical validation is supported by deterministic tools such as SymPy, reducing reliance on an LLM for mathematical correctness.

---

## 🎥 Student Demonstrations

The following demonstrations showcase how MathMind adapts to different student learning behaviours.

### 1. Quick Learner – Independent Understanding

Demonstrates a student who understands the mathematical misconception after a small hint and independently corrects the mistake.

**Video:** `videos/01_quick_learner.mp4`

### 2. Struggling Learner – Adaptive Guidance

Demonstrates a student who continues to struggle after multiple hints and explanations.

MathMind changes its explanation strategy, identifies that understanding has not yet been demonstrated, and records the unresolved difficulty.

**Video:** `videos/02_struggling_learner.mp4`

### 3. Similar Question Practice

Demonstrates how MathMind generates a related practice question to check whether the student can independently apply the concept.

**Video:** `videos/03_similar_question_practice.mp4`

### 4. Complete Application Walkthrough

Demonstrates the complete application, including student registration/sign-in, dashboard, handwritten solution upload, AI tutoring, practice, and learning progress.

**Video:** `videos/04_complete_application_walkthrough.mp4`

> The videos are maintained in the project's `videos/` directory. They can be accessed directly from the GitHub repository.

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
MathMind/
│
├── agents/
│   ├── vision_agent.py
│   ├── tutor_agent.py
│   ├── diagnosis_agent.py
│   └── ...
│
├── core/
│   ├── tutoring_engine.py
│   └── ...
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

*Note: The structure above highlights the main project components. Individual filenames may vary depending on the final implementation.*

---

## 🚀 Installation and Setup

Follow these steps to run MathMind locally.

### Prerequisites

- Python 3.12 (64-bit recommended)
- Git
- An Azure AI Foundry resource with a deployed GPT-4.1 model
- Internet connection for Azure AI requests

### Step 1 – Clone the Repository

```bash
git clone https://github.com/Karan2916/Seekho_Ai.git
```

Navigate into the project directory:

```bash
cd Seekho_Ai
```

### Step 2 – Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment.

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

```cmd
.venv\Scripts\activate.bat
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### Step 3 – Install Dependencies

```bash
python -m pip install --upgrade pip
```

```bash
pip install -r requirements.txt
```

### Step 4 – Configure Environment Variables

Create a `.env` file in the project's root directory.

You can use `.env.example` as a reference.

Add your Azure configuration:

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

Replace the Azure endpoint and API key with your own credentials.

**Important:** Never upload your `.env` file or expose your Azure API key on GitHub.

---

## ☁️ Azure AI Configuration

MathMind uses Azure AI Foundry to access GPT-4.1.

To configure the service:

1. Create an Azure AI Foundry resource.
2. Create or open an AI Foundry project.
3. Deploy the GPT-4.1 model.
4. Obtain the endpoint and API key.
5. Add the configuration to your local `.env` file.
6. Start the application.

The deployment name in your environment variables must match the deployment name configured in Azure AI Foundry.

Document Intelligence and Key Vault are optional integrations. They can remain unconfigured if the application does not use them.

---

## ▶️ Running the Application

After installing dependencies and configuring Azure credentials, run:

```bash
streamlit run app.py
```

The application will start locally.

Open the URL displayed in your terminal, usually:

```text
http://localhost:8501
```

Register or sign in to begin using MathMind.

---

## 🧪 Running Tests

MathMind includes automated tests for important application components.

Run the complete test suite using:

```bash
python -m pytest -v
```

The tests cover areas such as:

- Azure AI request construction.
- Tutor interaction and response handling.
- Practice question validation.
- Learning progress behaviour.
- Application authentication.

Tests that do not require Azure credentials can be run locally.

Live Azure integration should be tested separately with valid credentials and actual handwritten image uploads.

---

## 🔮 Future Enhancements

Some possible future improvements include:

- Support for additional school mathematics topics and grade levels.
- More advanced handwritten mathematical expression recognition.
- Visual explanations and interactive mathematical diagrams.
- Personalized revision schedules based on recurring misconceptions.
- Teacher dashboards to monitor student learning difficulties.
- More detailed concept-wise performance analytics.
- Multilingual tutoring support.
- Additional mathematical validation and practice-generation capabilities.

---

## 🎯 Project Objective

MathMind aims to make mathematics learning more personalized, interactive, and effective.

Rather than acting as an answer-generating machine, it works as a learning companion that helps students recognize their mistakes, understand the reasoning behind them, and develop the confidence to solve problems independently.

**MathMind – Every mistake is an opportunity to understand better.**

---

## 👨‍💻 Author

**Karan Balaji**

Project developed as part of the **Seekho AI Internship – Stage 1 Assignment**.

**GitHub Repository:**  
https://github.com/Karan2916/Seekho_Ai
