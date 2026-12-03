# gpt-lab-process.html 검사: 그림 기하, JSON·그림 일치, 문구, 인용 줄 대조(기준 파일)
# 사용: python -X utf8 docs/check_gpt_lab_process.py [html 경로]  (기본: 이 파일 옆 gpt-lab-process.html)
# 문서를 고친 뒤 돌린다. 인용 줄은 BASE 판의 파일에서 읽으므로 저장소에 새 커밋이 생겨도 결과가 바뀌지 않는다.
import json, re, subprocess, sys, os, tempfile

HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "gpt-lab-process.html")
h = open(HTML, encoding="utf-8").read()
ok = []


def check(name, cond):
    ok.append(cond)
    print(("PASS " if cond else "FAIL ") + name)


d = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', h, re.S).group(1))
check("JSON 파싱", True)
js = re.search(r'<script>(.*?)</script>', h, re.S).group(1)
f = os.path.join(tempfile.gettempdir(), "_page_inline.js")
open(f, "w", encoding="utf-8").write(js)
check("node --check", subprocess.run(["node", "--check", f]).returncode == 0)

svg = re.search(r'<svg id="flow".*?</svg>', h, re.S).group(0)
polys = {int(i): [tuple(map(float, p.split(","))) for p in pts.split()] for i, pts in re.findall(r'<polyline id="w(\d+)" class="[^"]+" points="([^"]+)"', svg)}
check("선 수 = JSON edges 수 = 10", len(polys) == len(d["edges"]) == 10)
check("선 좌표 = JSON 좌표", all(polys[i] == [tuple(map(float, p)) for p in e[5]] for i, e in enumerate(d["edges"])))
rects = {nid: tuple(map(float, (x, y, w, hh))) for nid, x, y, w, hh in re.findall(r'data-id="(P\d)"[^>]*><rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg)}
check("노드 10개, 좌표 = JSON", len(rects) == 10 and all(rects[k][:2] == tuple(map(float, v)) for k, v in d["nodes"].items()) and all(r[2] == d["nw"] for r in rects.values()))
check("판정 색 막대(vbar) 0개", 'class="vbar"' not in svg)

segs = [(i, a, b) for i, pts in polys.items() for a, b in zip(pts, pts[1:])]
check("모든 선분이 수평·수직", all(a[0] == b[0] or a[1] == b[1] for _, a, b in segs))


def inter(s, t):
    (a, b), (c, e) = s, t
    if a[1] == b[1] and c[0] == e[0]:  # s 수평, t 수직
        x, y = c[0], a[1]
        return min(a[0], b[0]) < x < max(a[0], b[0]) and min(c[1], e[1]) < y < max(c[1], e[1])
    if a[0] == b[0] and c[1] == e[1]:
        return inter(t, s)
    return False


cross = [(i, j) for i, a, b in segs for j, c, e in segs if i < j and inter((a, b), (c, e))]
check("선끼리 교차 0건 " + str(cross), not cross)


def through(a, b, r):  # 선분이 노드 내부를 지나는가 (테두리 끝점은 허용)
    x0, y0, w, hh = r
    x1, y1 = x0 + w, y0 + hh
    if a[1] == b[1]:
        y = a[1]
        return y0 < y < y1 and max(min(a[0], b[0]), x0) < min(max(a[0], b[0]), x1)
    x = a[0]
    return x0 < x < x1 and max(min(a[1], b[1]), y0) < min(max(a[1], b[1]), y1)


hit = [(i, n) for i, a, b in segs for n, r in rects.items() if through(a, b, r)]
check("선이 노드 내부를 지나지 않음 " + str(hit), not hit)
ends_ok = all(any(abs(p[0] - r[0]) < .1 or abs(p[0] - r[0] - r[2]) < .1 or abs(p[1] - r[1]) < .1 or abs(p[1] - r[1] - r[3]) < .1
                  for r in [rects[n]]) for e in d["edges"] for p, n in ((e[5][0], e[0]), (e[5][-1], e[1])))
check("선 시작·끝이 해당 노드 테두리 위", ends_ok)
badges = [tuple(map(float, b)) for b in re.findall(r'<g class="badge"><circle cx="([\d.]+)" cy="([\d.]+)"', svg)]


def dist(p, a, b):
    if a[1] == b[1]:
        x = min(max(p[0], min(a[0], b[0])), max(a[0], b[0]))
        return ((p[0] - x) ** 2 + (p[1] - a[1]) ** 2) ** .5
    y = min(max(p[1], min(a[1], b[1])), max(a[1], b[1]))
    return ((p[0] - a[0]) ** 2 + (p[1] - y) ** 2) ** .5


bad_b = [(k, i) for k, p in enumerate(badges) for i, a, b in segs if i != k and dist(p, a, b) < 10]
on_own = all(min(dist(p, a, b) for i, a, b in segs if i == k) < .1 for k, p in enumerate(badges))
check("번호 원 10개가 자기 선 위, 다른 선과 10px 이상 " + str(bad_b), len(badges) == 10 and on_own and not bad_b)
check("번호 원끼리 겹침 없음", all(((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5 > 20 for i, p in enumerate(badges) for q in badges[i + 1:]))
vb = list(map(float, re.search(r'viewBox="([^"]+)"', svg).group(1).split()))
check("모든 선·노드·원이 viewBox 안", all(0 <= x <= vb[2] and 0 <= y <= vb[3] for pts in polys.values() for x, y in pts)
      and all(r[0] + r[2] <= vb[2] and r[1] + r[3] <= vb[3] for r in rects.values()) and all(y - 9 >= 0 for _, y in badges))

# 막대
bars = re.search(r'<div class="box bars" role="group" aria-label="단계별.*?</div>\r?\n<table', h, re.S).group(0)
pairs = re.findall(r'<div class="dots">((?:<i></i>)*)((?:<i class="e"></i>)*)</div><span class="bv">통과해도 못 잡는 것 (\d+)', bars)
check("빈 곳 칸 = n칸 채움 + (4-n)칸 빈칸 (9개)", len(pairs) == 9 and all(a.count("<i>") == int(n) and a.count("<i>") + c.count("<i ") == 4 for a, c, n in pairs))
table = dict(re.findall(r'<tr><td>(P\d) [^<]+</td><td>\d+</td><td>(\d+)</td>', h))
check("빈 곳 칸 수 = 8.1 표 값", [int(n) for _, _, n in pairs] == [int(table[f"P{i}"]) for i in range(1, 10)])
tests = re.findall(r'class="seg run" style="width:([\d.]+)%"></div></div><span class="bv">테스트 (\d+)', bars)
check("테스트 막대 = n/17 (9개)", len(tests) == 9 and all(abs(float(w) - int(n) / 17 * 100) < .01 for w, n in tests))
check('role="img" 0건', 'role="img"' not in h)

# 색
check("출처 꼬리표에 파랑 0건", not re.search(r'class="st"[^>]*var\(--in\)', h))
check("범례 6칸", len(re.findall(r'<span style="border-color:var\(--\w+\)">', re.search(r'<div class="legend".*?</div>', h).group(0))) == 6)

# 문구
for s in ["파트 ", "Claude 작업", "11개 관점", "이 대화", "scratchpad", "제공 코드와 하지 않은 일", "제공 코드와 아직 하지 않은 일"]:
    check("남은 문자열 0건: " + s, s not in h)
check("10개 관점 = persp 수 = 카드 수, data-pid 0..9", len(d["persp"]) == 10 and "10개 관점" in h and "관점별 판정 (10개)" in h
      and re.findall(r'class="card persp" data-pid="(\d+)"', h) == [str(i) for i in range(10)]
      and all(f'aria-label="{p["name"]} 판정' in h for p in d["persp"]))
spec = re.findall(r'<span class="st[^"]*"[^>]*>(남음: [^<]+)</span>', h)
check("8건 내역 = 10.3 표 (1/3/4)", [spec.count(x) for x in ("남음: 명세가 정하지 않음", "남음: 제공 코드", "남음: 하지 않은 일")] == [1, 3, 4])
new_text = "반영 방식 명세가 정하지 않은 것 1, 제공 코드 3, 하지 않은 일 4 명세가 정하지 않은 자리 흐름 밖 검사 공정 저장소 밖 임시 폴더 이번 작업에서 굵은 막대 끝 가는 막대 끝 축이 다름 출처: 코드·외부(실선), 가정·미실행(점선) 문제: 판정 불가, 빈 곳, 남은 약점"
banned = ["명확", "정확", " 및 ", "필연적", "온전히", "무거운", "완전", "장난감", "인 것 같다", "로 보인다", "쯤", "적절히"]
check("새 문구 금지어 0건", not [b for b in banned if b in new_text])
# 세 번째 평가 반영분
for s in ["Claude", "두 파일", "P1 참고 줄", "적은 레이블 데이터로도 학습이 돈다."]:
    check("남은 문자열 0건: " + s, s not in h)
derived = re.findall(r'<tr data-stage="P\d"><td>(H\d+)</td>.*?<span class="st[^"]*"[^>]*>도출</span>', h)
spec_closed = set(re.findall(r'<td>(H\d+)</td><td>P\d</td><td><span class="st"[^>]*>닫힘</span>', h))
check(f"도출 {len(derived)}건 중 닫힘 {len(set(derived) & spec_closed)}건, 남은 것 {sorted(set(derived) - spec_closed)}",
      len(derived) == 17 and len(set(derived) & spec_closed) == 16 and sorted(set(derived) - spec_closed) == ["H9"])
after = re.search(r'<table class="after">.*?</table>', h, re.S).group(0)
check("8.3 행 17개, 0장의 '8.3 15번'이 가리키는 행 있음", after.count("<tr><td>") == 17 and "<tr><td>15</td><td>사전 학습 재사용 효과" in after)
check("'AI 도구로 가능' 0곳 (해당 행이 모두 docs 관련이라 삭제)", h.count("AI 도구로 가능") == 0)
new2 = ("docs/의 공정 문서를 고칠 생성기 도달하지 않는 코드다 공법 칸의 순서는 각 TODO docstring이 정한 범위만 옮겼다 읽는 순서 기술 설명만 필요하면 "
        "교재가 이 구조를 쓰는 이유는 적은 레이블 데이터로도 학습이 돌게 하려는 것이다 랜덤 초기화보다 나은지는 측정하지 않았다 "
        "기대값을 뒷받침하고 명세가 정하지 않은 자리다 결과를 해석하려고 재는 값이다 리뷰가 잘리는 비율 통과 기준 없음 분류에 쓰이지 않는다 "
        "사전 학습 재사용 효과 효과가 드러나지 않은 것이다 AI 도구로 가능")
check("세 번째 반영 문구 금지어 0건", not [b for b in banned if b in new2])
# 네 번째 평가 반영분
static = re.sub(r'<script.*?</script>', '', h, flags=re.S)
guide = re.search(r'<p class="sub">읽는 순서:.*?</p>', static).group(0)
check("11.7·미결 질문 0건 (정적+JSON), 읽는 순서가 10.6·10.7을 가리킴",
      "11.7" not in h and "미결" not in h and 'class="openq"' not in h and "10.6, 기술 선택에서 생기는 약점은 10.7)" in guide)
check("10장 첫 문단에 과제 완료선과 지금 걸린 관점", "10장의 판정은 과제 완료 기준이 아니다. 과제는 10.5의 1~4번에서 끝나고" in static and "5번부터는 외부 배포를 정한 뒤의 일이다.</p>" in static
      and "1~4가 끝나면 과제가 끝난다" in static)
check("4장 파라미터 설명에 계산 근거", "테스트 통과 수와 별개다" in static and "8.3 2번 selfcheck 출력에서 드러난다" in static)
t7 = re.search(r'<h2 id="s6">.*?</table>', static, re.S).group(0)
check("6장 대조표 14행, 새 2행이 각자 자리 뒤", t7.count("<tr><td>") == 14 and
      t7.index("<td>토큰화</td>") < t7.index("<td>BPE 앞 처리</td>") and t7.index("<td>분류 위치</td>") < t7.index("<td>분류 요약</td>"))
new3 = guide + re.search(r'<td>BPE 앞 처리</td>.*?</tr>', t7).group(0) + re.search(r'<td>분류 요약</td>.*?</tr>', t7).group(0) \
       + "10장의 판정은 과제 완료 기준이 아니다. 과제는 10.5의 1~4번에서 끝나고, 5번부터는 시중에 내기로 정한 뒤의 일이다." \
       + "설정값과 docstring 명세로 계산한 값이라 테스트 통과 수와 별개다. FeedForward.__init__(TODO)을 명세와 다르게 채우면 값이 달라지고"
check("네 번째 반영 문구 금지어 0건", not [b for b in banned if b in new3])
# docs 점검 대상 제외분
for s in ["torch-source", "torch 원문", "torch 해설", "docs/", "docs 1개", "생성기", "생성 스크립트", "공정 문서 HTML", "procdoc", "문서·기록", "licenses/LICENSE"]:
    check("남은 문자열 0건 (정적+JSON, 외부 URL 제외): " + s, s not in re.sub(r'https://[^\s<"]+', '', h))
inv = re.search(r'<h3>10\.0 점검 대상 \((\d)개\)</h3>.*?</table>', h, re.S)
check("10.0 제목 4개 = 표 4행", inv.group(1) == "4" and inv.group(0).count("<tr><td>") == 4)
road = re.search(r'<h3>10\.5 해결 순서</h3>.*?</table>', h, re.S).group(0)
nums = re.findall(r'<tr(?: class="line")?><td>(\d+)</td>', road)
check("10.5 '누가' 열 없음: 머리 4칸, 행마다 4칸, B2가 열을 가리키지 않음", "<th>누가</th>" not in road and road.count("<th>") == 4
      and all(len(re.findall(r"<td>", r)) == 4 for r in re.findall(r"<tr(?: class=\"line\")?>(.*?)</tr>", road)[1:]) and "&#x27;누가&#x27; 열" not in h)
check("10.5 번호 1~8 연속, 과제 완료선은 4번", nums == [str(i) for i in range(1, 9)] and '<tr class="line"><td>4</td>' in road and road.count('class="line"') == 1)
pm = re.search(r'<h3>11\.5 .*?</table>', h, re.S).group(0)
check("11.5 번호 1~6 연속", re.findall(r'<tr><td>(\d+)</td>', pm) == [str(i) for i in range(1, 7)])
refs = re.findall(r'10\.5의? ?(\d+)(?:~(\d+))?번', static)
check("10.5 번호 참조가 모두 1~8 안 " + str(refs), all(1 <= int(x) <= 8 for a, b in refs for x in (a, b) if x))
check("권리 상세 창 근거 4개, 판정 불가 유지", len(d["persp"][3]["evidence"]) == 4 and d["persp"][3]["verdict"] == "불가")
# 제조 비유 → 소프트웨어 용어
nostyle = re.sub(r'<style>.*?</style>', '', h, flags=re.S)
old_terms = ['공정', '생산', '원료', '투입', '공법', '산출', '불량', '가동', '조립', '완제품', '제품', '시중', '팔 수', '판매', '규격', '합격',
             '절단', '개조', '제작', '부품', '키트', '재료', '검사표', '운영 칸', '운영&#x27; 칸']
left = {t: len(re.findall(r'(?<![가-힣])' + re.escape(t), nostyle)) for t in old_terms}
left = {k: v for k, v in left.items() if v}
left['라인'] = len(re.findall(r'(?<![가-힣프])라인', nostyle))
left['출하'] = len(re.findall(r'(?<!호)출하', nostyle))
check("제조 용어 0건 (본문·aria·JSON·JS) " + str({k: v for k, v in left.items() if v}), not any(left.values()))


def jong(ch):
    o = ord(ch) - 0xAC00
    return o % 28 if 0 <= o < 11172 else None


bad_p = []
for w in ['단계', '파이프라인', '데이터', '구현 순서', '출력', '릴리스', '오류', '실행', '구성', '구현', '생성', '미세 조정', '모듈', '입력', '결과물', '최종 검증', '골격 코드']:
    b = jong(w[-1])
    wrong = (['는', '가', '를', '와'] + (['로'] if b != 8 else [])) if b else ['은', '이', '을', '과', '으로']
    bad_p += [w + p for p in wrong if re.search(r'(?<![가-힣])' + re.escape(w + p) + r'(?![가-힣])', nostyle)]
check("새 용어 뒤 조사가 받침과 맞음 " + str(bad_p), not bad_p)
titles = re.findall(r'<text class="t"[^>]*>([^<]+)</text>', svg)
dj = json.dumps(d, ensure_ascii=False)
check("SVG 노드 제목 10개가 모두 JSON에도 있음 " + str(titles), len(titles) == 10 and all(t in dj for t in titles))
check("영문 병기 4곳", all(x in h for x in ["파이프라인(pipeline)", "단계(stage)", "릴리스(release)", "미세 조정, fine-tuning", "골격 코드(scaffold)"]))
# 10.6 보안·성능 세부 점검과 책임
s96 = re.search(r'<h3>10\.6 보안·성능 세부 점검과 책임</h3>.*?(?=<h3>10\.7 )', h, re.S)
check("10.6이 10.5 뒤, 10.7 앞에 있음", bool(s96) and h.index("<h3>10.5 ") < s96.start())
s96 = s96.group(0) if s96 else ""
rows96 = re.findall(r'<tr><td>([SQ]\d)</td>(.*?)</tr>', s96)
check("보안 S1~S9, 성능 Q1~Q7, 제목 행 수와 일치",
      [r[0] for r in rows96] == [f"S{i}" for i in range(1, 10)] + [f"Q{i}" for i in range(1, 8)] and "보안 (9행)" in s96 and "성능 (7행)" in s96)
cells = [re.findall(r'<td>(.*?)</td>', r[1]) for r in rows96]
check("각 행 6칸(번호 제외)이 모두 채워짐", all(len(c) == 6 and all(x.strip() for x in c) for c in cells))
check("책임 칸이 정한 주체만 씀", all(re.fullmatch(r'(제공자|사용자|배포 결정자|없음)[^<]*', c[3]) for c in cells))
check("10.2 보안·성능 한 줄이 정적·JSON 같음, 10.6 가리킴",
      d["persp"][2]["line"] in h.replace(d["persp"][2]["line"], "", 0) and f'<p class="why">{d["persp"][2]["line"]}</p>' in h
      and f'<p class="why">{d["persp"][5]["line"]}</p>' in h and "(10.6)" in d["persp"][2]["line"] and "10.6)" in d["persp"][5]["line"])
check("'안전하게 짰다'는 10.6의 정정 설명에만 1건", h.count("안전하게 짰다") == 1 and "안전하게 짰다" in s96)
# 10.6이 인용한 코드 줄이 실제 그 내용인지 (저장소 src·tools·tests)
# 저장소 루트 = 이 스크립트(docs/)의 부모
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
assert os.path.isdir(os.path.join(root, "src")), root


BASE = "246bccb"  # 줄 번호 기준 판. 문서의 src·tests·tools 줄 번호는 이 판의 파일 기준이고, 해시는 문서에 적지 않는다
_src_cache = {}


def _lines(f):
    if f not in _src_cache:
        try:
            out = subprocess.run(["git", "-C", root, "show", f"{BASE}:{f}"], capture_output=True, check=True).stdout
            _src_cache[f] = out.decode("utf-8").splitlines()
        except (OSError, subprocess.CalledProcessError):
            _src_cache[f] = open(os.path.join(root, f), encoding="utf-8").read().splitlines()
            print(f"INFO {f}: 기준 판 {BASE}에서 못 읽어 작업 사본과 대조")
    return _src_cache[f]


def line(f, n):
    return _lines(f)[n - 1]


cites = [("src/train.py", 172, "weights_only=True"), ("src/train.py", 167, "torch.save"), ("src/bpe.py", 136, "bytes(v)"), ("src/bpe.py", 138, "tuple(p)"),
         ("src/bpe.py", 142, 'encode("utf-8")'), ("src/bpe.py", 143, "for rank, pair in enumerate(self.merges)"), ("src/finetune.py", 215, "tokenizer.encode(text)"),
         ("src/finetune.py", 219, "input_ids[:min(max_length"), ("src/finetune.py", 67, "tokenizer.encode"), ("src/finetune.py", 68, "max_length is None"),
         ("src/finetune.py", 33, 'label not in ("0", "1")'), ("src/finetune.py", 56, "json.loads(line)"), ("tools/selfcheck.py", 85, "subprocess.run(cmd"),
         ("tools/selfcheck.py", 83, "sys.executable"), ("tools/selfcheck.py", 118, '"--day", type=int'), ("src/attention.py", 34, "torch.triu"),
         ("src/train.py", 65, "no_grad"), ("src/train.py", 76, "no_grad"), ("src/train.py", 127, "no_grad"), ("src/finetune.py", 135, "no_grad"),
         ("src/finetune.py", 170, "no_grad"), ("src/finetune.py", 222, "no_grad"), ("tests/test_train.py", 94, "load_checkpoint"),
         ("src/dataset.py", 30, "torch.tensor"), ("src/bpe.py", 94, "TODO 3"), ("src/bpe.py", 106, "5)"), ("src/bpe.py", 139, "return self"), ("src/train.py", 176, "return model"), ("tools/selfcheck.py", 117, "ArgumentParser"), ("src/dataset.py", 18, "TODO")]
def hint(miss):
    return [f"{f}:{n} → 지금 {[i + 1 for i, l in enumerate(_lines(f)) if t in l][:3]}" for f, n, t in miss]


miss = [(f, n, t) for f, n, t in cites if t not in line(f, n)]
check(f"10.6 인용 줄 {len(cites)}개가 실제 코드와 일치 {hint(miss)}", not miss)
check("10.6 금지어 0건", not [b for b in banned if b in re.sub(r'<[^>]+>', ' ', s96)])
# 10.7 기술 선택에서 생기는 약점
s97 = re.search(r'<h3>10\.7 기술 선택에서 생기는 약점</h3>.*?(?=<h2 id="s11">)', h, re.S)
check("10.7이 10.6 뒤, 11장 앞에 있음", bool(s97) and h.index("<h3>10.6 ") < s97.start())
s97 = s97.group(0) if s97 else ""
rows97 = re.findall(r'<tr><td>(W\d)</td>(.*?)</tr>', s97)
check("10.7 W1~W8, 제목 행 수와 일치", [r[0] for r in rows97] == [f"W{i}" for i in range(1, 9)] and "기술 선택별 약점 (8행)" in s97)
check("10.7 각 행 6칸(번호 제외)이 모두 채워짐", all(len(c) == 6 and all(x.strip() for x in c) for c in (re.findall(r'<td>(.*?)</td>', r[1]) for r in rows97)))
check("10.7 금지어 0건", not [b for b in banned if b in re.sub(r'<[^>]+>', ' ', s97)])
check("W4는 eval_freq만 원인(eval_iter 무관 관측), W6에 반복 범위 식 없음", "eval_iter만 바꿔도" not in h and "eval_iter는 한 번 평가할 때 꺼내는 배치 수라 이 소비를 바꾸지 않는다 (관측)" in s97 and "batch_size − 1" not in h)
check("10.7에 언어 교체 대안 없음", not re.search(r'Rust|C\+\+|Cython|Go 언어|Java', s97))
check("10.7 escape: 날 꺾쇠·따옴표 없음", "<eos>" not in s97 and "'" not in re.sub(r'<[^>]+>', '', s97))
cites97 = [("src/model.py", 95, "pos_emb = nn.Embedding"), ("src/model.py", 6, "[제공]"), ("src/model.py", 122, "context_size개만"), ("src/train.py", 126, "idx[:, -context_size:]"),
           ("src/train.py", 125, "for _ in range(max_new_tokens)"), ("src/train.py", 128, "model(idx_cond)"), ("src/train.py", 78, "max_new_tokens=50"), ("src/train.py", 117, "if ckpt_path"),
           ("src/train.py", 118, "save_checkpoint"), ("src/finetune.py", 177, "def train_classifier_simple"), ("src/finetune.py", 209, "return train_losses"), ("src/train.py", 165, "def save_checkpoint"),
           ("src/train.py", 168, "optimizer_state_dict"), ("src/utils.py", 6, "def set_seed"), ("src/utils.py", 8, "torch.manual_seed"), ("src/dataset.py", 40, "def create_dataloader_v1"),
           ("src/dataset.py", 41, "drop_last=True"), ("src/dataset.py", 44, "drop_last=drop_last"), ("src/train.py", 107, "global_step % eval_freq"), ("src/train.py", 109, "train_loader, val_loader"),
           ("src/train.py", 46, "def calc_loss_loader"), ("src/train.py", 60, "total_loss / num_batches"), ("src/train.py", 66, "num_batches=eval_iter"), ("src/train.py", 67, "num_batches=eval_iter"),
           ("src/finetune.py", 202, "eval_iter"), ("src/finetune.py", 203, "eval_iter"), ("src/configs.py", 42, '"eval_iter": 3'), ("src/configs.py", 45, '"eval_iter": 5'), ("src/configs.py", 48, '"eval_iter": 10'),
           ("src/train.py", 50, "num_batches is None"), ("src/train.py", 51, "len(data_loader)"), ("src/finetune.py", 128, "num_batches is None"), ("src/finetune.py", 129, "len(data_loader)"),
           ("src/train.py", 48, "len(data_loader) == 0"), ("src/train.py", 49, 'float("nan")'), ("src/train.py", 97, "in train_loader"), ("src/train.py", 57, "total_loss +="), ("src/configs.py", 57, "def assert_vocab_match"),
           ("src/finetune.py", 24, "val_ratio=0.08"), ("src/finetune.py", 37, "data = read"), ("src/finetune.py", 40, "data[:n_val]"), ("src/train.py", 143, "(idx_next == eos_id).all()")]
miss97 = [(f, n, t) for f, n, t in cites97 if t not in line(f, n)]
check(f"10.7 인용 줄 {len(cites97)}개가 실제 코드와 일치 {hint(miss97)}", not miss97)
# 11.6 정리
s116 = re.search(r'<h3>11\.6 .*?</table>', h, re.S).group(0)
check("11.6 제목·소개에 사람·이해관계자 없음, 3열 3행, '누가' 열 없음",
      "<h3>11.6 반대 질문과 방어</h3>" in s116 and "이해관계자" not in s116 and "사람" not in s116.split("<table")[0]
      and "<th>누가</th>" not in s116 and s116.count("<th>") == 3 and s116.count("<tr><td>") == 3
      and all(q in s116 for q in ("릴리스 판정 10개 관점은 과하지 않나?", "토큰 위험을 적어 놓고", "tests/에 테스트를 더 쓰면")))
check("11.6에서 채점자·팀원 행 없음", "채점자" not in s116 and "혼자 쓴 계획이라" not in s116)
check("11장 끝 검증 방법 문단 유지", "<p>검증 방법: 11.2 선행 조건 4개는" in h)
check("11.6 금지어 0건", not [b for b in banned if b in re.sub(r'<[^>]+>', ' ', s116)])
# ── 사실성·연결성 반영 (2026-12-02) ──
for s_ in ["tools 시연 6개 미추적", "1개(&#x27;test&#x27;)", "같은 커밋(2f9e5b5)", "model.py:115", ":76 self.att", ":74 호출", "configs.py:57-66", "bpe.py:97-108", "bpe.py:92-125"]:
    check("남은 문자열 0건 (정적+JSON): " + s_, s_ not in h)
# (10.0 git 상태 열 검사는 2026-12-03 기준 정리로 뺌)
check("8.3 16·17번이 10.7 W5·W6을 가리키고, 10.5 3번이 16·17번을 가리킴",
      "<tr><td>16</td><td>평가 숫자의 표본 크기 (10.7 W5)</td>" in after and "<tr><td>17</td><td>학습 전 loader 길이 (10.7 W6)</td>" in after and "(8.3의 4~11번, 16·17번)" in road)
rp_ = [p_ for p_ in d["persp"] if p_["name"].startswith("재현성")][0]
ma_ = [p_ for p_ in d["persp"] if p_["name"].startswith("모델 적합성")][0]
check("10.2 재현성·모델 적합성 상세가 10.7 W4·W5·W7을 가리킴", "W4" in rp_["verify"] and "W5" in ma_["verify"] and "W7" in ma_["verify"])
check("10.5 아래 문단이 10.6·10.7 미해결 항목을 7번으로 보냄", "(10.6 S2·S3·S5, 10.7 W1~W4·W7·W8)은 7번에 묶인다" in h)
# ── 사실성: 전체 인용의 범위·빈 줄 ──
files = {}
for dn in ("src", "tests", "tools"):
    for fn in os.listdir(os.path.join(root, dn)):
        if fn.endswith(".py"):
            files[fn] = _lines(f"{dn}/{fn}")
refs, outside = set(), set()
for seg in re.split(r'[<>"]', h):  # 태그·JSON 문자열 경계마다 '어느 파일 이야기인지'를 새로 잡는다
    cur = None
    for m in re.finditer(r'(\w+\.py):(\d+)(?:-(\d+))?|(?<![\w.]):(\d+)(?:-(\d+))?', seg):
        if m.group(1):
            cur, a, b = m.group(1), m.group(2), m.group(3)
        elif cur:
            a, b = m.group(4), m.group(5)
        else:
            continue
        (refs if cur in files else outside).add((cur, int(a), int(b) if b else 0))
bad = []
for fn, a, b in sorted(refs):
    for n in ((a, b) if b else (a,)):
        if n > len(files[fn]):
            bad.append(f"{fn}:{n} 파일 길이 {len(files[fn])} 초과")
        elif not files[fn][n - 1].strip():
            bad.append(f"{fn}:{n} 빈 줄")
check(f"전체 인용 {len(refs)}곳이 파일 길이 안, 빈 줄 아님 {bad}", not bad)
print(f"INFO 범위(src·tests·tools) 밖 인용 {len(outside)}곳은 대조하지 않음: {sorted(outside)}")
# ── 사실성: 10.2 집계 줄이 카드 판정 수와 같은지, 고친 거짓 문구가 다시 들어오지 않았는지 ──
_d = json.loads(re.search(r'id="data">(.*?)</script>', h, re.S).group(1))
_tally = {v: sum(p["verdict"] == v for p in _d["persp"]) for v in ("가능", "조건부", "불가")}
_shown = dict(re.findall(r'<span class="vd"[^>]*>(가능|조건부|불가)</span> (\d+)개', h))
check(f"10.2 집계 줄 {_shown} = 카드 판정 수 {_tally}", {k: int(v) for k, v in _shown.items()} == _tally)
_false = ["조건부</span> 8개", "plot_losses로 곡선", "그때의 함수 동작은 미확인",
          "(관측, train.py:93", "temperature 0이면 둘이 같다", "검증 1·2 허용폭(0.6, 30%)", "그중 python과 torch를 불러오는 데만", "tools/train_demo.py:52 하나이고", "정상 흐름에서는 T &gt; 16", "nn.Module 하나와, 테스트 안에서만", "동점이 없는 무작위 모델", "eos_id를 넘기지 않아 지금은 생기지 않는다", "대상 함수(9줄)와 길이가 비슷하다"]
check(f"정정한 거짓 문구 재발 0건 {[x for x in _false if x in h]}", not any(x in h for x in _false))
# ── 9장 테스트 보강 관점: 위치·목차, 행 번호, 묶음 배정, 가리키는 번호, 금지어, 개인 경로 ──
m_tb = re.search(r'<h2 id="s9">.*?(?=<h2 id="s10">)', h, re.S)
check("9장이 8장 뒤, 10장 앞에 있고 목차 링크가 있음", bool(m_tb) and h.index('<h2 id="s8">') < m_tb.start()
      and '<a href="#s9">' in h)
if m_tb:
    s_tb, body_tb = m_tb.group(0), h
    _ids = lambda p: re.findall(rf'<tr><td>({p}\d+)</td>', s_tb)
    check("9장 T1~T12 (12행), H1~H24 (24행), R1~R7 (7행), 묶음 가~마 5행",
          _ids("T") == [f"T{i}" for i in range(1, 13)] and "(12행)" in s_tb
          and _ids("H") == [f"H{i}" for i in range(1, 25)] and "(24행)" in s_tb
          and _ids("R") == [f"R{i}" for i in range(1, 8)] and "(7행)" in s_tb
          and re.findall(r'<tr><td>([가나다라마])</td>', s_tb) == list("가나다라마"))

    def _expand(cell):
        out = []
        for tok in re.sub(r'\s*\(.*?\)', '', cell).split(", "):
            m = re.fullmatch(r'H(\d+)~H(\d+)', tok)
            out += [f"H{i}" for i in range(int(m.group(1)), int(m.group(2)) + 1)] if m else [tok]
        return out
    _grp = {g: _expand(c) for g, c in re.findall(r'<tr><td>([나다라마])</td><td>([^<]+)</td>', s_tb)}
    _row = dict(re.findall(r'<tr><td>(H\d+)</td><td>([나다라마])', s_tb))
    _cnt = {g: int(n) for g, n in re.findall(r'<tr><td>([나다라마])</td><td>[^<]*\((\d+)행\)</td>', s_tb)}
    _bad = [x for g, hs in _grp.items() for x in hs if _row.get(x) != g]
    check(f"9.2 묶음 표의 H 배정 = 9.4 묶음 칸, 행 수 표기 일치 {_bad}",
          not _bad and sorted(sum(_grp.values(), []), key=lambda x: int(x[1:])) == [f"H{i}" for i in range(1, 25)]
          and all(len(_grp[g]) == _cnt[g] for g in _grp))

    lt_tb = re.sub(r'<[^>]+>', ' ', s_tb)
    miss = [x for x in sorted(set(re.findall(r'\b([WSQB]\d+)\b', lt_tb))) if f"<tr><td>{x}</td>" not in body_tb]
    miss += [x for x in sorted(set(re.findall(r'\b(H\d+)\b', lt_tb))) if f'<td>{x}</td><td>P' not in body_tb]
    miss += [f"8.3 {n}번" for n in set(re.findall(r'8\.3 (\d+)번', lt_tb)) if f"<tr><td>{n}</td>" not in re.search(r'<h3>8\.3 .*?</table>', body_tb, re.S).group(0)]
    miss += [x for x in sorted(set(re.findall(r'(?<![\d.~])((?:8|10|11)\.\d)(?![\d%~초A-Za-z])', lt_tb))) if f"<h3>{x} " not in body_tb]
    miss += [x for x in sorted(set(re.findall(r'(?<![\d.~])(9\.\d)(?![\d%~초A-Za-z])', lt_tb))) if f"<h3>{x} " not in s_tb]
    check(f"9장이 가리키는 번호가 문서 안·9장 안에 있음 {miss}", not miss)
    check(f"9장 금지어 0건 {[b for b in banned if b in lt_tb]}", not [b for b in banned if b in lt_tb])
check("읽는 순서가 네 방향(7장 기술 스택, 8·9장 테스트), 지운 데이터·평가 장 흔적 0건", "네 방향으로 읽을 수 있다" in h
      and "테스트(무엇을 보고, 어디에 무엇을 더 검사하고 무엇을 치르나, 8·9장)" in h and "어디서 막나, 7장)" in h
      and not any(x in h for x in ("데이터 관점", "평가 관점", "Datasheets", "Model Cards", "다섯 방향", "세 방향으로")))
# ── 7장 기술 스택 관점: 위치·목차, K 행(본표·대안표), C 행(캐시표), 칸 채움·중복, 꼬리표 요약, 가리키는 번호, 출처, 인용 줄, 금지어, escape ──
m_ts = re.search(r'<h2 id="s7">.*?(?=<h2 id="s8">)', h, re.S)
check("7장이 6장 뒤, 8장 앞에 있고 목차 링크가 있음", bool(m_ts) and bool(m_tb) and h.index('<h2 id="s6">') < m_ts.start() and '<a href="#s7">' in h)
if m_ts:
    s_ts = m_ts.group(0)
    _tables = lambda cls: re.findall(rf'<h4>[^<]*\((\d+)행\)</h4>\r?\n(<table class="{cls}">.*?</table>)', s_ts, re.S)
    _rows = lambda t, p: re.findall(rf'<tr><td>({p}\d+)</td>((?:<td>.*?</td>)+)</tr>', t)
    main, alt, cache = _tables("rt lens"), _tables("rt lens alt"), _tables("rt lens cache")
    _k = [r for _, t in main for r in _rows(t, "K")]
    check(f"7장 본표 K1~K22 연속, 표마다 (n행) 표기 = 실제 행 수 {[int(n) for n, _ in main]}",
          [x for x, _ in _k] == [f"K{i}" for i in range(1, 23)] and all(int(n) == len(_rows(t, "K")) for n, t in main) and len(main) == 6)
    _ka = [r for _, t in alt for r in _rows(t, "K")]
    _cr = [r for _, t in cache for r in _rows(t, "C")]
    check("7.7 대안표 K1~K22 (22행), 7.8 캐시표 C1~C9 (9행)",
          len(alt) == 1 and int(alt[0][0]) == 22 and [x for x, _ in _ka] == [f"K{i}" for i in range(1, 23)]
          and len(cache) == 1 and int(cache[0][0]) == len(_cr) == 9 and [x for x, _ in _cr] == [f"C{i}" for i in range(1, 10)])
    _dups = []
    for rows, ncell in ((_k, 6), (_ka, 5), (_cr, 5)):
        cells = [re.findall(r'<td>(.*?)</td>', r) for _, r in rows]
        allc = [x for cs in cells for x in cs]
        _dups += sorted({x for x in allc if len(x) > 12 and allc.count(x) > 1})
        _dups += [f"칸 수·빈 칸 {rows[0][0] if rows else ''}"] if not all(len(cs) == ncell and all(x.strip() for x in cs) for cs in cells) else []
    check(f"7장 세 표 모두 칸이 채워지고, 표 안에서 12자 넘는 같은 칸 반복 0건 {_dups[:3]}", not _dups)
    _tags = {}
    for k, r in _ka:
        tg = re.match(r'\[([^\]]+)\] ', re.findall(r'<td>(.*?)</td>', r)[3])
        for t in (tg.group(1).split("·") if tg else ["없음"]):
            _tags.setdefault(t, []).append(k)
    _sum = ", ".join(f"{t} {len(_tags[t])}행({', '.join(_tags[t])})" for t in ("과제", "호환", "규모", "의존성", "성질", "미확인") if t in _tags)
    _core = len({x for t in ("과제", "호환") for x in _tags.get(t, [])})
    check(f"7.7 꼬리표가 정한 6종 안이고, 7.9 요약의 행 목록·개수와 일치 {sorted(_tags)}",
          set(_tags) <= {"과제", "호환", "규모", "의존성", "성질", "미확인"} and len(_ka) == 22 and all(re.match(r'\[', re.findall(r'<td>(.*?)</td>', r)[3]) for _, r in _ka)
          and f"꼬리표를 모으면 {_sum}이다." in s_ts and f"과제·호환 꼬리표가 붙은 {_core}행" in s_ts)
    lt_ts = re.sub(r'<[^>]+>', ' ', s_ts)
    s10 = h[h.index('<h2 id="s13">'):h.index('</main>')]
    _cite = sorted(set(re.findall(r'\(([A-Z][a-z]+) ((?:19|20)\d\d)\)', lt_ts)))
    _doc = sorted(set(re.findall(r'\(((?:Python pickle|safetensors|PyTorch SDPA|PyTorch 재현성|pytest) 문서)[,)]', lt_ts)))
    _nocite = [f"{a} {y}" for a, y in _cite if not re.search(rf'<li>{a}( 외)? {y}, .*?https://arxiv\.org/abs/.*?확인 2026-12-03', s10)]
    _nocite += [d for d in _doc if not re.search(rf'<li>{d}: .*?https://.*?확인 2026-12-03', s10)]
    check(f"7장 외부 출처 {len(_cite)}편·문서 {len(_doc)}곳이 13장에 링크·확인 날짜와 함께 있음 {_nocite}", not _nocite and len(_cite) >= 10 and len(_doc) == 5)
    _id = lambda p: sorted(set(re.findall(rf'(?<![A-Za-z0-9])({p}\d+)(?!\d)', lt_ts)))
    s12 = m_tb.group(0) if m_tb else ""
    body12 = h
    miss = [x for x in _id("[WSQB]") if f"<tr><td>{x}</td>" not in body12]
    miss += [x for x in _id("H") if f'<td>{x}</td><td>P' not in body12]
    miss += [x for x in _id("[TR]") if f"<tr><td>{x}</td>" not in s12]
    miss += [x for x in _id("K") if x not in [k for k, _ in _k]]
    miss += [x for x in _id("C") if x not in [k for k, _ in _cr]]
    miss += [f"8.3 {n}번" for n in set(re.findall(r'8\.3 (\d+)번', lt_ts)) if f"<tr><td>{n}</td>" not in re.search(r'<h3>8\.3 .*?</table>', body12, re.S).group(0)]
    miss += [x for x in sorted(set(re.findall(r'(?<![\d.~])((?:8|9|10|11)\.\d)(?![\d%~초A-Za-z])', lt_ts))) if f"<h3>{x} " not in h]
    miss += [x for x in sorted(set(re.findall(r'(?<![\d.~])(7\.\d)(?![\d%~초A-Za-z])', lt_ts))) if f"<h3>{x} " not in s_ts]
    miss += [f"7.{n} {k}" for n, k in re.findall(r'7\.(\d) (K\d+)', lt_ts)
             if k not in re.findall(r'<tr><td>(K\d+)</td>', re.search(rf'<h3>7\.{n} .*?(?=<h3>|$)', s_ts, re.S).group(0))]
    check(f"7장이 가리키는 번호가 문서 안에 있음 {miss}", not miss)
    cites13 = [("src/bpe.py", 15, '"<pad>", "<unk>"'), ("src/bpe.py", 17, "SPECIAL_IDS"), ("src/bpe.py", 18, "BYTE_OFFSET"), ("src/bpe.py", 112, 'corpus.encode("utf-8")'),
               ("src/bpe.py", 128, '"vocab_size"'), ("src/bpe.py", 144, "BYTE_OFFSET + NUM_BYTES + rank"), ("src/bpe.py", 149, "skip_special: bool = True"),
               ("src/bpe.py", 152, "(0, 1, 2, 3)"), ("src/bpe.py", 154, '.get(i, b"")'), ("src/bpe.py", 155, 'errors="replace"'), ("src/bpe.py", 87, "get_unk_id"),
               ("src/dataset.py", 41, "drop_last=True, num_workers=0"), ("src/dataset.py", 28, "target"), ("src/attention.py", 22, "d_out % num_heads"),
               ("src/attention.py", 33, "register_buffer"), ("src/attention.py", 47, "[:T, :T]"), ("src/attention.py", 14, "from .attention_practice"),
               ("src/model.py", 17, "from .attention"), ("src/model.py", 25, "1e-5"), ("src/model.py", 37, "unbiased=False"), ("src/model.py", 48, "torch.tensor(2.0 / torch.pi)"),
               ("src/model.py", 56, "4 * emb_dim"), ("src/model.py", 72, 'dropout=cfg["drop_rate"]'), ("src/model.py", 76, "drop_shortcut"), ("src/model.py", 96, "drop_emb"),
               ("src/model.py", 100, "bias=False"), ("src/model.py", 111, "device"), ("src/train.py", 10, "matplotlib.pyplot"), ("src/train.py", 28, "def calc_loss_batch"),
               ("src/train.py", 39, "ln(vocab_size)"), ("src/train.py", 98, "zero_grad"), ("src/train.py", 101, "if grad_clip"), ("src/train.py", 116, "generate_and_print_sample"),
               ("src/train.py", 132, "min(top_k, logits.size(-1))"), ("src/train.py", 134, ".to(logits.device)"), ("src/train.py", 150, "plt.subplots"), ("src/train.py", 174, "optimizer is not None"),
               ("src/train.py", 25, "tokenizer.decode"), ("src/finetune.py", 38, "random.Random(seed)"), ("src/finetune.py", 73, "[pad_token_id]"), ("src/finetune.py", 98, "생성할 수 없습니다"),
               ("src/finetune.py", 116, "마지막 유효 token"), ("src/finetune.py", 178, "eval_freq, eval_iter, pad_token_id=0"), ("src/finetune.py", 221, "device=device"),
               ("src/utils.py", 8, "torch.cuda.manual_seed_all"), ("src/utils.py", 14, "mps"), ("src/configs.py", 41, '"weight_decay": 0.1'), ("src/configs.py", 42, '"grad_clip": 1.0'),
               ("src/configs.py", 51, "직접 학습한 뒤"), ("src/configs.py", 58, "학습 셀 맨 앞"), ("tests/conftest.py", 6, "GPTLAB_SRC"), ("tests/conftest.py", 11, '"drop_rate": 0.0'),
               ("tests/test_bpe.py", 92, "test_special_ids_fixed"), ("tests/test_bpe.py", 111, "test_round_trip"), ("tests/test_bpe.py", 118, "test_save_load_roundtrip"),
               ("tests/test_model.py", 33, "test_matches_torch_layernorm"), ("tests/test_model.py", 50, "test_normalizes_feature_not_batch"), ("tests/test_model.py", 60, "test_expands_four_times"),
               ("tests/test_model.py", 131, "test_block_is_causal"), ("tests/test_train.py", 18, "test_matches_manual_cross_entropy"), ("tests/test_train.py", 30, "test_initial_loss_is_ln_vocab"),
               ("tests/test_train.py", 41, "test_target_position_alignment"), ("tests/test_train.py", 64, "AdamW"), ("tests/test_train.py", 80, "test_save_load_restores_logits"),
               ("tests/test_train.py", 102, "test_temperature_zero_is_greedy"), ("tests/test_train.py", 111, "test_top_k_limits_candidates"), ("tools/train_demo.py", 38, "AdamW(model.parameters(), lr=3e-3)"),
               ("tools/selfcheck.py", 84, "no:cacheprovider"), ("tools/selfcheck.py", 87, '("FAILED", "ERROR")'), ("tools/selfcheck.py", 127, 'run_tests(["tests/"])'), ("tools/bpe_demo.py", 27, "tok.decode(ids)"),
               ("src/bpe.py", 98, "빈도가 같으면"), ("src/bpe.py", 100, "data/*.json"), ("src/bpe.py", 129, "list(v)"), ("src/bpe.py", 136, "bytes(v)"),
               ("src/bpe.py", 94, "TODO 3"), ("src/configs.py", 12, '"vocab_size": 300'), ("src/configs.py", 45, '"num_epochs": 5'), ("src/configs.py", 48, '"num_epochs": 2'),
               ("src/configs.py", 47, '"batch_size": 16'), ("src/configs.py", 50, "미리 만들어 제공"), ("src/dataset.py", 16, "tokenizer.encode(txt)"),
               ("src/model.py", 44, "교재 4.3"), ("src/model.py", 82, "norm1 -> att"), ("src/model.py", 107, "브로드캐스팅"), ("src/train.py", 78, "max_new_tokens=50"),
               ("src/train.py", 84, "def train_model_simple"), ("src/train.py", 86, "grad_clip=None, ckpt_path=None"), ("src/train.py", 87, "교재 5.2"),
               ("src/train.py", 107, "global_step % eval_freq"), ("src/train.py", 120, "return train_losses"), ("src/train.py", 171, "def load_checkpoint"),
               ("src/finetune.py", 67, "tokenizer.encode"), ("src/finetune.py", 110, "오른쪽"), ("src/finetune.py", 215, "tokenizer.encode(text)"),
               ("src/attention_practice.py", 26, "반환: (context_vec, attn_weights)"), ("src/attention_practice.py", 35, "dropout 적용 전"),
               ("src/finetune.py", 38, "random.Random(seed)"), ("src/finetune.py", 63, "교재 6.3"), ("src/finetune.py", 73, "pad_token_id"),
               ("src/model.py", 100, "bias=False"), ("src/train.py", 132, "torch.topk"), ("src/train.py", 50, "num_batches is None"),
               ("tests/test_finetune.py", 28, "class TestDataset"), ("tests/test_finetune.py", 124, "class TestDataPrep"),
               ("tools/selfcheck.py", 103, "from model import GPTModel"), ("tools/selfcheck.py", 146, "run_tests(d"), ("tools/selfcheck.py", 97, "r.returncode == 0"),
               ("tools/attention_demo.py", 17, "return_attention_weights=True"), ("tools/selfcheck.py", 118, '"--day", type=int'), ("tests/test_model.py", 156, "test_position_matters")]
    miss13 = [(f, n, t) for f, n, t in cites13 if t not in line(f, n)]
    check(f"7장 인용 줄 {len(cites13)}개가 기준 파일과 일치 {hint(miss13)}", not miss13)
    check("7장 관측값·도출값 문구 (encode <eos> 바이트, GELU 차이, 두 벌 클래스, top_k=0, 상태·logits 크기, 상수 원소 수)",
          all(x in s_ts for x in ("[64, 105, 115, 119, 66]", "2.4×10⁻⁷", "4.7×10⁻⁴", "model.GELU is src.model.GELU → False", "top_k=0이면 RuntimeError",
                                  "46,158KB", "24,000KB", "1,572,864개")))
    check(f"7장 금지어 0건 {[b for b in banned if b in lt_ts]}", not [b for b in banned if b in lt_ts] and "및" not in lt_ts)
    check("7장 escape: 날 꺾쇠·따옴표 없음", "<eos>" not in s_ts and "<unk>" not in s_ts and "'" not in re.sub(r'<[^>]+>', '', s_ts))
# ── 장 재배치 (2026-12-03): 장 순서, 목차, 절 번호 머리, 본문의 절 참조가 모두 있는 절을 가리키는지 ──
_h2 = re.findall(r'<h2 id="s(\d+)">(\d+)\. ', h)
_nav = re.findall(r'<a href="#s(\d+)">(\d+)\. ', re.search(r'<nav class="toc">.*?</nav>', h).group(0))
check(f"장 0~13 순서, id·제목·목차 번호 일치 {[a for a, b in _h2 if a != b]}",
      [int(a) for a, _ in _h2] == list(range(14)) and all(a == b for a, b in _h2) and _nav == _h2)
_bad3 = []
for _i, (_a, _) in enumerate(_h2):
    _blk = h[h.index(f'<h2 id="s{_a}">'):h.index(f'<h2 id="s{_h2[_i + 1][0]}">') if _i + 1 < len(_h2) else h.index("</main>")]
    _bad3 += [x for x in re.findall(r'<h3>(\d+)\.\d+ ', _blk) if x != _a]
check(f"절 번호 머리가 자기 장 번호와 같음 {_bad3}", not _bad3)
_txt = re.sub(r'<[^>]+>', ' ', re.sub(r'<style>.*?</style>', '', h, flags=re.S))
_secs = set(re.findall(r'<h3>(\d+\.\d) ', h))
_dang = sorted({x for x in re.findall(r'(?<![\d.~])((?:7|8|9|10|11)\.\d)(?![\d%~초A-Za-z×])', _txt) if x not in _secs})
check(f"본문·JSON·JS의 절 참조가 모두 있는 절을 가리킴 {_dang[:8]}", not _dang)
check("옛 번호 흔적 0건 (읽는 순서의 옛 장 범위, 13.x 절, 9.7 뒤 10장)", not re.search(r'0~8장|9·11장|(?<![\d.])1[23]\.\d (?:[A-Z]\d|정리|대안|캐시)', _txt))
check(f"개인 경로 문자열 0건 {[x for x in ('locka', 'AppData', 'scratchpad') if x in h]}",
      not any(x in h for x in ("locka", "AppData", "scratchpad")))
# ── 기준 정리 (2026-12-03): 사용자 저장소 상태와 실행 장비 값은 문서에 남기지 않는다 ──
_user = ["2f9e5b5", "246bccb", "8c9ae3f", "origin/main", "이미 올라간", "작업 사본", "추적됨", "git 상태", "이미 채워져",
         "return 뒤 raise", "커밋 전", "다음 push", "동기화 폴더 안에 있다", "git log 관측", "git branch", "이번 작업에서 만들거나", "P1 3개는", "P1의 3개"]
check(f"사용자 저장소 상태 문자열 0건 (정적+JSON+JS) {[x for x in _user if x in h]}", not [x for x in _user if x in h])
_pc = re.findall(r'이 PC|\.venv|2\.15\.0|\+cpu|Win32|L[23]는 \d|\d[\d.,~]*\s?(?:ms|µs|ns)(?![A-Za-z])|\d[\d.~]*초', h)
check(f"실행 장비 값 0건: 이 PC, torch 빌드, 캐시 크기, 실행 시간 {_pc[:6]}", not _pc)
_gone = ["2.84µs", "2.23µs", "2.57ms", "0.11%", "16,384KB", "8,192KB", "0.33ns", "0.10ns", "0.43ns", "4.3배", "1,024KB)를 넘고",
         "0.37~1.24초", "2.05~2.94초", "3.3~3.9초", "23~27초", "3.66~6.07초", "1.47~1.83초", "0.39~0.57초", "0.01초", "5.0ms", "0.28ms",
         "6.4µs", "0.496", "0.088", "0.307", "기존 기록값", "Apple Silicon", "약 9분", "2~5분"]
check(f"지운 측정값 0건 {[x for x in _gone if x in h]}", not [x for x in _gone if x in h])
check("기준 문장: 머리의 장비 값 원칙, 7장·10장 (0)의 기준 파일, (2)의 TODO 14개 가정, 10.0 표 4열",
      "실행 시간과 캐시 크기처럼 실행 장비마다 달라지는 값은 적지 않았다." in static
      and "줄 번호는 이 문서가 대조한 기준 파일의 줄이다." in static and "(0) 줄 번호는 이 문서가 대조한 기준 파일의 줄이다 (7장 머리)." in static
      and "(2) TODO 14개를 모두 docstring과 주석대로 채웠다고 가정한다." in static
      and "<thead><tr><th>대상</th><th>위치</th><th>판정</th><th>한 줄</th></tr></thead>" in static)
check("CRLF 유지", open(HTML, "rb").read().count(b"\n") == open(HTML, "rb").read().count(b"\r\n"))
print(f"{sum(ok)}/{len(ok)} PASS")
