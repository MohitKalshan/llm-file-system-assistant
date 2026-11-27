from pathlib import Path

from llm_file_system_assistant.fs_tools import (
    read_file,
    list_files,
    write_file,
    search_in_file,
)


def test_read_file(tmp_path):
    file = tmp_path / "resume.txt"
    file.write_text("John Doe\nPython Developer")

    result = read_file(str(file))

    assert result["success"] is True
    assert "Python Developer" in result["content"]


def test_list_files(tmp_path):
    (tmp_path / "resume.txt").write_text("John")
    (tmp_path / "resume.pdf").write_text("dummy")

    result = list_files(str(tmp_path), ".txt")

    assert len(result) == 1
    assert result[0]["name"] == "resume.txt"


def test_write_file(tmp_path):
    file = tmp_path / "summaries" / "summary.txt"

    result = write_file(str(file), "Python Developer")

    assert result["success"] is True
    assert file.exists()


def test_search_in_file(tmp_path):
    file = tmp_path / "resume.txt"
    file.write_text("John Doe\nPython Developer\nReact Developer")

    result = search_in_file(str(file), "python")

    assert result["success"] is True
    assert result["match_count"] == 1
    assert result["matches"][0]["line_number"] == 2
