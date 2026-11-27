"""A Gemini-powered assistant that can call the file system tools.

How function calling works:
  1. We describe our tools to the model (name, description, parameters).
  2. The model decides whether to answer directly or ask us to run a tool.
  3. We run the tool in Python and send the result back to the model.
  4. Repeat until the model gives a final text answer.

Run:
    uv run llm-file-system-assistant "Read all resumes in the data/resumes folder"
"""

import json
import os
import sys
import time

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError, RateLimitError

from llm_file_system_assistant.fs_tools import list_files, read_file, search_in_file, write_file

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

# Gemini offers an OpenAI-compatible API, so we can use the openai package with Google's URL.
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

SYSTEM_PROMPT = (
    "You are a resume assistant. Use the tools to work with files. "
    "Resumes are in 'data/resumes'. If you don't know a filename, use list_files first. "
    "Only write files when the user asks you to. "
    "To create a summary: read the resume, write the summary yourself (name, skills, "
    "experience, education), then save it with write_file to "
    "'data/summaries/<resume name>_summary.md'."
)

# Maps the tool name the model uses to the Python function we run.
TOOL_FUNCTIONS = {
    "read_file": read_file,
    "list_files": list_files,
    "write_file": write_file,
    "search_in_file": search_in_file,
}

# Tool descriptions sent to the model (JSON Schema for the parameters).
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a resume file (PDF, DOCX or TXT) and return its text and metadata.",
            "parameters": {
                "type": "object",
                "properties": {"filepath": {"type": "string", "description": "Path to the file."}},
                "required": ["filepath"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "List files in a directory with name, size and modified date.",
            "parameters": {
                "type": "object",
                "properties": {
                    "directory": {"type": "string", "description": "Directory to list."},
                    "extension": {"type": "string", "description": "Optional filter, e.g. '.pdf'."},
                },
                "required": ["directory"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "Write text content to a file. Creates folders if needed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Path to write to."},
                    "content": {"type": "string", "description": "Text to write."},
                },
                "required": ["filepath", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_in_file",
            "description": "Search a file for a keyword (case-insensitive). Returns matches with context.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string", "description": "Path to the file."},
                    "keyword": {"type": "string", "description": "Word or phrase to search for."},
                },
                "required": ["filepath", "keyword"],
            },
        },
    },
]


def run_tool(name: str, arguments: str) -> str:
    """Run the tool the model asked for and return the result as a JSON string."""
    try:
        args = json.loads(arguments)
        result = TOOL_FUNCTIONS[name](**args)
    except Exception as e:
        result = {"success": False, "error": str(e)}
    return json.dumps(result)


def call_model(client: OpenAI, messages: list):
    """Call the model. If we hit the free-tier rate limit, wait and try again."""
    for attempt in range(1, 4):
        try:
            return client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        except RateLimitError:
            if attempt == 3:
                raise
            print("  (rate limit reached, waiting 30 seconds...)")
            time.sleep(30)


def ask(client: OpenAI, messages: list, question: str) -> str:
    """Send a question to the model, running tools until it gives a final answer."""
    messages.append({"role": "user", "content": question})

    while True:
        response = call_model(client, messages)
        message = response.choices[0].message
        messages.append(message)

        # No tool calls means the model has given its final answer.
        if not message.tool_calls:
            return message.content

        # Run each requested tool and send its result back to the model.
        for tool_call in message.tool_calls:
            print(f"  -> calling {tool_call.function.name}({tool_call.function.arguments})")
            result = run_tool(tool_call.function.name, tool_call.function.arguments)
            messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})


def main():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY is not set. Add it to your .env file.")
        sys.exit(1)
    client = OpenAI(api_key=api_key, base_url=GEMINI_BASE_URL)
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    try:
        # One question from the command line...
        if len(sys.argv) > 1:
            print(ask(client, messages, " ".join(sys.argv[1:])))
            return

        # ...or an interactive chat.
        print("Ask about your resumes (type 'exit' to quit).")
        while True:
            question = input("\nYou: ").strip()
            if question.lower() in ("exit", "quit"):
                break
            if question:
                print("Assistant:", ask(client, messages, question))
    except OpenAIError as e:
        # API problems (quota, bad key, network) get a short message instead of a traceback.
        print(f"API error: {e}")
        details = getattr(e, "body", None)
        if details:
            print(details)  # Google's explanation, e.g. which quota was exceeded
        sys.exit(1)


if __name__ == "__main__":
    main()
