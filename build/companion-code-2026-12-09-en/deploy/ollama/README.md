# 기기 안 감사 A (Ollama)

숫자 감사관이 "검토"나 "위험"이라고 한 통신을 한 번 더 보는 언어 모델입니다. 라즈베리파이 안에서 돌고,
인터넷이 필요 없습니다. 받는 입력은 숫자와 정해진 낱말뿐이고(기기 이름, 사람의 말, 도메인 이름 같은
자유로운 글자는 가지 않습니다), 답은 `NORMAL`, `REVIEW`, `HIGH_RISK` 중 한 낱말입니다.

## 설치

```bash
curl -fsSL https://ollama.com/install.sh | sudo sh
ollama pull qwen3.5:0.8b
ollama create companion-audit -f /opt/companion/deploy/ollama/Modelfile
ollama run companion-audit "device_kind=camera tx_bytes_per_min=9000000 tx_vs_usual=25 external_ratio=1.0 new_destinations=1 user_approved=0"
```

마지막 줄의 답이 `HIGH_RISK` 한 낱말이면 됩니다. 설정의 `audit.llm.model_a` 가 `companion-audit` 인지 확인합니다.

## 알아 둘 것

- `Modelfile` 은 `pi/tools/make_modelfile.py` 가 코드의 역할 글에서 만든 파일입니다. 판정 기준
  (`pi/companion/audit/rule.py`)을 바꾸면 다시 만들어야 하고, 안 만들면 시험(`test_deploy_files.py`)이 알려 줍니다.
- 학습(파인튜닝)은 하지 않습니다. 기본 모델에 역할 글과 답 길이만 정해 줍니다.
- 감사 A 가 5초 안에 답하지 못하거나 꺼져 있으면 고정 규칙이 대신 판정합니다 (`audit.llm.rule_fallback`).
  그러니 Ollama 가 없어도 CompAnIon 은 돕니다.
- 더 큰 모델로 바꿔 보려면: `python tools/make_modelfile.py --base qwen3.5:2b > Modelfile` 뒤에 `ollama create` 를 다시.

검증 상태: 코드가 Ollama 에 보내는 요청의 모양과 답 읽기는 가짜 서버로 시험했습니다. 진짜 Ollama 와
Qwen 3.5 로는 아직 돌려 보지 못했습니다. 1주차 확인 항목인 "Pi 5 에서 판정 5초 이내"는 팀이 재야 합니다.
모델 이름(`qwen3.5:0.8b`)은 2026-12-08 에 Ollama 모델 목록에서 확인했습니다.
