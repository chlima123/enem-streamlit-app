"""Parse selected_questions.md into a list of (year, question_number) tuples."""
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).parent.parent


def parse_selection(md_path: Path) -> List[Tuple[int, int]]:
    text = md_path.read_text(encoding="utf-8")
    pattern = r'-\s+ano:\s*(\d+)\s+questao:\s*(\d+)'
    items = re.findall(pattern, text)
    return [(int(year), int(q)) for year, q in items]


if __name__ == "__main__":
    md_path = ROOT / "data" / "selected_questions.md"
    items = parse_selection(md_path)
    print(f"Found {len(items)} questions:")
    for year, q in items:
        print(f"  ENEM {year} - Q{q}")
