# Kusuri · Where did the €84 go?

A shop sold €1,880 of goods. Its bank received €1,796. A reserve notice mentions €84. A refund and a processing fee also add up to €84. Which explanation should the shop trust?

Kusuri is a small, local settlement investigation desk. A language model chooses which evidence to inspect. A Python engine enumerates the exact matches, measures how many rely on the selected category and suggests a record to verify next. The operator can remove a hypothesis and rerun the case without changing the original CSV.

![Local investigation of a synthetic payout](docs/desk.png)

## Try it in a minute

Open **Kusuri-Demo.html** from the download in a browser. It has no network dependency. Select KS-1042 and replay a question. The tool sequences were recorded with Ollama. The other batches and checkboxes use precomputed scenarios. Import and free text require the Python app.

For the live version, use Python 3.11+ and [Ollama](https://ollama.com/download). From this folder run

```sh
python -m pip install -r requirements.txt
ollama pull qwen3:0.6b
python app.py --open
```

On Windows you can double-click Start-Windows.cmd after pulling the model. Use http://127.0.0.1:8765 and keep the terminal open. To stop, press Ctrl+C. If the Ollama service is offline, open the Ollama app or start `ollama serve` in a separate terminal, then click **Check model**. The Windows launcher creates a virtual environment and installs dependencies on first use. You can import data, change assumptions and export a case without a model.

1. Ask “Could a refund explain the difference?” The €60 refund alone is too small. One of two matching combinations contains it.
2. Uncheck H-912 to test a scenario without a reserve. The other combination remains. The question worth asking is whether the processor actually deducted F-217 in this batch.
3. Uncheck F-217 as well. No set fits. Reset to compare the original case or export the current review. Exclusions reset on a batch switch. Save the JSON before leaving the scenario.

## Try the document trail

In the live app, open KS-1042 and attach [the processor advice](examples/statement.pdf) under **Case memory**. Ask “Was the H-912 hold deducted?” Look for the source and page. Then uncheck H-912. Only the refund and fee fit. Reset and repeat with [the spreadsheet](examples/advice.xlsx) to see row references.

Two roles share a local model. The investigator selects read-only tools. The document analyst selects one passage or abstains after a keyword search using the current question. The search falls back to the previous question only when no searchable terms remain. Python quotes the passage verbatim, checks the number of matches independently with dynamic programming and flags competing explanations, multiple deposits, excess deposits, unmatched gaps and shortfalls of at least 5%. These are review prompts. A wrong citation can still be selected. Check the file yourself.

- CSV is the ledger. PDF and Excel are supporting evidence. Use trusted fictional files only. Limit each to 1 MB and 150 text chunks. Text PDFs allow 12 pages. XLSX allows 150 rows and 24 columns per sheet. No OCR or formula evaluation.
- SQLite stores extracted text and the last 20 turns per batch under `~/.kusuri`. Reopen the same ledger in the same row order. Follow-ups use the previous question from the same exclusion scenario. Adding or replacing an attachment resets all turns for the batch. **Clear case** deletes the stored excerpts and conversations for that batch. Local data and exports are unencrypted.
- The offline HTML replays only the original ledger investigations. It has no persistent memory or attachment processing.

### Optional Docker setup

Create a local `.env` containing `KUSURI_PASSWORD=` followed by a random hexadecimal password. Run `docker compose up --build` and visit http://127.0.0.1:8765 after the model downloads. PostgreSQL and Ollama use private service addresses and named volumes. Stop with `docker compose down`. For native PostgreSQL set DATABASE_URL to a dedicated local PostgreSQL database before starting Python. Use one desk process.

## The design decision

A text model can mistake an amount match for a cause. It also sometimes picks the wrong tool. Every investigation therefore includes a full combinatorial check even if the model spends its first three turns inspecting categories. A wrong choice can change the investigation order and the suggested document, but cannot change the gap, records or number of matches.

| Component | Responsibility |
|---|---|
| ledger.py | Parse CSV into integer cents. Enumerate subsets by size. Count every exact path and show at most eight. |
| agent.py | Use the local Ollama chat API with a JSON schema restricted to currently allowed tools. Read the result and choose the next action. |
| app.py | Serve the UI and validate requests on loopback. Limit concurrent model investigations to one. |
| static/ | Review the source rows, try exclusions and export a case with a tool trace. |
| bench.py | Measure the first tool against ten labeled English prompts. Save the results in docs/benchmark.json. |
| replay.py | Build the standalone demo from sample data and real recorded tool selections. |

The investigator has at most four tool steps. An additional local model call can select an excerpt. A category can only be inspected once. The combine tool checks the entire included set. Finish is available only after verification. Python supplies all computed amounts and conclusions. The trace records tool names, source IDs and results. The program offers no shell, payment, web search or arbitrary file tools.

To rank a follow-up question, partition all exact paths by whether a given record occurs. Pick the record that minimizes the larger branch. This gives the smallest worst-case number of remaining paths after a yes/no answer. Ties use reference order. The counts are possibilities, not probabilities. Two records with the same amount but distinct IDs count separately.

## Input contract

Use the [synthetic CSV](examples/settlements.csv). The header is exactly `batch,id,kind,eur`. Each row belongs to one preassigned batch. IDs are unique across the file. Use positive amounts with two decimal places. Types are sale, deposit, refund, fee, hold and delay. Sales and deposits are observations. All four other kinds are independent candidate deductions. Do not include values already netted from the gross sales.

The demo accepts up to 1,000 records across 30 batches and at most 16 deductions per batch. The UI limits files to 200 KB. At 16 candidates the largest search inspects 65,535 nonempty subsets. Enumeration is exponential. The cap keeps it practical for small, pre-grouped examples. Real processor data would require currencies, dates, settlement IDs and mutually exclusive transaction rules.

Balanced means the totals agree. Candidate means one set fits. Ambiguous means several fit. Unresolved means no included set fits. Overpaid means deposits exceed sales. None proves a payment cleared or authorizes an accounting entry.

## Verification

```sh
python -m unittest discover -s tests -v
python -m pip install playwright
python -m playwright install chromium --only-shell
python tests/browser.py
python tests/browser.py --live
python bench.py
python replay.py
python tests/replay_ui.py
```

Install requirements.txt before testing. The browser checks require Playwright. The live browser check and benchmark require Ollama with the model installed. The live test replaces the screenshot. The benchmark replaces the recorded sample and the replay builder refreshes the demo. CI runs the deterministic tests and browser checks without downloading model weights. See [the evaluation](docs/evaluation.md) and [the Albanian interview guide](LEXO-FILLIMISHT.md).

## Boundaries

Use fictional data. This is a single-user learning project. The server has no account system, persistent ledger, or bank connection. The current and previous questions, numeric summaries and up to three matching excerpts can reach local Ollama. Excerpts may contain record IDs. The separate review note stays in the tab until export. Exports include the batch records and are plain JSON. Use a trusted local Ollama installation and keep the web server on loopback.

Developed with Codex assistance. The agent logic and tools belong to the application. Qwen3 is an existing model served by Ollama. No model weights are included.

## Recheck an export

Keep the source CSV separately. From inside the project folder run the following, replacing the JSON path with the file you downloaded.

```sh
python verify.py kusuri-KS-1042.json examples/settlements.csv
```

The verifier recomputes the selected batch from the supplied source and the recorded exclusions. It checks rows, totals, candidate sets, the proposed split and any agent status. A mismatch returns exit code 1. This is a reproducibility check. It cannot prove the source is authentic, the exclusions are justified or the model actually made a recorded call.
