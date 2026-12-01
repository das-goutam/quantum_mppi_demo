"""The one-page documentation must match the folder pages it is built from."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_one_page_is_up_to_date():
    r = subprocess.run([sys.executable, "-I", str(ROOT / "docs" / "build_one_page.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_one_page_links_resolve():
    text = (ROOT / "ONE_PAGE.md").read_text()
    sys.path.insert(0, str(ROOT / "docs"))
    import build_one_page
    ids = set(re.findall(r'<a id="([^"]+)"', text)) | set(build_one_page.headings(text))
    for m in re.finditer(r'(?:\]\(|src=")([^)"\s]+)', text):
        target = m.group(1)
        if target.startswith(("http", "mailto")):
            continue
        if target.startswith("#"):
            assert target[1:] in ids, target
        else:
            assert (ROOT / target.split("#")[0]).exists(), target


def test_every_folder_page_links_to_its_part():
    text = (ROOT / "ONE_PAGE.md").read_text()
    for page in ["README.md", "docs/how_it_works.md", "docs/worked_example.md", "docs/code_guide.md",
                 "docs/experiments.md", "hardware/README.md", "docs/faq.md", "results/README.md"]:
        head = "\n".join((ROOT / page).read_text().splitlines()[:4])
        m = re.search(r"\(([^)]*ONE_PAGE\.md)#(part-[a-z-]+)\)", head)
        assert m, page
        assert f'<a id="{m.group(2)}"></a>' in text, page
