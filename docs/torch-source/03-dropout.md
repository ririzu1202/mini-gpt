# nn.Dropout — `torch/nn/modules/dropout.py`

## class _DropoutNd (원본 L17–32, 전체)

```python
class _DropoutNd(Module):
    __constants__ = ["p", "inplace"]
    p: float
    inplace: bool

    def __init__(self, p: float = 0.5, inplace: bool = False) -> None:
        super().__init__()
        if p < 0 or p > 1:
            raise ValueError(
                f"dropout probability has to be between 0 and 1, but got {p}"
            )
        self.p = p
        self.inplace = inplace

    def extra_repr(self) -> str:
        return f"p={self.p}, inplace={self.inplace}"
```

### def별 역할·연결

| def | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `__init__` | 확률 `p`가 0~1인지 검사하고 저장. 학습할 파라미터는 없음 | `Dropout`, `Dropout1d/2d/3d` 등이 모두 이 부모를 물려받음 |
| `extra_repr` | `print(model)`에 `p=0.1, inplace=False` 표시 | `Module.__repr__`이 호출 |

## class Dropout (원본 L35–73, 전체)

```python
class Dropout(_DropoutNd):
    r"""[번역] 학습 중에 입력 텐서의 원소 일부를 확률 p로 무작위로 0으로 만듭니다.

    0이 될 원소는 forward를 부를 때마다 새로 고르며, 베르누이 분포에서 독립적으로 뽑습니다.

    각 채널은 forward 호출마다 독립적으로 0이 됩니다.

    이 방법은 정규화(regularization)와 뉴런 간 공적응(co-adaptation) 방지에 효과가 있다고
    다음 논문에서 보였습니다:
    `Improving neural networks by preventing co-adaptation of feature
    detectors`_ .

    또한 학습 중에는 출력에 1/(1-p)를 곱합니다. 그래서 평가(evaluation) 때는
    이 모듈이 입력을 그대로 돌려주는 항등 함수가 됩니다.

    Args:
        p: 원소가 0이 될 확률. 기본값: 0.5
        inplace: True이면 입력 텐서를 직접 바꿉니다(in-place). 기본값: False

    Shape:
        - 입력: (*). 아무 모양이나 가능
        - 출력: (*). 입력과 같은 모양

    Examples::

        >>> m = nn.Dropout(p=0.2)
        >>> input = torch.randn(20, 16)
        >>> output = m(input)

    .. _Improving neural networks by preventing co-adaptation of feature
        detectors: https://arxiv.org/abs/1207.0580
    """

    def forward(self, input: Tensor) -> Tensor:
        """[번역]
        순전파(forward pass)를 실행합니다.
        """
        return F.dropout(input, self.p, self.training, self.inplace)
```

### def별 역할·연결

| def | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `forward` | `self.training` 값을 `F.dropout`에 넘김. 학습 모드면 끄고 키우고, 평가 모드면 그대로 통과 | `self.training`은 `model.train()` / `model.eval()`이 바꿈. 프로젝트: `train.py:64,68,73,81,96`, `finetune.py:126,169,173,185,214`. 사용처: `attention.py:31`, `model.py:76,96` |

## 별개로 볼 것
- `Dropout`에는 `__init__`이 없습니다. `nn.Dropout(0.1)`은 부모 `_DropoutNd.__init__`이 처리합니다.
- 평가할 때 `model.eval()`을 빠뜨리면 dropout이 계속 켜져 있어서 같은 입력에도 결과가 매번 달라집니다.
