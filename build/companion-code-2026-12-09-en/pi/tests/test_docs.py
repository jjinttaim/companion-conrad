"""설명서 대조: 문서에 적힌 명령과 경로와 장 번호가 코드와 맞는지.

설명서를 따라 하다가 "그런 옵션은 없다"거나 "그런 파일은 없다"를 만나지 않게 합니다. 명령을 실제로 실행하지는
않고, 명령줄 해석기(argparse)가 받아들이는지만 봅니다. 실제 실행은 test_cli.py, test_runner.py 등이 봅니다.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from companion import __main__ as cli
from companion.experiment import dropin, runner

ROOT = Path(__file__).resolve().parents[2]
TEXT_SUFFIXES = {".md", ".py", ".sh", ".yaml", ".h", ".ino", ".c", ".service", ".target", ".example", ".desktop"}
SKIP_PARTS = {"__pycache__", ".pytest_cache", "tests", "venv", "verification_logs", "simulation_out", "screens"}


def repo_files(suffixes=TEXT_SUFFIXES) -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if p.is_file() and p.suffix in suffixes and not (set(rel.parts) & SKIP_PARTS):
            out.append(p)
    return sorted(out)


def markdown_files() -> list[Path]:
    return repo_files({".md"})


FENCE = re.compile(r"^```[^\n]*\n(.*?)^```", re.S | re.M)


def code_lines(text: str) -> list[str]:
    """마크다운의 코드 칸 안의 줄들. 줄 끝의 \\ 로 이어 쓴 줄은 한 줄로 합칩니다."""
    lines = []
    for block in FENCE.findall(text):
        lines += re.sub(r"\\\n\s*", " ", block).splitlines()
    return lines


def inline_code(text: str) -> list[str]:
    """코드 칸 밖의 `한 줄 코드` 들."""
    return re.findall(r"`([^`\n]+)`", FENCE.sub("", text))


def doc_commands(marker: str) -> list[tuple[str, str]]:
    """(문서 이름, 명령 줄) 목록. 코드 칸과 본문 속 `한 줄 코드` 를 모두 봅니다.

    자리표시(<...>, ...)가 있는 줄은 뺍니다. 본문 속 `한 줄 코드` 가 이름만 말하는 것이면
    (예: `audit_experiment.sh`, `python -m companion experiment`) 명령이 아니므로 뺍니다."""
    found = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        candidates = [(line, False) for line in code_lines(text)] + [(span, True) for span in inline_code(text)]
        for line, inline in candidates:
            if marker not in line or "..." in line or "<" in line:
                continue
            if inline and len(after(line, marker)) < (2 if after(line, marker)[:1] == ["experiment"] else 1):
                continue
            found.append((str(path.relative_to(ROOT)), line.strip()))
    return found


def after(line: str, marker: str) -> list[str]:
    """명령 줄에서 marker(모듈이나 스크립트 이름) 뒤의 낱말들."""
    words = segment(line, marker)
    if marker == "-m companion":
        i = words.index("-m")
        return words[i + 2:]
    return words[next(i for i, w in enumerate(words) if w.endswith(marker)) + 1:]


def segment(line: str, marker: str) -> list[str]:
    """`cd ... && 명령 # 설명` 에서 명령 부분만 낱말로."""
    part = next(s for s in re.split(r"&&|;", line) if marker in s)
    return shlex.split(part, comments=True)


# ---------------------------------------------------------------------------
# python -m companion ...
# ---------------------------------------------------------------------------

COMPANION_LINES = doc_commands("-m companion")


def test_docs_have_companion_commands_to_check():
    assert len(COMPANION_LINES) >= 25
    docs = {d for d, _ in COMPANION_LINES}
    assert {"README.md", "deploy/README.md", "docs/EXPERIMENT.md", "firmware/README.md"} <= docs


@pytest.mark.parametrize("doc,line", COMPANION_LINES, ids=[f"{d}:{i}" for i, (d, _) in enumerate(COMPANION_LINES)])
def test_companion_commands_in_docs_parse(doc, line, capsys):
    argv = after(line, "-m companion")
    try:
        if argv[0] == "experiment":
            runner.build_parser().parse_args(argv[1:])
        else:
            cli.build_parser().parse_args(argv)
    except SystemExit:
        pytest.fail(f"a command in {doc} is not accepted: {line}\n{capsys.readouterr().err}")


# ---------------------------------------------------------------------------
# 셸 스크립트 옵션
# ---------------------------------------------------------------------------

def test_setup_and_check_options_in_docs_exist():
    allowed = {"--dry-run", "--hotspot", "--skip-packages"}
    lines = doc_commands("setup_pi.sh")
    assert lines
    for doc, line in lines:
        assert set(after(line, "setup_pi.sh")) <= allowed, f"{doc}: {line}"
    for doc, line in doc_commands("check_install.sh"):
        assert after(line, "check_install.sh") == [], f"{doc}: {line}"


def test_audit_experiment_lines_in_docs_are_accepted():
    """문서의 `audit_experiment.sh on ...` 줄을 스크립트가 부르는 것과 같은 검사에 넣어 봅니다."""
    lines = doc_commands("audit_experiment.sh")
    ons = 0
    for doc, line in lines:
        rest = after(line, "audit_experiment.sh")
        if rest[:1] == ["--dry-run"]:
            rest = rest[1:]
        assert rest and rest[0] in ("on", "off", "status"), f"{doc}: {line}"
        if rest[0] != "on":
            assert rest[1:] == [], f"{doc}: {line}"
            continue
        ons += 1
        said: list[str] = []
        code = runner.main(["audit-dropin", *rest[1:]], out=said.append)     # 스크립트가 부르는 바로 그 명령
        assert code == 0 and any(dropin.EXEC_START in s for s in said), f"{doc}: {line}\n{said}"
    assert ons >= 2


# ---------------------------------------------------------------------------
# 경로와 장 번호
# ---------------------------------------------------------------------------

PATH = re.compile(r"(?<![A-Za-z0-9_./-])(?:/opt/companion/)?((?:deploy|docs|firmware|pi)/[A-Za-z0-9_.\-/]*[A-Za-z0-9_\-/])")
# 설명서가 "만들어질 파일"로 말하는 것들 (저장소에는 없음)
GENERATED = {"firmware/host/judge_sim", "firmware/judge_idf/keys/secure_boot_signing_key.pem"}


def test_repository_paths_named_in_docs_and_code_exist():
    missing = []
    for path in repo_files():
        for m in PATH.finditer(path.read_text(encoding="utf-8", errors="replace")):
            rel = m.group(1).rstrip("/")
            if rel not in GENERATED and not (ROOT / rel).exists():
                missing.append(f"{path.relative_to(ROOT)}: {rel}")
    assert not missing, "\n".join(sorted(set(missing)))


def test_tool_scripts_named_in_docs_exist():
    missing = set()
    for path in repo_files():
        for m in re.finditer(r"(?<![a-z/])tools/([a-z_]+\.py)", path.read_text(encoding="utf-8", errors="replace")):
            name = m.group(1)
            if not ((ROOT / "pi" / "tools" / name).exists() or (ROOT / "firmware" / "tools" / name).exists()):
                missing.add(f"{path.relative_to(ROOT)}: tools/{name}")
    assert not missing, "\n".join(sorted(missing))


def headings(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("#")
            and not line.startswith("#!")]


# 가리키는 모양 셋: "EXPERIMENT.md 4.1" (한국어 주석), "EXPERIMENT.md 의 '제목'" 또는 "EXPERIMENT.md "제목"",
# 그리고 설명서와 프로그램이 화면에 내는 영어 글의 "docs/EXPERIMENT.md section 10".
REF = re.compile(
    r"(?P<dir>(?:docs|deploy|firmware|pi)/)?(?P<name>EXPERIMENT|LOCKING|VERIFICATION|README)\.md`?\)?\s*"
    r"(?:,?\s*section\s+(?P<sec>\d+(?:\.\d+)?)(?!\d)"
    r"|(?:의\s*)?(?:(?P<num>\d+(?:\.\d+)?)(?=\s*장|\s|\))|[\"'](?P<title>[^\"'\n]{2,40})[\"']))")


def section_refs() -> list[tuple[str, Path, str, str]]:
    refs = []
    for path in repo_files():
        for m in REF.finditer(path.read_text(encoding="utf-8", errors="replace")):
            name = m.group("name")
            if name == "README":
                if not m.group("dir"):
                    continue                          # 어느 README 인지 모름
                target = ROOT / m.group("dir") / "README.md"
            else:
                target = ROOT / "docs" / f"{name}.md"
            num = m.group("sec") or m.group("num")
            kind, value = ("num", num) if num else ("title", m.group("title"))
            refs.append((str(path.relative_to(ROOT)), target, kind, value))
    return refs


def test_section_references_point_to_real_headings():
    refs = section_refs()
    assert len(refs) >= 15
    bad = []
    for src, target, kind, value in refs:
        hs = headings(target)
        if kind == "num":
            ok = any(re.match(r"^#{2,4}\s+" + re.escape(value) + r"\.?\s", h) for h in hs)
        else:
            ok = any(value in h for h in hs)
        if not ok:
            bad.append(f"{src}: {target.relative_to(ROOT)} {value}")
    assert not bad, "\n".join(bad)


def test_operator_steps_name_headings_that_exist():
    """실험 진행 중 화면에 나오는 안내가 가리키는 절이 안내서에 있는지 (scenarios.py, train.py 의 글).

    화면에 나오는 안내는 영어라서 절을 번호로 가리킵니다 (docs/EXPERIMENT.md section 10). 번호만 맞춰 보면 안내서의
    절 순서가 바뀌었을 때 엉뚱한 절을 가리켜도 모르므로, 번호마다 그 절에 있어야 할 제목을 여기에 적어 두고 함께 봅니다.
    안내서의 절 번호나 제목을 바꾸면 이 표와 scenarios.py 의 글도 같이 고치세요."""
    expected = {"5": "The fake infected device stands in for the camera",
                "6": "How the laptop on the upper network reaches the camera",
                "9": "What to do between scenarios", "10": "Auditor stand-ins"}
    refs = [r for r in section_refs() if r[1].name == "EXPERIMENT.md"]
    from_steps = {r[3] for r in refs if r[2] == "num" and r[0] == "pi/companion/experiment/scenarios.py"}
    assert set(expected) <= from_steps, from_steps
    hs = headings(ROOT / "docs" / "EXPERIMENT.md")
    for num, title in expected.items():
        assert any(re.match(r"^#{2,4}\s+" + re.escape(num) + r"\.?\s", h) and title in h for h in hs), (num, title)
    named = [r[3] for r in refs if r[2] == "title"]
    assert any("Collecting the numbers the audit saw" in n for n in named)


def test_section_reference_forms():
    """가리키는 모양 셋을 모두 알아보는지, 그리고 문장 끝의 마침표에 속지 않는지."""
    def found(text: str) -> list[tuple]:
        return [(m.group("name"), m.group("sec") or m.group("num"), m.group("title")) for m in REF.finditer(text)]

    assert found("(docs/EXPERIMENT.md section 10).") == [("EXPERIMENT", "10", None)]
    assert found("see docs/EXPERIMENT.md section 9. Then") == [("EXPERIMENT", "9", None)]
    assert found("docs/EXPERIMENT.md, section 4.1") == [("EXPERIMENT", "4.1", None)]
    assert found("docs/EXPERIMENT.md 4.1 을 보세요") == [("EXPERIMENT", "4.1", None)]
    assert found("docs/EXPERIMENT.md 의 \"감사자 대역\"") == [("EXPERIMENT", None, "감사자 대역")]
    assert found("are described in docs/EXPERIMENT.md.") == []
    assert found('`firmware/README.md` "Setting thresholds"') == [("README", None, "Setting thresholds")]


def heading_slug(heading: str) -> str:
    """GitHub 이 제목에 붙이는 앵커 이름 (#15-when-time-is-short 같은 것)."""
    text = re.sub(r"[^\w\- ]", "", heading.lstrip("#").strip().lower())
    return text.replace(" ", "-")


def test_anchor_links_in_docs_point_to_headings():
    """설명서 안의 [section 15](#15-...) 같은 링크가 같은 문서의 실제 제목을 가리키는지."""
    links = 0
    bad = []
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        slugs = {heading_slug(h) for h in headings(path)}
        for anchor in re.findall(r"\]\(#([^)\s]+)\)", FENCE.sub("", text)):
            links += 1
            if anchor not in slugs:
                bad.append(f"{path.relative_to(ROOT)}: #{anchor}")
    assert links >= 10
    assert not bad, "\n".join(bad)
