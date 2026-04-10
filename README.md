# NLP Token Optimizer & Occurrence Extractor

This project provides a robust toolkit for advanced text analysis, leveraging SpaCy to provide high-precision token filtering and occurrence mapping. It is designed for developers and researchers who need to extract the most meaningful segments of text or perform complex pattern matching.

---

## Core Capabilities

1. **Optimal Subsequence Identification**: Algorithmically determines the token subsequence with the **minimum non-zero frequency** within a provided corpus. This ensures maximum specificity while retaining critical informational value (ideal for RAG and context-compression tasks).
2. **Comprehensive Pattern Matching**: Locates all occurrences of a token list within a target text. Supports both **exact-string matching** and **morphological analysis (lemmatization)**.

---

## Installation & Configuration

### Prerequisites
Before deployment, ensure all dependencies are installed via pip:
```bash
pip install -r requirements.txt
```
### Global Configuration
System behavior can be globally adjusted via src/config.py. This includes SpaCy model selection, chunk sizes, and window multipliers for lemmatized searches.

---

## Usage Modes

### 1. Service Mode (REST API)
To deploy the project as a high-performance web service (FastAPI-based):

* Configuration: Set the APP_MODE environment variable to "service" or update the default value in src/config.py.
* Execution:
    ```bash 
    python -m src.main
    ```

### 2. Command Line Interface (CLI)
For batch processing or automated pipelines:

* Configuration: Set APP_MODE to "cmd" in your environment or src/config.py.
* Execution:
    ```bash
    python -m src.main --source <path> --targets <path> [OPTIONS]
    ```
**CLI Arguments:**

| Argument | Description | Default |
| :--- | :--- | :--- |
| --source | Path to the target text (haystack). | examples/haystack.txt |
| --targets | Path to the file containing needles (one per line). | examples/needles.txt |
| --model | Target SpaCy language model. | ru_core_news_lg |
| --occurs | If True, executes Occurrence Extraction; if False, executes Subsequence Optimization. | False |
| --outfile | Path to the results output file. | output.txt |

*Detailed parameter logic can be reviewed in src/config.py within the _parse_args method.*

### 3. Library Integration (Embedded Module)
For direct integration into an existing Python codebase:

1. Migrate src/module.py into your project structure.
2. Import the required logic. All fine-tuning parameters and the NLP lemmatizer are encapsulated within a dedicated class structure for isolated, conflict-free usage.