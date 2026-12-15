# Wordify：把电话号码转换为单词组合

[English](./) · **简体中文** · [Español](README.es.md)

Wordify 是一个 Python 软件包，可以在电话号码与单词、数字组成的助记号码之间转换。

**在线演示：** [denimpatel.github.io/wordify](https://denimpatel.github.io/wordify/)。演示界面和内置词典均为英文；本译文只翻译文档。

三项主要功能：

- `Wordifier().number_to_words(number)` 接收电话号码字符串，返回转换后的助记号码。
- `Wordifier.words_to_number(query_string)` 将助记号码转换回电话号码。
- `Wordifier().all_wordifications(number)` 返回所有匹配的助记号码。

## 本地安装与运行

请在仓库根目录执行以下设置命令：命令使用相对路径，演示服务器也会提供当前目录中的文件。配置完成后，可以从任意工作目录运行 pytest、`run_code.py` 或下面的示例，例如从 `/tmp` 使用绝对路径运行。它们按仓库或已安装软件包的位置查找数据，不依赖当前工作目录。

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest
.venv/bin/pytest -q --cov=algorithm --cov=utils --cov-branch --cov-fail-under=95
.venv/bin/python run_code.py
python3 -m http.server --bind 127.0.0.1 8001
```

- `pip install -r requirements.txt` 安装固定版本的测试依赖 pytest 和 pytest-cov（后者会安装 coverage）。库本身只依赖 Python 标准库。
- `.venv/bin/pytest` 应当运行成功。测试数量会随项目变化，请以实际结果为准。
- 上面的覆盖率命令也是 CI 检查项：它按 `.coveragerc`（`fail_under = 95`）只统计 `algorithm/` 和 `utils/` 的分支覆盖率，不包含 `test/` 和 `run_code.py`。覆盖率低于 95% 时返回非零退出码。请直接运行命令查看当前覆盖率。
- `.venv/bin/python run_code.py` 会输出 `9878SCHOOL`、`9878724665` 和 `['98STRAIN65', '987TRAIN65', '9878SCHOOL']`。
- 在浏览器中打开 <http://127.0.0.1:8001/> 体验演示，结束后按 Ctrl-C 停止服务器。

不要用 `file://` 打开 `index.html`：这种情况下浏览器会阻止演示载入 `data/words.json`。请用上面的 HTTP 服务器，或使用文首的在线演示。

## 使用方法

快速上手：

1. 按上文设置仓库（先运行 `python3 -m venv .venv`，再运行 `.venv/bin/pip install -r requirements.txt`）。如果只想安装软件包，请在克隆的仓库中运行 `pip install .`。
2. 运行以下示例，或运行 `.venv/bin/python run_code.py`。
3. 用 `python3 -m http.server --bind 127.0.0.1 8001` 启动演示，再打开 <http://127.0.0.1:8001/>。

`Wordifier.with_bundled_dictionary()`（#176）会从软件包载入 `data/google_10000_medium.txt`，因此从仓库运行或执行 `pip install .` 后，都可以在任意工作目录使用。逐步构建自定义词典时，仍可先调用 `Wordifier()`，再调用 `load_bundled_dictionary()`。如果传给 `add_words_to_dictionary()` 的相对路径 `data/google_10000_medium.txt` 在当前目录不存在，也会改用软件包内的副本。排查空结果时，可查看 `len(wordifier)` 或 `wordifier.word_count`（已载入的不重复单词数）、`wordifier.is_dictionary_loaded`、`'word' in wordifier`、`repr(wordifier)` 和 `Wordifier.__version__`（#190）。

```python
from  algorithm.wordifier import Wordifier

wordifier = Wordifier.with_bundled_dictionary()
number = "9878724665"
wordified_number = "9878SCHOOL"
response = Wordifier.words_to_number(wordified_number) # returns phone number
print("Words to number: Query: ", wordified_number, "Response: ", response, "\n")
response = wordifier.number_to_words(number) # returns wordified number
print("Number to words: Query: ", number, "Response: ", response, "\n")
response = wordifier.all_wordifications(number) # returns list of wordified numbers
print("All wordification for Number: ", number)
print(response, "\n")
```

#### 输出

```
Words to number: Query:  9878SCHOOL Response:  9878724665

Number to words: Query:  9878724665 Response:  9878SCHOOL

All wordification for Number:  9878724665
['98STRAIN65', '987TRAIN65', '9878SCHOOL']
```

执行 `pip install .` 后，可以直接在命令行用 `wordify` 完成同样的转换，无须编写 Python 文件：

```bash
wordify 9878724665          # 9878SCHOOL
wordify 9878724665 --all    # every wordification, one per line
wordify --words 55PIZZA     # 5574992
wordify 9878724665 --dictionary mywords.txt   # custom txt dictionary
printf '9878724665\n5574992\n' | wordify --stdin          # batch, one result per line
printf '55PIZZA\n' | wordify --stdin --words              # batch words mode
wordify 9878724665 --json   # {"input": "9878724665", "result": "9878SCHOOL"}
```

退出码：

- `0`：成功。有效号码若没有匹配项，不输出任何内容；`--stdin` 文本模式会输出空行，让结果与输入逐行对应。
- `1`：运行错误。在 stderr 中显示 `error: ...`，不显示回溯；批处理仍会处理剩余行。
- `2`：用法错误。

使用 `--stdin --json` 时返回 JSON 数组。每个非空输入行对应一个 `{"input", "result"}` 对象（使用 `--all` 时为 `"results"`）；失败时返回 `{"input", "error"}`。

### 输入行为速查

| 输入 | `number_to_words` / `all_wordifications` | `words_to_number` |
|---|---|---|
| `(987) 872-4665` | 去掉标点和空白后按 `9878724665` 处理 | 字母转换为键盘数字，数字、空格和 `()-.` 原样保留（`18-SUPPORT` → `18-7877678`） |
| 清理后的长度 | 必须有 3 至 13 位数字，否则抛出 `ValueError` | 长度不受限（线性扫描） |
| 号码包含字母 | 只接受数字，否则抛出 `ValueError` | — |
| 前两位之后出现 `0` 或 `1` | 抛出 `ValueError`（如拒绝 `555-0100`） | 输入中的 `0` 和 `1` 原样保留 |
| 前两位数字 | 始终作为前缀保留，不转换为单词 | 与其他字符一样处理 |
| 有效但词典无匹配 | 返回 `''` 或 `[]`，不报错 | 不适用 |
| 多个匹配 | `number_to_words` 取最长的单词，同长时取后生成的一项；`all_wordifications` 按生成顺序返回全部匹配 | 不适用 |
| 空字符串 | 抛出 `ValueError` | 抛出 `ValueError` |
| 非 ASCII 字母（`café`） | 清理后再检查是否全为数字，随后拒绝 | 抛出 `ValueError` 并指出该字符 |
| 非字符串 | 抛出 `TypeError` | 抛出 `TypeError` |

自定义词典文件（`add_words_to_dictionary`）：每行一词，只读取每行第一项；单词必须由小写字母 `a` 至 `z` 组成。载入是原子操作：遇到无效项时抛出 `ValueError`，原词典不变。内置词典含 5459 个不重复的单词。

原生输入（#181）：支持 `os.PathLike` 路径。可用 `wordifier.add_words_from_iterable(words, normalize_case=False)` 直接载入笔记本中的词表或生成的集合，不必使用临时文件。它返回新加入的不重复单词数，跳过空白项，并以原子方式更新。`normalize_case=True` 会在验证前转为小写，默认严格要求 `a` 至 `z`。`wordifier.clear_dictionary()` 清空词典；`replace_dictionary_from_txt(path)` 和 `replace_dictionary_from_iterable(words)` 以原子方式替换词典，载入失败时保留原词典。

批处理（#187）：用 `wordifier.wordify_many(numbers)` 复用一个已载入词典的实例。结果顺序与输入一致；无效项默认抛出异常，设为 `collect_errors=True` 时则返回 `None`。生成成本随清理后的输入长度呈指数增长。普通 10 位号码处理较快，极端的 13 位输入（例如全部为 `9`）可能需要几十秒才能遍历所有组合，请据此设置超时。词典载入后，转换过程只读取词典；在 CPython 中，只要没有其他线程同时修改词典，就可以并发调用同一实例。

可选的排序与解释（#180/#183）：`wordifier.ranked_wordifications(number, limit=None, min_word_length=1)` 对 `all_wordifications()` 去重，按匹配单词长度筛选，从长到短稳定排序（同长时保持生成顺序），最多保留 `limit` 项。`wordifier.explain_wordification(number)` 在无匹配时返回 `None`，否则返回字典（`input`、`cleaned`、`prefix`、`word`、`segments`、`suffix`、`matched_length`、`result`），说明 `number_to_words` 选中的结果。两者使用与核心操作相同的 `TypeError` 和 `ValueError` 验证规则；排序方法还验证 `limit` 和 `min_word_length`。

在仓库根目录运行以下示例，无须安装软件包：

- `python examples/basic.py`：演示三项核心操作（`run_code.py` 为兼容旧用法而保留）。
- `python examples/custom_dictionary.py`：从文本文件或可迭代对象载入自己的单词表。
- `python examples/batch_csv.py`：用 `wordify_many` 批量转换 CSV 中的一列。
- `python examples/error_handling.py`：区分错误提示与空结果。

## 使用限制

- `number_to_words` 和 `all_wordifications` 要求去掉标点后的输入有 3 至 13 位纯数字（`algorithm/wordifier.py` 中 `MAX_NUMBER_LENGTH = 13`）。长度越界或包含非数字字符会立即抛出 `ValueError`，以免陷入指数增长的组合搜索。
- 前两位作为前缀保留，不转换为单词。其余位置不得出现 0 或 1，否则抛出 `ValueError`。
- `len(Dictionary)` 对每个不重复单词只计一次。重复调用 `add_single_word` 或重复载入某行不会增加计数，也不会产生重复结果。内置词典载入 5459 个不重复的单词。
- Wordify 只做数字与单词之间的转换，不会保留或注册电话号码、商标、域名或用户名，也不检查它们是否可用。使用前请向运营商或提供商及有资质的顾问确认可用性和相关权利。演示中的清单只供参考，不构成法律建议。

## 参与贡献

欢迎提交拉取请求（PR）。较大的变更请先提交议题讨论，并按需更新测试。

贡献者和 AI 编码代理请先阅读 [`AGENTS.md`](AGENTS.md)：其中介绍 Python 库与演示所用 JavaScript 实现、两端行为一致性、词典同步、与工作目录无关的数据加载、95% 覆盖率门槛和演示输出的转义规则，也列出了设置、测试和部署命令。`improve.md` 介绍自动化改进流程；具体代码约定以 `AGENTS.md` 为准。

## 许可证

[MIT](https://choosealicense.com/licenses/mit/)
