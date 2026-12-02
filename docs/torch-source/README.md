# PyTorch 원본 읽기 모음

- 기준: 프로젝트 `.venv`에 설치된 torch 2.15.0+cpu (2026-12-01 확인)
- 원본 위치: `.venv/Lib/site-packages/torch/` 아래
- 표기 규칙
  - 코드 줄은 원본 그대로 두었습니다. 줄 번호는 각 블록 위 `원본 L시작–끝`에 적었습니다.
  - 원본 주석(`#`)과 docstring(`"""`)은 한국어로 번역했습니다. 번역한 줄은 `# [번역]`, `"""[번역]`으로 시작합니다.
  - 필요 없는 메서드는 빼고, 뺀 범위를 `생략:`으로 적었습니다.
  - 블록마다 아래에 "def별 역할·연결" 표를 붙였습니다.

| 문서 | 원본 파일 | 프로젝트에서 쓰는 곳 |
|---|---|---|
| [01-linear.md](01-linear.md) | `nn/modules/linear.py` | `src/attention.py:27-30`, `src/model.py:100` |
| [02-embedding.md](02-embedding.md) | `nn/modules/sparse.py` | `src/model.py:94-95` |
| [03-dropout.md](03-dropout.md) | `nn/modules/dropout.py` | `src/attention.py:31`, `src/model.py:76,96` |
| [04-sequential.md](04-sequential.md) | `nn/modules/container.py` | `src/model.py:97` |
| [07-functional.md](07-functional.md) | `nn/functional.py` | 위 모듈들의 `forward`, `src/train.py`, `src/finetune.py:148` |

읽는 순서는 01 → 02 → 03 → 04 → 07을 권합니다. 모듈(`nn.*`)이 결국 `F.*` 함수를 부른다는 점을 07에서 한 번에 확인할 수 있습니다.
