import pytest

from backend.app.utils import safe_stem_for_download, slugify_filename


@pytest.mark.parametrize(
    "original,expected",
    [
        (
            "4.质量管理体系与保证措施-质量要求进行逐级分解措施.md",
            "4.质量管理体系与保证措施-质量要求进行逐级分解措施.md",
        ),
        (
            "project plan: draft.md",
            "project plan- draft.md",
        ),
        (
            "../../secret.md",
            "secret.md",
        ),
        (
            "   .md",
            "document.md",
        ),
        (
            "zero\u200bwidth.md",
            "zerowidth.md",
        ),
    ],
)
def test_slugify_filename_preserves_readable_names(original: str, expected: str) -> None:
    assert slugify_filename(original) == expected


@pytest.mark.parametrize(
    "original,expected",
    [
        (
            "4.质量管理体系与保证措施-质量要求进行逐级分解措施.md",
            "4.质量管理体系与保证措施-质量要求进行逐级分解措施",
        ),
        ("../../secret.md", "secret"),
        ("   .md", "document"),
    ],
)
def test_safe_stem_for_download(original: str, expected: str) -> None:
    assert safe_stem_for_download(original) == expected
