"""Compatibility entry point. Check the current projects without overwriting them."""

from pathlib import Path
from fit_models import update

if __name__ == "__main__":
    for kind in ("Rear", "Side"):
        (pcb,) = (Path(__file__).parent / kind).rglob("*.epcb2")
        original = pcb.read_text(encoding="utf8")
        assert original == update(original)
        print(kind, "official model corrections present")
