# LLM-Powered File System Assistant

A command-line assistant that uses an LLM (Google Gemini) with **function calling** to work with resume files. You ask in plain English. The model decides which file tools to call, Python runs them, and the model answers using the results.

```
You:  Find resumes mentioning Python experience
  -> calling list_files({"directory": "data/resumes"})
  -> calling search_in_file({"filepath": "data/resumes/resume_jane_smith.docx", "keyword": "Python"})
  -> calling search_in_file({"filepath": "data/resumes/resume_john_doe.pdf", "keyword": "Python"})
  ...
Assistant: Jane Smith and John Doe mention Python experience.
```

## Learning objectives covered

- **LLM function calling / tool use:** the model chooses and calls tools (`llm_file_assistant.py`)
- **Structured tool interfaces:** each tool has a name, a description and a JSON Schema for its parameters
- **File I/O:** reading, listing, writing and searching files (`fs_tools.py`)
- **Parsing documents:** text extraction from PDF, DOCX and TXT files

## Project structure

```
llm-file-system-assistant/
├── data/
│   ├── resumes/                  # 8 fictional sample resumes
│   │   ├── resume_alex_chen.txt
│   │   ├── resume_david_kim.pdf
│   │   ├── resume_emily_brown.docx
│   │   ├── resume_jane_smith.docx
│   │   ├── resume_john_doe.pdf
│   │   ├── resume_marcus_johnson.docx
│   │   ├── resume_priya_patel.pdf
│   │   └── resume_sofia_garcia.txt
│   └── summaries/                # summaries written by the assistant
├── docs/
│   └── DEMO.md                   # script for the demo video
├── src/llm_file_system_assistant/
│   ├── __init__.py               # entry point for the command
│   ├── fs_tools.py               # Part A: file system tools
│   └── llm_file_assistant.py     # Part B: LLM integration
├── tests/
│   └── test_fs_tools.py
├── .env.example
├── pyproject.toml
└── requirements.txt              # for pip users
```

## Setup

You need Python 3.13+ and a free Gemini API key from https://aistudio.google.com/apikey.

**With [uv](https://docs.astral.sh/uv/) (recommended):**

```bash
uv sync                  # install dependencies
cp .env.example .env     # then paste your key into .env
```

**With pip:**

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .                 # installs the llm-file-system-assistant command
cp .env.example .env
```

With pip, drop the `uv run` prefix from the commands below.

`.env`:

```
GEMINI_API_KEY=your-key-here
```

## Usage

Ask a single question:

```bash
uv run llm-file-system-assistant "Read all resumes in the resumes folder"
uv run llm-file-system-assistant "Find resumes mentioning Python experience"
uv run llm-file-system-assistant "Create a summary file for resume_john_doe.pdf"
```

The last command writes `data/summaries/resume_john_doe_summary.md`.

With the sample data, the Python search should return John Doe, Jane Smith, Priya Patel and David Kim. The other four resumes don't mention Python, so you can check that the search excludes them.

Or start an interactive chat (type `exit` to quit):

```bash
uv run llm-file-system-assistant
```

Each tool call is printed as `-> calling ...`, so you can watch the function calling happen.

## Part A: File system tools (`fs_tools.py`)

| Function | What it does | Returns |
|---|---|---|
| `read_file(filepath)` | Extracts text from PDF, DOCX (paragraphs and tables) or TXT | `{"success", "content", "metadata": {name, type, size_bytes, modified, word_count}}` |
| `list_files(directory, extension=None)` | Lists files, optionally filtered by extension such as `".pdf"` | list of `{name, path, size_bytes, modified}` |
| `write_file(filepath, content)` | Writes text and creates missing folders | `{"success", "filepath", "bytes_written"}` |
| `search_in_file(filepath, keyword)` | Case-insensitive search | `{"success", "keyword", "match_count", "matches": [{line_number, line, context}]}` |

**Error handling:** instead of crashing, `read_file`, `write_file` and `search_in_file` return `{"success": False, "error": "..."}` for problems such as a missing file, an unsupported file type or an empty keyword. `list_files` raises `FileNotFoundError` for a missing folder; the assistant catches it and passes the error to the model.

## Part B: LLM integration (`llm_file_assistant.py`)

How function calling works:

1. **Describe the tools:** `TOOLS` tells the model each tool's name, purpose and parameters (JSON Schema).
2. **Send the question:** the model either answers or replies with `tool_calls` (a tool name plus JSON arguments).
3. **Run the tool:** `run_tool()` looks the function up in `TOOL_FUNCTIONS`, runs it, and returns the result as JSON.
4. **Send the result back:** the result goes back to the model as a `"tool"` message.
5. **Repeat** until the model replies with plain text. That reply is the final answer.

Gemini provides an OpenAI-compatible API, so the code uses the `openai` Python package with Google's base URL. The same loop works with OpenAI if you change the `base_url`, key and model.

## Configuration

Set these in `.env`:

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | (required) | Your Gemini API key |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Model to use, e.g. `gemini-2.5-flash` |

## Troubleshooting

- **`GEMINI_API_KEY is not set`:** create `.env` from `.env.example` and add your key.
- **`API error: Error code: 429`:** you hit a free-tier limit.
  - A per-minute limit: the app waits 30 seconds and retries automatically.
  - A per-day limit: Google's message says "per day". Wait for the reset, or switch to another model with `GEMINI_MODEL`, since each model has its own quota.
  - One question can use several requests, because each round of tool calls is one request. Check your usage at https://ai.dev/rate-limit.
- **`503` "high demand":** the model is temporarily overloaded. Try again later or use another model.

## Demo video

Watch a 2–3 minute walkthrough of tool calling in action: _add link here_

The script and shot list are in [docs/DEMO.md](docs/DEMO.md).

## Tests

```bash
uv run pytest -v
```

The tests cover all four file tools and don't call the API.
