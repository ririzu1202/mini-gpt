# F.* 함수 — `torch/nn/functional.py`

이 파일은 클래스가 아니라 함수 모음입니다. 01~03의 모듈 `forward`가 부르는 함수와, 프로젝트가 직접 부르는 `cross_entropy`만 골랐습니다.

| 함수 | 원본 줄 | 누가 부르나 |
|---|---|---|
| `linear` | L2382 (`_add_docstr` 한 줄, Python 본문 없음) | `nn.Linear.forward` |
| `dropout` | L1473–1498 | `nn.Dropout.forward` |
| `embedding` | L2509–2621 | `nn.Embedding.forward` |
| `cross_entropy` | L3478–3569 | 프로젝트 `train.py`의 `calc_loss_batch`, `finetune.py:148` |

## def dropout (원본 L1473–1498, 전체)

```python
def dropout(
    input: Tensor,
    p: float = 0.5,
    training: bool = True,
    inplace: bool = False,
) -> Tensor:
    r"""[번역] 학습 중에 입력 텐서의 원소 일부를 확률 p로 무작위로 0으로 만듭니다.

    베르누이 분포에서 뽑은 값을 씁니다.

    자세한 내용은 torch.nn.Dropout을 참고하세요.

    Args:
        p: 원소가 0이 될 확률. 기본값: 0.5
        training: True일 때만 dropout을 적용합니다. 기본값: True
        inplace: True이면 입력 텐서를 직접 바꿉니다(in-place). 기본값: False
    """
    if has_torch_function_unary(input):
        return handle_torch_function(
            dropout, (input,), input, p=p, training=training, inplace=inplace
        )
    if p < 0.0 or p > 1.0:
        raise ValueError(f"dropout probability has to be between 0 and 1, but got {p}")
    return (
        _VF.dropout_(input, p, training) if inplace else _VF.dropout(input, p, training)
    )
```

| 부분 | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `has_torch_function_unary` 분기 | 입력이 torch.Tensor를 상속한 특수 텐서일 때 그쪽 구현으로 넘김 | 일반 텐서에서는 건너뜀. `embedding`, `cross_entropy`에도 같은 첫 줄이 있음 |
| `p` 검사 | 모듈을 거치지 않고 `F.dropout`을 바로 부를 때를 위한 검사 | 모듈 쪽 검사는 `_DropoutNd.__init__`(03 문서) |
| `_VF.dropout` | 실제 0 만들기와 1/(1-p) 곱하기. `training=False`면 입력 그대로 | C++ 구현. 끝에 `_`가 붙은 `dropout_`은 in-place 버전 |

## def embedding (원본 L2509–2621, 전체)

```python
def embedding(
    input: Tensor,
    weight: Tensor,
    padding_idx: int | None = None,
    max_norm: float | None = None,
    norm_type: float = 2.0,
    scale_grad_by_freq: bool = False,
    sparse: bool = False,
) -> Tensor:
    r"""[번역] 고정된 사전과 크기에서 임베딩을 찾아오는 단순한 조회표(lookup table)를 만듭니다.

    이 모듈은 인덱스로 단어 임베딩을 가져올 때 자주 씁니다.
    입력은 인덱스 목록과 임베딩 행렬이고,
    출력은 그에 대응하는 단어 임베딩입니다.

    자세한 내용은 torch.nn.Embedding을 참고하세요.

    .. note::
        weight에서 padding_idx로 지정한 행에 대한 이 함수의 해석적(analytical) 기울기는
        수치적(numerical) 기울기와 다를 것으로 예상됩니다.

    .. note::
        torch.nn.Embedding은 생성할 때 weight의 padding_idx 행을 모두 0으로 초기화한다는 점에서
        이 함수와 다릅니다.

    Args:
        input (LongTensor): 임베딩 행렬의 인덱스가 담긴 텐서
        weight (Tensor): 임베딩 행렬(2차원이어야 함). 행 수는 가능한 최대 인덱스 + 1,
            열 수는 임베딩 크기
        padding_idx (int, optional): 지정하면 padding_idx 위치의 항목은 기울기에 기여하지 않습니다.
                                     따라서 padding_idx의 임베딩 벡터는 학습 중 갱신되지 않고
                                     고정된 "패딩" 값으로 남습니다.
        max_norm (float, optional): 지정하면 노름(norm)이 max_norm보다 큰 임베딩 벡터를
                                    노름이 max_norm이 되도록 다시 정규화합니다.
                                    주의: 이 옵션은 weight를 직접(in-place) 바꿉니다.
        norm_type (float, optional): max_norm 옵션에서 계산할 p-노름의 p. 기본값 2.
        scale_grad_by_freq (bool, optional): 지정하면 미니배치 안 단어 빈도의 역수로
                                                기울기 크기를 조절합니다. 기본값 False.
        sparse (bool, optional): True이면 weight에 대한 기울기가 희소(sparse) 텐서가 됩니다.
                                 희소 기울기는 torch.nn.Embedding의 Notes를 참고하세요.

    Shape:
        - 입력: 꺼낼 인덱스가 담긴 임의 모양의 LongTensor
        - Weight: 모양이 (V, embedding_dim)인 실수형 임베딩 행렬.
          V = 최대 인덱스 + 1, embedding_dim = 임베딩 크기
        - 출력: (*, embedding_dim). *는 입력 모양

    Examples::

        >>> # [번역] 인덱스 4개씩 담긴 샘플 2개짜리 배치
        >>> input = torch.tensor([[1, 2, 4, 5], [4, 3, 2, 9]])
        >>> # [번역] 크기 3인 텐서 10개를 담은 임베딩 행렬
        >>> embedding_matrix = torch.rand(10, 3)
        >>> # xdoctest: +IGNORE_WANT("non-deterministic")
        >>> F.embedding(input, embedding_matrix)
        tensor([[[ 0.8490,  0.9625,  0.6753],
                 [ 0.9666,  0.7761,  0.6108],
                 [ 0.6246,  0.9751,  0.3618],
                 [ 0.4161,  0.2419,  0.7383]],

                [[ 0.6246,  0.9751,  0.3618],
                 [ 0.0237,  0.7794,  0.0528],
                 [ 0.9666,  0.7761,  0.6108],
                 [ 0.3385,  0.8612,  0.1867]]])

        >>> # [번역] padding_idx를 쓰는 예
        >>> weights = torch.rand(10, 3)
        >>> weights[0, :].zero_()
        >>> embedding_matrix = weights
        >>> input = torch.tensor([[0, 2, 0, 5]])
        >>> F.embedding(input, embedding_matrix, padding_idx=0)
        tensor([[[ 0.0000,  0.0000,  0.0000],
                 [ 0.5609,  0.5384,  0.8720],
                 [ 0.0000,  0.0000,  0.0000],
                 [ 0.6262,  0.2438,  0.7471]]])
    """
    if has_torch_function_variadic(input, weight):
        return handle_torch_function(
            embedding,
            (input, weight),
            input,
            weight,
            padding_idx=padding_idx,
            max_norm=max_norm,
            norm_type=norm_type,
            scale_grad_by_freq=scale_grad_by_freq,
            sparse=sparse,
        )
    if padding_idx is not None:
        if padding_idx > 0:
            if padding_idx >= weight.size(0):
                raise AssertionError("Padding_idx must be within num_embeddings")
        elif padding_idx < 0:
            if padding_idx < -weight.size(0):
                raise AssertionError("Padding_idx must be within num_embeddings")
            padding_idx = weight.size(0) + padding_idx
    else:
        padding_idx = -1
    if max_norm is not None:
        # [번역] Note [embedding_renorm contiguous]
        # [번역] embedding_renorm_은 어차피 input에 .contiguous()를 부르므로
        # [번역] 여기서 미리 불러 두고, 아래 embedding 호출에서도
        # [번역] 메모리 연속성(locality) 이점을 얻습니다.
        input = input.contiguous()
        # [번역] Note [embedding_renorm set_grad_enabled]
        # [번역] XXX: 아래와 같은 동작입니다
        # [번역] with torch.no_grad():
        # [번역]   torch.embedding_renorm_
        # [번역] TorchScript가 set_grad_enabled를 지원하면 이 함수를 없앨 것
        _no_grad_embedding_renorm_(weight, input, max_norm, norm_type)
    return torch.embedding(weight, input, padding_idx, scale_grad_by_freq, sparse)
```

| 부분 | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `padding_idx` 검사 | `Embedding.__init__`과 같은 범위 검사. `None`이면 C++에 "없음"을 뜻하는 `-1`을 넘김 | 모듈 없이 `F.embedding`을 바로 부르는 경우까지 막음 |
| `max_norm` 분기 | 큰 벡터의 길이를 잘라 줄임. weight를 직접 바꿈 | 프로젝트는 `max_norm`을 쓰지 않아 건너뜀 |
| `torch.embedding(...)` | 실제 행 꺼내기. 인자 순서가 `(weight, input)`으로 뒤집혀 있음 | C++ 구현. `nn.Embedding.forward` → 여기 → C++ |

## def cross_entropy (원본 L3478–3569, 전체)

```python
def cross_entropy(
    input: Tensor,
    target: Tensor,
    weight: Tensor | None = None,
    size_average: bool | None = None,
    ignore_index: int = -100,
    reduce: bool | None = None,
    reduction: str = "mean",
    label_smoothing: float = 0.0,
) -> Tensor:
    r"""[번역] 입력 logit과 정답 사이의 교차 엔트로피(cross entropy) 손실을 계산합니다.

    자세한 내용은 torch.nn.CrossEntropyLoss를 참고하세요.

    Args:
        input (Tensor) : 정규화하지 않은 예측 logit.
            지원하는 모양은 아래 Shape를 참고하세요.
        target (Tensor) : 정답 클래스 인덱스 또는 클래스 확률.
            지원하는 모양은 아래 Shape를 참고하세요.
        weight (Tensor, optional): 클래스마다 직접 주는 가중치.
            주면 크기가 C인 텐서여야 합니다
        size_average (bool, optional): 더 이상 쓰지 않음(reduction 참고).
        ignore_index (int, optional): 무시할 정답 값을 지정합니다. 이 값은
            입력 기울기에 기여하지 않습니다. size_average가
            True이면 무시하지 않은 정답만으로 평균을 냅니다. ignore_index는
            target이 클래스 인덱스일 때만 쓸 수 있습니다.
            기본값: -100
        reduce (bool, optional): 더 이상 쓰지 않음(reduction 참고).
        reduction (str, optional): 출력에 적용할 축약 방식:
            'none' | 'mean' | 'sum'. 'none': 축약하지 않음,
            'mean': 출력 합을 출력 원소 수로 나눔, 'sum': 출력을 모두 더함.
            참고: size_average와 reduce는 폐기 예정이며, 그 전까지는
            둘 중 하나라도 지정하면 reduction을 덮어씁니다. 기본값: 'mean'
        label_smoothing (float, optional): [0.0, 1.0] 범위의 실수. 손실 계산 시
            평활화(smoothing) 정도를 정하며, 0.0은 평활화하지 않음을 뜻합니다. 정답은
            원래 정답과 균등분포를 섞은 값이 됩니다. 다음 논문 참고:
            `Rethinking the Inception Architecture for Computer Vision <https://arxiv.org/abs/1512.00567>`__. 기본값: 0.0

    Shape:
        - 입력: (C), (N, C) 또는 K차원 손실이면 (N, C, d_1, d_2, ..., d_K), K >= 1
        - 정답: 클래스 인덱스이면 모양은 (), (N) 또는 K차원 손실이면 (N, d_1, d_2, ..., d_K), K >= 1이고
          각 값은 [0, C) 범위여야 합니다.
          클래스 확률이면 입력과 같은 모양이고 각 값은 [0, 1] 범위여야 합니다.

        여기서:

            C = 클래스 수
            N = 배치 크기

    Examples::

        >>> # [번역] 정답이 클래스 인덱스인 예
        >>> input = torch.randn(3, 5, requires_grad=True)
        >>> target = torch.randint(5, (3,), dtype=torch.int64)
        >>> loss = F.cross_entropy(input, target)
        >>> loss.backward()
        >>>
        >>> # [번역] 정답이 클래스 확률인 예
        >>> input = torch.randn(3, 5, requires_grad=True)
        >>> target = torch.randn(3, 5).softmax(dim=1)
        >>> loss = F.cross_entropy(input, target)
        >>> loss.backward()
    """
    if has_torch_function_variadic(input, target, weight):
        return handle_torch_function(
            cross_entropy,
            (input, target, weight),
            input,
            target,
            weight=weight,
            size_average=size_average,
            ignore_index=ignore_index,
            reduce=reduce,
            reduction=reduction,
            label_smoothing=label_smoothing,
        )
    if size_average is not None or reduce is not None:
        reduction = _Reduction.legacy_get_string(size_average, reduce)
    return torch._C._nn.cross_entropy_loss(
        input,
        target,
        weight,
        # pyrefly: ignore [bad-argument-type]
        _Reduction.get_enum(reduction),
        ignore_index,
        label_smoothing,
    )
```

docstring의 `.. math::` 블록(원본 L3526–3530)은 LaTeX 수식이라 평문으로 바꿔 적었습니다.

| 부분 | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `size_average`/`reduce` 분기 | 옛 인자를 쓴 코드를 새 `reduction` 문자열로 바꿈 | 새 코드는 `reduction`만 쓰면 됨 |
| `cross_entropy_loss(...)` | log_softmax와 정답 위치 값 고르기(NLL)를 한 번에 계산 | C++ 구현. 그래서 logits에 softmax를 먼저 하면 안 됨 |
| 입력 모양 `(N, C)` | GPT의 `(B, T, V)` logits는 3차원이라 그대로 넣으면 C 자리가 T가 됨 | 프로젝트 `train.py:35` TODO가 "(N, 클래스 수)로 맞춰라"라고 하는 이유. 맞추는 방법은 과제라 적지 않음 |
