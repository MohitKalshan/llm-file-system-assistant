# Demo video script (2–3 minutes)

The goal of the video is to show **function calling in action**: the model picks a tool, Python runs it, and the model answers from the result. The `-> calling ...` lines in the terminal make each tool call visible.

## Before recording

- Run `uv sync` and confirm `.env` holds a working `GEMINI_API_KEY`.
- Delete old output so the summary is created live: `rm -f data/summaries/*_summary.md`
- Make the terminal font large (about 18pt) and clear the screen.
- Do one practice run. Each question makes several API requests, and the free tier has a per-minute limit.
- Record with QuickTime (`File > New Screen Recording`) or `Cmd+Shift+5` on macOS, or OBS on any OS.

## Shot list

| Time | Show | Say |
|---|---|---|
| 0:00–0:20 | README title, then `tree data src` | "This is an LLM file system assistant. Gemini reads, lists, searches and writes resume files through function calling. There are 8 sample resumes in PDF, DOCX and TXT." |
| 0:20–0:50 | `fs_tools.py`, then the `TOOLS` list in `llm_file_assistant.py` | "These are four plain Python functions. Here each one is described to the model with a name, a description and a JSON Schema for its parameters." |
| 0:50–1:05 | The `ask()` loop | "The loop sends the question, runs any tool the model asks for, sends the result back, and stops when the model replies with text." |
| 1:05–1:30 | Run demo 1 | "First I ask it to list the resumes. It calls `list_files` on its own." |
| 1:30–2:05 | Run demo 2 | "Now a search. It lists the folder, then calls `search_in_file` once per resume, and names the four candidates with Python." |
| 2:05–2:40 | Run demo 3, then `cat` the new file | "Last, a write. It reads the PDF, writes a summary and saves it with `write_file`. Here is the file it created." |
| 2:40–2:55 | Run demo 4 | "Errors don't crash the program. A missing file comes back as an error, and the model explains it." |

## Commands

```bash
# 1. List
uv run llm-file-system-assistant "List all resumes and their file types"

# 2. Search (expected: John Doe, Jane Smith, Priya Patel, David Kim)
uv run llm-file-system-assistant "Find resumes mentioning Python experience"

# 3. Write
uv run llm-file-system-assistant "Create a summary file for resume_priya_patel.pdf"
cat data/summaries/resume_priya_patel_summary.md

# 4. Error handling
uv run llm-file-system-assistant "Read resume_nobody.pdf"
```

If a `429` rate-limit message appears while you record, the app waits 30 seconds and retries. Cut the pause in editing.
