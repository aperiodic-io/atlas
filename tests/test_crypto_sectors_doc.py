from pathlib import Path

from atlas.categories import ASSET_CATEGORIES

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "crypto-sectors.md"


def test_sector_guide_lists_every_atlas_category():
    text = GUIDE.read_text(encoding="utf-8")
    missing = [name for name in ASSET_CATEGORIES if f"`{name}`" not in text]
    assert not missing, f"docs/crypto-sectors.md does not list {missing}"
