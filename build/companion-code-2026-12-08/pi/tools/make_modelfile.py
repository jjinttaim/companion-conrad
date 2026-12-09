#!/usr/bin/env python3
"""기기 안 감사 A(Ollama)의 Modelfile 을 만듭니다.

    python tools/make_modelfile.py > ../deploy/ollama/Modelfile
    python tools/make_modelfile.py --base qwen3.5:2b        # 더 큰 모델로 시험할 때
    python tools/make_modelfile.py --check ../deploy/ollama/Modelfile   # 들어 있는 파일이 코드와 같은지 확인

역할 글은 코드(companion/audit/llm_audit.py 의 SYSTEM_PROMPT)에서 그대로 가져옵니다. 판정 기준은
companion/audit/rule.py 한 곳에만 있고, 그 값이 바뀌면 이 파일을 다시 만들어야 합니다 (시험이 알려 줍니다).
학습(파인튜닝)은 하지 않습니다. 기본 모델에 역할 글과 답 길이만 정해 줍니다.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from companion.audit.llm_audit import SYSTEM_PROMPT  # noqa: E402

DEFAULT_BASE = "qwen3.5:0.8b"


def modelfile(base: str = DEFAULT_BASE) -> str:
    if '"""' in SYSTEM_PROMPT:
        raise ValueError("역할 글에 따옴표 세 개가 들어 있어 Modelfile 에 넣을 수 없습니다")
    return (
        "# CompAnIon 기기 안 감사 A. 이 파일은 pi/tools/make_modelfile.py 가 만든 것입니다. 손으로 고치지 마세요.\n"
        "#   ollama pull " + base + "\n"
        "#   ollama create companion-audit -f Modelfile\n"
        "# 입력은 숫자와 정해진 낱말뿐이고, 답은 NORMAL, REVIEW, HIGH_RISK 중 한 낱말입니다.\n"
        f"FROM {base}\n"
        "PARAMETER temperature 0\n"
        "PARAMETER num_predict 16\n"
        f'SYSTEM """{SYSTEM_PROMPT}"""\n'
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="감사 A 의 Ollama Modelfile 만들기")
    ap.add_argument("--base", default=DEFAULT_BASE, help=f"기본 모델 (기본: {DEFAULT_BASE})")
    ap.add_argument("--check", metavar="FILE", help="이 파일이 지금 코드로 만든 것과 같은지만 확인")
    a = ap.parse_args(argv)
    text = modelfile(a.base)
    if a.check:
        with open(a.check, "r", encoding="utf-8") as f:
            same = f.read() == text
        print("같음" if same else f"다름: python tools/make_modelfile.py > {a.check} 로 다시 만드세요")
        return 0 if same else 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
