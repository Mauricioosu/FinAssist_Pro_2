# FinAssist Pro 2

**AI-Powered Personal Finance Assistant | Local AI | Privacy-First Architecture**

![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![Ollama](https://img.shields.io/badge/AI-Ollama-black)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite)
![License](https://img.shields.io/badge/License-Apache_2.0-blue)
![Status](https://img.shields.io/badge/Status-In_Development-orange)

## Overview

FinAssist Pro 2 is an AI-powered personal finance application designed to simplify financial management through natural language interaction.

The application integrates a locally hosted Large Language Model (LLM) with an asynchronous database and a modular software architecture, allowing users to manage financial transactions, monitor expenses, create savings goals, and generate financial reports.

Unlike cloud-dependent AI applications, FinAssist Pro 2 is designed to process financial information locally, reducing reliance on external AI services and improving user privacy.

## Key Features

- **Natural Language Processing:** Register income and expenses through conversational commands.
- **Local Artificial Intelligence:** Integration with Ollama and Llama 3 for local inference.
- **Transaction Management:** Record and categorize financial transactions.
- **Financial Monitoring:** Track balances, income, expenses, and recent transactions.
- **Savings Goals:** Create financial goals and monitor their progress.
- **Financial Reporting:** Generate monthly financial summaries.
- **Data Visualization:** Analyze expenses by category using interactive Plotly charts in the web interface.
- **Dual User Interface:** Web interface powered by Chainlit and a desktop interface under development using Flet.
- **Local Data Persistence:** Store financial information in a local SQLite database.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| Ollama | Local LLM inference |
| Llama 3 (8B) | Natural language processing |
| Chainlit | Conversational web interface |
| Flet | Desktop user interface |
| SQLAlchemy 2.0 | Object-relational mapping |
| SQLite | Local database |
| aiosqlite | Asynchronous database operations |
| HTTPX | Asynchronous HTTP communication |
| Pydantic | Application configuration |
| Plotly | Financial data visualization |
| Git & GitHub | Version control |

## Software Architecture

FinAssist Pro 2 follows a modular, layered architecture designed to improve maintainability, scalability, and separation of concerns.

The application is organized into the following layers:

- **Presentation Layer:** Handles user interaction through Chainlit and Flet.
- **AI Layer:** Processes natural language requests and communicates with the local LLM.
- **Service Layer:** Implements financial business logic.
- **Repository Layer:** Manages database queries and persistence operations.
- **Data Layer:** Defines database models and asynchronous database connections.

### Project Structure

    FinAssist_Pro_2/
    ├── src/
    │   ├── ai/
    │   │   ├── controller.py
    │   │   └── provider.py
    │   ├── core/
    │   │   └── database.py
    │   ├── models/
    │   │   ├── goal.py
    │   │   └── transaction.py
    │   ├── repositories/
    │   │   ├── goal_repo.py
    │   │   └── transaction_repo.py
    │   ├── services/
    │   │   └── finance_engine.py
    │   ├── app.py
    │   └── config.py
    ├── finassist_app.py
    ├── launcher.py
    ├── requirements.txt
    ├── .gitignore
    ├── LICENSE
    └── README.md

## Getting Started

### Prerequisites

- Python 3.12 (recommended)
- Git
- Ollama
- Sufficient system memory to run the Llama 3 8B model locally

The current dependency configuration is primarily intended for Windows environments.

### 1. Clone the Repository

```bash
git clone https://github.com/Mauricioosu/FinAssist_Pro_2.git
cd FinAssist_Pro_2
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the Local AI Model

Download and install Ollama from its official website:

https://ollama.com/

Download the required model:

```bash
ollama pull llama3:8b
```

Start the Ollama server if it is not already running:

```bash
ollama serve
```

### 5. Run the Application

**Web interface:**

```bash
chainlit run src/app.py
```

Open the application in your browser:

http://localhost:8000

**Desktop interface (experimental):**

```bash
python finassist_app.py
```

The desktop interface is currently under development and may have functional limitations.

## Usage Examples

The current conversational configuration is primarily designed for Brazilian Portuguese and uses BRL as its default currency.

| User Command | Expected Action |
|---|---|
| Gastei 50 reais no mercado. | Register an expense |
| Recebi 2500 reais de salário. | Register income |
| Qual é o meu saldo atual? | Display the current balance |
| Quero criar uma meta de 3000 reais. | Create a savings goal |
| Mostre um gráfico dos meus gastos. | Generate an expense chart |
| Mostre meu relatório de janeiro de 2026. | Generate a monthly report |

## Artificial Intelligence Integration

The application uses Ollama to communicate with a locally hosted Llama 3 model.

The AI controller interprets user requests and extracts structured JSON actions from model-generated responses. These actions are processed by the application's financial services and repositories.

Financial calculations are performed by Python and database operations rather than relying exclusively on the language model.

This approach combines conversational AI with conventional software engineering techniques.

## Privacy and Data Storage

FinAssist Pro 2 is designed with a local-first approach.

- AI inference is configured to run through a local Ollama server.
- Financial records are stored in a local SQLite database.
- User profile information is stored locally.
- External cloud-based LLM APIs are not required for the default configuration.
- Local database files and environment configuration files are excluded from version control.

An internet connection is required for the initial installation and model download.

## Software Engineering Concepts

This project demonstrates the practical application of:

- Object-Oriented Programming (OOP)
- Asynchronous Programming (async/await)
- Modular Software Architecture
- Separation of Concerns
- Repository Design Pattern
- Database Modeling and Persistence
- REST API Integration
- Prompt Engineering
- Structured AI Output Processing
- Version Control
- Local LLM Integration

## Development Roadmap

- [x] Local LLM integration
- [x] Asynchronous database operations
- [x] Modular service and repository layers
- [x] Financial transaction management
- [x] Savings goal creation
- [x] Monthly financial reporting
- [x] Interactive web-based data visualization
- [ ] Complete desktop interface integration
- [ ] Automated unit and integration testing
- [ ] Continuous Integration with GitHub Actions
- [ ] Structured validation of AI-generated actions
- [ ] Improved monetary precision
- [ ] Cross-platform dependency management
- [ ] English language support
- [ ] Enhanced technical documentation

## Project Status

FinAssist Pro 2 is an ongoing software engineering project focused on exploring the integration of local artificial intelligence, asynchronous programming, financial data management, and modular application development.

The application is intended for educational and personal finance management purposes. It is not a production-grade financial advisory system.

## Contributing

Contributions, suggestions, and technical feedback are welcome.

Please open an issue or submit a pull request when proposing improvements, reporting bugs, or contributing new features.

## License

This project is licensed under the Apache License 2.0.

See the LICENSE file for further details.

## Author

**Maurício Rafael de Souza Osuna**

Software Engineering Student | Python Developer

GitHub: https://github.com/Mauricioosu

---

Developed as a software engineering portfolio project combining artificial intelligence, financial management, and modern Python development practices.

Developed by Maurício Rafael de Souza Osuna


