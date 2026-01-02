# Invoice Rename Tool

`invoice-rename` is a CLI tool that automates the organization of PDF invoices. It scans a directory for PDF files, uses a local LLM (via Ollama) to extract key details (Vendor Name, Date, Amount), and renames/moves the files accordingly.

Use this for your accounting package to normalise a directory full of invoice/receipts.

## Features

*   **Intelligent Extraction:** Uses LLMs (default `qwen3:32b`) to identify invoice details even in unstructured text.
*   **Structured Organization:** Moves files into `processed/`, `duplicate/`, or `manual/` directories.
*   **Standardized Naming:** Renames files to `{YYYY-mm-dd}-{amount}-{company-name}.pdf`.
*   **Duplicate Detection:** Identifies and isolates potential duplicate invoices.
*   **Privacy-Focused:** Runs completely locally using Ollama.

## Prerequisites

1.  **Python 3.12+**
2.  **Ollama**: [Download and Install Ollama](https://ollama.com/)
3.  **Poetry**: [Install Poetry](https://python-poetry.org/docs/#installation) for dependency management.

## Installation

1.  Clone the repository:
    ```bash
    git clone <repository-url>
    cd invoice-rename
    ```

2.  Install dependencies using Poetry:
    ```bash
    poetry install
    ```

3.  Pull the default LLM model (or your preferred model):
    ```bash
    ollama pull qwen3:32b
    ```

## Usage

### Basic Usage

Run the tool in the current directory:

```bash
poetry run invoice-rename
```

### Options

*   `--dir <path>`: Specify the directory to scan for PDFs. Defaults to the current directory.
*   `--model <name>`: Specify the Ollama model to use. Defaults to `qwen3:32b`.
*   `--dry-run`: Simulate the process without moving or renaming files.

### Examples

**Scan a specific directory:**
```bash
poetry run invoice-rename --dir /home/user/downloads/invoices
```

**Use a different model (e.g., Llama 3):**
```bash
ollama pull llama3
poetry run invoice-rename --model llama3
```

**Dry run to check what would happen:**
```bash
poetry run invoice-rename --dry-run
```

## How it Works

1.  **Scan:** The tool looks for `*.pdf` files in the target directory.
2.  **Extract:** For each PDF, it extracts text using `pymupdf4llm` and sends it to the local LLM.
3.  **Analyze:** The LLM extracts:
    *   **Company Name** (Vendor/Sender)
    *   **Date** (Invoice Date)
    *   **Amount** (Total)
4.  **Process:**
    *   **Success:** Renames to `processed/YYYY-mm-dd-AMOUNT-VENDOR.pdf`.
    *   **Duplicate:** If the target filename already exists, the source file is moved to `duplicate/`.
    *   **Failure:** If data cannot be extracted, the file is moved to `manual/`.

## Troubleshooting

*   **Extraction Errors:** If a file ends up in `manual/`, check if the PDF is scanned images (no text layer). You might need OCR tools (not currently integrated).
*   **Wrong Company Name:** The tool is prompted to ignore "Agilicus" as a vendor. If it still makes mistakes, try a stronger model (e.g., `llama3:70b` if your hardware supports it).
