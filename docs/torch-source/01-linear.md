# nn.Linear — `torch/nn/modules/linear.py`

## class Linear (원본 L53–140, 전체)

```python
class Linear(Module):
    r"""[번역] 입력에 아핀 선형 변환을 적용합니다: y = xA^T + b

    이 모듈은 TensorFloat32를 지원합니다.

    일부 ROCm 장치에서 float16 입력을 쓰면 backward에 다른 정밀도를 사용합니다.

    Args:
        in_features: 입력 샘플 하나의 크기
        out_features: 출력 샘플 하나의 크기
        bias: False로 두면 더하는 편향(bias)을 학습하지 않습니다. 기본값: True

    Shape:
        - 입력: (*, H_in). *는 0개 이상의 아무 차원이고 H_in = in_features
        - 출력: (*, H_out). 마지막 차원만 빼고 입력과 모양이 같고 H_out = out_features

    Attributes:
        weight: 학습되는 가중치. 모양은 (out_features, in_features).
            초기값은 U(-sqrt(k), sqrt(k))에서 뽑고, k = 1 / in_features
        bias:   학습되는 편향. 모양은 (out_features).
                bias가 True이면 초기값은 U(-sqrt(k), sqrt(k))에서 뽑고, k = 1 / in_features

    Examples::

        >>> m = nn.Linear(20, 30)
        >>> input = torch.randn(128, 20)
        >>> output = m(input)
        >>> print(output.size())
        torch.Size([128, 30])
    """

    __constants__ = ["in_features", "out_features"]
    in_features: int
    out_features: int
    weight: Tensor

    def __init__(
        self,
        in_features: int,
        out_features: int,
        bias: bool = True,
        device=None,
        dtype=None,
    ) -> None:
        factory_kwargs = {"device": device, "dtype": dtype}
        super().__init__()
        self.in_features = in_features
        self.out_features = out_features
        self.weight = Parameter(
            torch.empty((out_features, in_features), **factory_kwargs)
        )
        if bias:
            self.bias = Parameter(torch.empty(out_features, **factory_kwargs))
        else:
            self.register_parameter("bias", None)
        self.reset_parameters()

    def reset_parameters(self) -> None:
        """[번역]
        __init__에서 쓰는 초기화 방식으로 파라미터를 다시 초기화합니다.
        """
        # [번역] kaiming_uniform에 a=sqrt(5)를 주는 것은
        # [번역] uniform(-1/sqrt(in_features), 1/sqrt(in_features))로 초기화하는 것과 같습니다. 자세한 내용은
        # [번역] https://github.com/pytorch/pytorch/issues/57109 참고
        init.kaiming_uniform_(self.weight, a=math.sqrt(5))
        if self.bias is not None:
            fan_in, _ = init._calculate_fan_in_and_fan_out(self.weight)
            bound = 1 / math.sqrt(fan_in) if fan_in > 0 else 0
            init.uniform_(self.bias, -bound, bound)

    def forward(self, input: Tensor) -> Tensor:
        """[번역]
        순전파(forward pass)를 실행합니다.
        """
        return F.linear(input, self.weight, self.bias)

    def extra_repr(self) -> str:
        """[번역]
        print할 때 붙는 추가 설명 문자열을 돌려줍니다.
        """
        return f"in_features={self.in_features}, out_features={self.out_features}, bias={self.bias is not None}"
```

### def별 역할·연결

| def | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `__init__` | `weight (out, in)`과 `bias (out,)`을 `Parameter`로 만들어 학습 대상으로 등록 | 프로젝트: `attention.py:27-30`(Q·K·V·출력 투영), `model.py:100`(`out_head`, `bias=False`) |
| `reset_parameters` | `torch.empty`로 만든 빈 텐서에 초기값을 채움 | `__init__` 마지막 줄에서 호출. `init.kaiming_uniform_`(`torch/nn/init.py`) 사용 |
| `forward` | 실제 계산은 하지 않고 `F.linear`에 weight·bias를 넘김 | `m(x)` → `Module.__call__` → `forward`. 계산 본체는 C++이라 Python 원본 없음(07 문서 참고) |
| `extra_repr` | `print(model)`에 `in_features=...` 표시 | `Module.__repr__`이 호출 |

## 별개로 볼 것
- `F.linear`는 `torch/nn/functional.py:2382`에 `linear = _add_docstr(...)` 한 줄로 정의되어 있고, Python `def`는 없습니다. C++ 함수에 설명문(docstring)만 붙여 둔 것이라 계산 코드는 Python 원본으로 볼 수 없습니다.
