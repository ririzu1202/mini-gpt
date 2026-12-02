# nn.Embedding — `torch/nn/modules/sparse.py`

## class Embedding (원본 L14–264 중 필요한 부분)

- 생략: L15–133 class docstring. 앞부분 요지 번역: "고정된 크기의 사전(dictionary)에서 임베딩을 저장해 두고, 인덱스로 꺼내 쓰는 단순한 조회표(lookup table)입니다. 입력은 인덱스 목록이고, 출력은 그에 대응하는 단어 임베딩입니다. weight는 (num_embeddings, embedding_dim) 모양이고 N(0, 1)로 초기화됩니다."
- 생략: L199–211 `extra_repr`(print 문자열), L265 이후 `EmbeddingBag` 클래스

```python
class Embedding(Module):
    def __init__(
        self,
        num_embeddings: int,
        embedding_dim: int,
        padding_idx: int | None = None,
        max_norm: float | None = None,
        norm_type: float = 2.0,
        scale_grad_by_freq: bool = False,
        sparse: bool = False,
        _weight: Tensor | None = None,
        _freeze: bool = False,
        device=None,
        dtype=None,
    ) -> None:
        factory_kwargs = {"device": device, "dtype": dtype}
        super().__init__()
        self.num_embeddings = num_embeddings
        self.embedding_dim = embedding_dim
        if padding_idx is not None:
            if padding_idx > 0:
                if padding_idx >= self.num_embeddings:
                    raise AssertionError("Padding_idx must be within num_embeddings")
            elif padding_idx < 0:
                if padding_idx < -self.num_embeddings:
                    raise AssertionError("Padding_idx must be within num_embeddings")
                padding_idx = self.num_embeddings + padding_idx
        self.padding_idx = padding_idx
        self.max_norm = max_norm
        self.norm_type = norm_type
        self.scale_grad_by_freq = scale_grad_by_freq
        if _weight is None:
            self.weight = Parameter(
                torch.empty((num_embeddings, embedding_dim), **factory_kwargs),
                requires_grad=not _freeze,
            )
            self.reset_parameters()
        else:
            if _weight.shape != (num_embeddings, embedding_dim):
                raise AssertionError(
                    "Shape of weight does not match num_embeddings and embedding_dim"
                )
            self.weight = Parameter(_weight, requires_grad=not _freeze)

        self.sparse = sparse

    def reset_parameters(self) -> None:
        init.normal_(self.weight)
        self._fill_padding_idx_with_zero()

    def _fill_padding_idx_with_zero(self) -> None:
        if self.padding_idx is not None:
            with torch.no_grad():
                self.weight[self.padding_idx].fill_(0)

    def forward(self, input: Tensor) -> Tensor:
        return F.embedding(
            input,
            self.weight,
            self.padding_idx,
            self.max_norm,
            self.norm_type,
            self.scale_grad_by_freq,
            self.sparse,
        )

    @classmethod
    def from_pretrained(
        cls,
        embeddings,
        freeze=True,
        padding_idx=None,
        max_norm=None,
        norm_type=2.0,
        scale_grad_by_freq=False,
        sparse=False,
    ):
        r"""[번역] 주어진 2차원 FloatTensor로 Embedding 인스턴스를 만듭니다.

        Args:
            embeddings (Tensor): Embedding의 가중치가 담긴 FloatTensor.
                첫 번째 차원은 num_embeddings로, 두 번째 차원은 embedding_dim으로 넘어갑니다.
            freeze (bool, optional): True이면 학습 중에 이 텐서를 갱신하지 않습니다.
                embedding.weight.requires_grad = False와 같습니다. 기본값: True
            padding_idx (int, optional): 지정하면 padding_idx 위치의 항목은 기울기(gradient)에 기여하지 않습니다.
                                         따라서 padding_idx의 임베딩 벡터는 학습 중에 갱신되지 않고
                                         고정된 "패딩" 값으로 남습니다.
            max_norm (float, optional): 모듈 초기화 설명을 참고하세요.
            norm_type (float, optional): 모듈 초기화 설명을 참고하세요. 기본값 2.
            scale_grad_by_freq (bool, optional): 모듈 초기화 설명을 참고하세요. 기본값 False.
            sparse (bool, optional): 모듈 초기화 설명을 참고하세요.

        Examples::

            >>> # [번역] 미리 학습된 가중치가 담긴 FloatTensor
            >>> weight = torch.FloatTensor([[1, 2.3, 3], [4, 5.1, 6.3]])
            >>> embedding = nn.Embedding.from_pretrained(weight)
            >>> # [번역] 인덱스 1의 임베딩 가져오기
            >>> input = torch.LongTensor([1])
            >>> # xdoctest: +IGNORE_WANT("non-deterministic")
            >>> embedding(input)
            tensor([[ 4.0000,  5.1000,  6.3000]])
        """
        if embeddings.dim() != 2:
            raise AssertionError("Embeddings parameter is expected to be 2-dimensional")
        rows, cols = embeddings.shape
        embedding = cls(
            num_embeddings=rows,
            embedding_dim=cols,
            _weight=embeddings,
            _freeze=freeze,
            padding_idx=padding_idx,
            max_norm=max_norm,
            norm_type=norm_type,
            scale_grad_by_freq=scale_grad_by_freq,
            sparse=sparse,
        )
        return embedding
```

원본 L134–197은 주석이 없어서 번역할 문장이 없습니다.

### def별 역할·연결

| def | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `__init__` | `(단어 수, 차원)` 크기의 표 `weight`를 만들고, `padding_idx`가 범위 안인지 검사. 음수 `padding_idx`는 뒤에서 센 위치로 바꿈 | 프로젝트: `model.py:94` 토큰 표(`vocab_size`행), `model.py:95` 위치 표(`context_length`행) |
| `reset_parameters` | 표 전체를 N(0,1)로 채움. Linear(균등분포)와 초기화 방식이 다름 | `__init__`에서 `_weight`가 없을 때만 호출 |
| `_fill_padding_idx_with_zero` | 패딩 토큰 행을 0으로 만듦. `no_grad` 안에서 해서 이 대입이 학습 기록에 남지 않게 함 | `reset_parameters`가 호출. 이 프로젝트는 `padding_idx`를 쓰지 않아 실행되어도 아무것도 하지 않음 |
| `forward` | 입력 id로 `weight`의 행을 꺼내는 일을 `F.embedding`에 넘김 | `F.embedding` → `torch.embedding`(C++). 07 문서 참고 |
| `from_pretrained` | 이미 있는 가중치 텐서로 Embedding을 만듦. 기본값이 `freeze=True`라 학습하지 않음 | `__init__`의 `_weight`, `_freeze` 인자를 쓰는 유일한 공식 경로. 과제 규칙상 외부 pretrained 사용 금지라 이 프로젝트에서는 쓰지 않음 |
