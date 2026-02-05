# DataRicky85

This repository includes a reusable workflow for summarizing the `je_samples Github.xlsx` GL dump.

## Local usage

1. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
2. Run the summary script:
   ```bash
   python scripts/je_summary.py --input "je_samples Github.xlsx" --output outputs
   ```
3. Review the generated files in `outputs/` (`summary.json` and `summary.md`).

## GitHub Actions usage

Run the **JE Samples Summary** workflow (manually or on push). The workflow:
- Installs Python dependencies.
- Runs the summary script.
- Uploads the `outputs/` folder as a downloadable artifact named `je-summary-outputs`.
