from pathlib import Path

from devworkwire.features.import_.application.folder_preview import preview_folder


def write_epic(folder: Path) -> None:
    (folder / "epic.md").write_text("# Epic: Saved searches\n", encoding="utf-8")


def test_preview_folder_parses_epic_and_story_priorities(tmp_path: Path) -> None:
    write_epic(tmp_path)
    (tmp_path / "stories.md").write_text(
        """# Stories for Epic: Saved searches

### US-1: Save a search
**Priority**: Must Have

---

### US-2: Rename a search
**Priority**: Should Have
""",
        encoding="utf-8",
    )

    preview = preview_folder(str(tmp_path))

    assert preview.errors == []
    assert preview.epic is not None
    assert preview.epic.title == "Saved searches"
    assert [(story.story_id, story.title) for story in preview.stories] == [
        ("US-1", "Save a search"),
        ("US-2", "Rename a search"),
    ]
    first, second = preview.stories
    assert first.item is not None and first.item.priority is not None
    assert first.item.title == first.title
    assert first.item.priority.name == "Must Have"
    assert second.item is not None and second.item.priority is not None
    assert second.item.title == second.title
    assert second.item.priority.name == "Should Have"


def test_preview_folder_accepts_missing_stories_file(tmp_path: Path) -> None:
    write_epic(tmp_path)

    preview = preview_folder(str(tmp_path))

    assert preview.errors == []
    assert preview.epic_title == "Saved searches"
    assert preview.stories == []


def test_preview_folder_reports_invalid_story_heading(tmp_path: Path) -> None:
    write_epic(tmp_path)
    (tmp_path / "stories.md").write_text(
        "# Stories for Epic: Saved searches\n\n## US-1: Save a search\n",
        encoding="utf-8",
    )

    preview = preview_folder(str(tmp_path))

    assert preview.stories == []
    issue, = preview.errors
    assert issue.file == "stories.md"
    assert issue.line == 3
    assert "### <id>: <title>" in issue.message


def test_preview_folder_reports_duplicate_ids_regardless_of_case(tmp_path: Path) -> None:
    write_epic(tmp_path)
    (tmp_path / "stories.md").write_text(
        "### US-1: Save a search\n\n"
        "### us-1: Rename a search\n"
        "### US-1: Delete a search\n"
        "### Us-2: Share a search\n",
        encoding="utf-8",
    )

    preview = preview_folder(str(tmp_path))

    assert [str(issue) for issue in preview.errors] == [
        "stories.md:3: Duplicate story ID: us-1",
        "stories.md:4: Duplicate story ID: US-1",
    ]
    first, mixed_case, exact, unique = preview.stories
    assert first.item is not None
    assert mixed_case.item is None
    assert exact.item is None
    assert unique.story_id == "Us-2"
    assert unique.item is not None
