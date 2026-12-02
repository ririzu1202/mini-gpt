# nn.Sequential — `torch/nn/modules/container.py`

## class Sequential (원본 L59–338 중 필요한 부분)

- 생략: L60–105 class docstring. 요지 번역: "순서대로 담는 컨테이너입니다. 생성자에 넘긴 순서대로 모듈이 추가되고, `OrderedDict`로 넘길 수도 있습니다. `forward()`는 입력을 첫 모듈에 넣고, 그 출력을 다음 모듈의 입력으로 차례로 이어서(chain) 마지막 모듈의 출력을 돌려줍니다. `ModuleList`는 모듈을 담는 리스트일 뿐이고, `Sequential`은 층이 차례로 연결된다는 점이 다릅니다."
- 생략: L106 `_modules` 타입 표기, L146–162 `__setitem__`·`__delitem__`, L167–245 `__add__`·`pop`·`__mul__` 등 연산자, L250–252 `__dir__`, L282 이후 `insert`·`extend`

```python
class Sequential(Module):
    @overload
    def __init__(self, *args: Module) -> None: ...

    # pyrefly: ignore [inconsistent-overload]
    def __init__(self, arg: OrderedDict[str, Module]) -> None: ...

    def __init__(self, *args):
        super().__init__()
        if len(args) == 1 and isinstance(args[0], OrderedDict):
            for key, module in args[0].items():
                self.add_module(key, module)
        else:
            for idx, module in enumerate(args):
                self.add_module(str(idx), module)

    def _get_item_by_idx(self, iterator: Iterable[_V], idx: int) -> _V:
        """[번역] iterator의 idx번째 항목을 가져옵니다."""
        size = len(self)
        idx = operator.index(idx)
        if not -size <= idx < size:
            raise IndexError(f"index {idx} is out of range")
        idx %= size
        return next(islice(iterator, idx, None))

    @overload
    def __getitem__(self, idx: slice) -> Sequential: ...

    @overload
    def __getitem__(self, idx: int) -> Module: ...

    @_copy_to_script_wrapper
    def __getitem__(self, idx: slice | int) -> Sequential | Module:
        if isinstance(idx, slice):
            return self.__class__(OrderedDict(list(self._modules.items())[idx]))
        else:
            return self._get_item_by_idx(self._modules.values(), idx)

    @_copy_to_script_wrapper
    def __len__(self) -> int:
        return len(self._modules)

    @_copy_to_script_wrapper
    def __iter__(self) -> Iterator[Module]:
        return iter(self._modules.values())

    def forward(self, input):
        """[번역]
        순전파(forward pass)를 실행합니다.
        """
        for module in self:
            input = module(input)
        return input

    def append(self, module: Module) -> Self:
        r"""[번역] 주어진 모듈을 맨 뒤에 붙입니다.

        Args:
            module (nn.Module): 붙일 모듈

        Example::

            >>> import torch.nn as nn
            >>> n = nn.Sequential(nn.Linear(1, 2), nn.Linear(2, 3))
            >>> n.append(nn.Linear(3, 4))
            Sequential(
                (0): Linear(in_features=1, out_features=2, bias=True)
                (1): Linear(in_features=2, out_features=3, bias=True)
                (2): Linear(in_features=3, out_features=4, bias=True)
            )

        """
        self.add_module(str(len(self)), module)
        return self
```

`# pyrefly: ignore [...]`는 설명 주석이 아니라 타입 검사기에 주는 지시라 번역하지 않았습니다.

### def별 역할·연결

| def | 무엇을 하려고 있나 | 어디와 연결되나 |
|---|---|---|
| `@overload __init__` 2개 | 타입 힌트 전용. 실행되지 않고 "모듈 여러 개" 또는 "OrderedDict 하나"를 받는다는 표시만 함 | 편집기 자동완성, 타입 검사기 |
| `__init__` (실제) | 받은 모듈마다 `add_module("0", ...)`, `add_module("1", ...)`로 이름을 붙여 등록 | `Module.add_module` → `self._modules`. 프로젝트: `model.py:97-98`에서 `*[TransformerBlock(cfg) ...]`로 n_layers개를 풀어서 넘김 |
| `_get_item_by_idx` | 음수 인덱스(`-1`)를 양수로 바꾸고 범위를 검사한 뒤 n번째 모듈을 꺼냄 | `__getitem__`이 정수 인덱스일 때 호출. `_modules`가 dict라 `[idx]`로 바로 꺼낼 수 없어서 `islice`로 건너뜀 |
| `__getitem__` | `seq[0]`은 모듈 하나, `seq[1:3]`은 새 Sequential을 돌려줌 | 특정 블록만 꺼내 볼 때 사용 |
| `__len__` | 담긴 모듈 수 | `append`가 다음 이름(`str(len(self))`)을 정할 때 사용 |
| `__iter__` | 등록 순서대로 모듈을 하나씩 내줌 | `forward`의 `for module in self`가 이것을 씀 |
| `forward` | 앞 모듈 출력을 다음 모듈 입력으로 넣는 반복문 4줄 | 프로젝트: `GPTModel.forward`에서 `self.trf_blocks(x)` 한 번으로 블록 전체 통과 |
| `append` | 맨 뒤에 모듈 하나 추가 | `__len__` + `add_module` 조합 |
