import os
import shutil
import asyncio
from pathlib import Path
from datetime import date
from typing import Optional

import click
import nest_asyncio
import pymupdf4llm
from pydantic import BaseModel, Field
from pydantic_ai import Agent

# Apply nest_asyncio to allow nested event loops if necessary
nest_asyncio.apply()

# --- Pydantic Models ---
class InvoiceData(BaseModel):
    company_name: str = Field(description="The name of the company that sent the invoice")
    invoice_date: date = Field(description="The date the invoice was sent")
    amount: float = Field(description="The total amount of the invoice without currency symbols")

# --- Agent Setup ---
def get_agent(model_name: str) -> Agent:
    return Agent(
        f'ollama:{model_name}',
        result_type=InvoiceData,
        system_prompt=(
            "You are an expert at extracting structured data from invoice text. "
            "Extract the company name, invoice date, and total amount. "
            "IMPORTANT: The company name is the entity SENDING the invoice (the biller/vendor), NOT the recipient. "
            "My company name is 'Agilicus Incorporated' (or similar variations). "
            "If the document mentions 'Agilicus', that is likely the RECIPIENT. "
            "Look for the vendor name, e.g., 'Enova', 'AWS', 'Google', etc. "
            "If uncertain, choose the entity that is NOT Agilicus."
        )
    )

# --- Helper Functions ---
def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extracts text from a PDF using pymupdf4llm (returns Markdown)."""
    try:
        md_text = pymupdf4llm.to_markdown(str(pdf_path))
        return md_text
    except Exception as e:
        click.echo(f"Error extracting text from {pdf_path}: {e}", err=True)
        return ""

async def extract_invoice_data(text: str, model_name: str) -> Optional[InvoiceData]:
    """Uses the Pydantic AI agent to extract invoice data."""
    if not text:
        return None
    try:
        agent = get_agent(model_name)
        result = await agent.run(f"Extract invoice data from this text:\n\n{text}")
        return result.data
    except Exception as e:
        click.echo(f"Error during LLM extraction: {e}", err=True)
        return None

def get_unique_path(target_path: Path) -> Path:
    """If a file exists at target_path, append a counter until a unique path is found.
       Wait, the requirement is: 'if there exists a pdf in the processed directory that exactly matches our desired name, we will assume its a duplicate, move the pdf to 'duplicate' directory'
       So we actually don't want to unique-ify the name in processed. We check exact match.
    """
    return target_path

# --- Click CLI ---
@click.command()
@click.option('--dry-run', is_flag=True, help="Simulate the process without moving files.")
@click.option('--dir', 'directory', type=click.Path(exists=True, file_okay=False, dir_okay=True), default=".", help="Directory to scan for PDFs. Defaults to current directory.")
@click.option('--model', default="qwen3:32b", help="Ollama model to use. Defaults to qwen3:32b.")
def cli(dry_run, directory, model):
    """
    Scans the specified directory (default: current) for PDFs, extracts invoice data using qwen3:32b via Ollama,
    and renames/moves them to 'processed', 'duplicate', or 'manual'.
    """
    
    # Ensure directories exist
    base_dir = Path(directory)
    processed_dir = base_dir / "processed"
    duplicate_dir = base_dir / "duplicate"
    manual_dir = base_dir / "manual"

    for d in [processed_dir, duplicate_dir, manual_dir]:
        d.mkdir(exist_ok=True)

    # Get all PDFs in current directory
    pdfs = [p for p in base_dir.glob("*.pdf")]
    
    if not pdfs:
        click.echo(f"No PDFs found in {base_dir.resolve()}.")
        return

    click.echo(f"Processing {len(pdfs)} file(s) in {base_dir.resolve()} using model '{model}'")

    # Use asyncio.run for the main processing loop if we want to run async agent calls
    # Since click is synchronous, we'll wrap the logic.
    asyncio.run(process_pdfs(pdfs, processed_dir, duplicate_dir, manual_dir, dry_run, model))

async def process_pdfs(pdfs, processed_dir, duplicate_dir, manual_dir, dry_run, model_name):
    for pdf_path in pdfs:
        click.echo(f"\nProcessing file: {pdf_path.name}")

        text = extract_text_from_pdf(pdf_path)
        data = await extract_invoice_data(text, model_name)

        if data:
            # Format: {YYYY-mm-dd}-{amount}-{company-name}.pdf
            # Amount rounded to 2 decimal places
            amount_str = f"{data.amount:.2f}"
            new_filename = f"{data.invoice_date.strftime('%Y-%m-%d')}-{amount_str}-{data.company_name}.pdf"
            
            # Sanitize filename (basic sanitation)
            new_filename = "".join([c for c in new_filename if c.isalpha() or c.isdigit() or c in (' ', '-', '_', '.')]).strip()
            
            target_path = processed_dir / new_filename
            
            if target_path.exists():
                click.echo(f"  Result: DUPLICATE. A file named '{new_filename}' already exists.")
                click.echo(f"  Action: Moving {pdf_path.name} to 'duplicate' directory.")
                dest = duplicate_dir / pdf_path.name # Keep original name in duplicate folder? Or rename? 
                # Requirement: "move the pdf to 'duplicate' directory" - usually implies keeping source name or matching target.
                # Let's keep source name to avoid overwriting existing duplicates in duplicate/ dir if possible, 
                # or maybe just move it. Let's move it with original name for now to be safe.
                if not dry_run:
                    try:
                        shutil.move(str(pdf_path), str(duplicate_dir / pdf_path.name))
                    except shutil.Error as e:
                         click.echo(f"  Error moving to duplicate: {e}", err=True)
            else:
                click.echo(f"  Result: SUCCESS. New name: {new_filename}")
                click.echo(f"  Action: Renaming and moving to 'processed' directory.")
                if not dry_run:
                    shutil.move(str(pdf_path), str(target_path))
        else:
            click.echo(f"  Result: FAILURE. Could not extract invoice data.")
            click.echo(f"  Action: Moving {pdf_path.name} to 'manual' directory.")
            if not dry_run:
                 shutil.move(str(pdf_path), str(manual_dir / pdf_path.name))

if __name__ == '__main__':
    cli()
