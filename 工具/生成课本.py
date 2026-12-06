#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把 docs/ 与 Extra-Chapter/ 下的 Markdown 课程，生成为一套可以直接阅读的「课程站」。

用法（在安装了 markdown 的环境里）：
    python 工具/生成课本.py

输出：
    课本/index.html      课程首页（左侧章节栏 + 搜索 + 进度）
    课本/c00.html …      各讲正文（同样带左侧栏和本讲目录）
    课本/assets/         正文里用到的图片（尽量本地化，离线可读）

说明：
- 正文里的远程图片会尝试下载到 课本/assets/；下载失败则保留原链接。
- 公式用 MathJax 渲染，代码高亮用 Prism，两者通过 CDN 加载。
- 代码链接默认指向本机 Jupyter Lab（先双击「开始学习.command」）。
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import pathlib
import re
import shutil
import urllib.parse
import urllib.request

import markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "课本"
ASSETS = OUT / "assets"
JUPYTER = os.environ.get("HAPPYLLM_JUPYTER_URL", "http://localhost:8899").rstrip("/")
LS_KEY = "happyllm-progress-v1"

# ---------------------------------------------------------------- 课程结构
# part: 左侧栏的大分组；week: 建议周次；src: 相对仓库根目录的 Markdown。
# code: [(标签, 相对路径)]，会生成 Jupyter Lab 链接。
CHAPTERS = [
    dict(
        id="00", part="准备", week="第 0 周",
        title="学习与环境准备",
        src="docs/学习与环境准备.md",
        brief="分章依赖、硬件建议、Python 环境与各章实践入口。先读这一页再动手。",
        code=[],
    ),
    dict(
        id="01", part="准备", week="第 0 周",
        title="前言：为什么写这本书",
        src="docs/前言.md",
        brief="Happy-LLM 的缘起、读者画像，以及“原理 + 动手”的学习方法。",
        code=[],
    ),
    dict(
        id="02", part="基础", week="第 1 周",
        title="NLP 基础概念",
        src="docs/chapter1/第一章 NLP基础概念.md",
        brief="NLP 是什么、发展史、核心任务，以及从词袋到子词的文本表示演进。",
        code=[],
    ),
    dict(
        id="03", part="基础", week="第 2 周",
        title="Transformer 架构",
        src="docs/chapter2/第二章 Transformer架构.md",
        brief="注意力机制、Self-Attention、位置编码与 Encoder-Decoder，手写一个 Transformer。",
        code=[("Transformer 实现", "docs/chapter2/code/transformer.py")],
    ),
    dict(
        id="04", part="基础", week="第 3 周",
        title="预训练语言模型",
        src="docs/chapter3/第三章 预训练语言模型.md",
        brief="Encoder-only、Encoder-Decoder、Decoder-only 三条技术路线与代表模型。",
        code=[],
    ),
    dict(
        id="05", part="基础", week="第 4 周",
        title="大语言模型",
        src="docs/chapter4/第四章 大语言模型.md",
        brief="LLM 的定义、训练策略、涌现能力与 Scaling Law。",
        code=[],
    ),
    dict(
        id="06", part="实战", week="第 5–6 周",
        title="动手搭建大模型（LLaMA2）",
        src="docs/chapter5/第五章 动手搭建大模型.md",
        brief="从 RMSNorm、RoPE、Attention 到完整 LLaMA2，训练 Tokenizer 并预训练 215M 小模型。",
        code=[
            ("第 5 章代码目录", "docs/chapter5/code"),
            ("模型定义", "docs/chapter5/code/model_sample.py"),
            ("Tokenizer 训练", "docs/chapter5/code/train_tokenizer.py"),
        ],
    ),
    dict(
        id="07", part="实战", week="第 7–8 周",
        title="大模型训练流程实践",
        src="docs/chapter6/第六章 大模型训练流程实践.md",
        brief="Transformers、Trainer、DeepSpeed、SFT、LoRA/QLoRA 的完整训练链路。",
        code=[
            ("第 6 章代码目录", "docs/chapter6/code"),
            ("实践说明", "docs/chapter6/readme.md"),
        ],
    ),
    dict(
        id="08", part="实战", week="第 8 周",
        title="第六章实践说明",
        src="docs/chapter6/readme.md",
        brief="第 6 章代码入口、推荐顺序、环境建议与“先调通再扩大规模”的调试策略。",
        code=[("代码目录", "docs/chapter6/code")],
    ),
    dict(
        id="09", part="实战", week="第 8 周",
        title="偏好对齐专题（选读）",
        src="docs/chapter6/6.4[WIP] 偏好对齐.md",
        brief="RLHF、奖励模型与 DPO 的路线图；适合完成第 6 章后继续深入。",
        code=[],
        optional=True,
    ),
    dict(
        id="10", part="实战", week="第 9 周",
        title="大模型应用：评测、RAG、Agent",
        src="docs/chapter7/第七章 大模型应用.md",
        brief="模型评测、检索增强生成（RAG）与智能体（Agent）工具调用。",
        code=[
            ("RAG 代码", "docs/chapter7/RAG"),
            ("Agent 代码", "docs/chapter7/Agent"),
        ],
    ),
    dict(
        id="11", part="进阶", week="第 10–11 周",
        title="大模型强化学习（Agentic RL）",
        src="docs/chapter8/第八章 大模型强化学习.md",
        brief="GRPO、OPD、Search-R1、ReTool，以及基于 PyTRIO 的训练实践。",
        code=[
            ("GRPO", "docs/chapter8/grpo"),
            ("OPD", "docs/chapter8/opd"),
            ("Search-R1", "docs/chapter8/search-r1"),
            ("ReTool", "docs/chapter8/retool"),
        ],
        advanced=True,
    ),
    dict(
        id="12", part="收尾", week="第 12 周",
        title="毕业项目与课程复盘",
        src="课程资料/毕业项目.md",
        brief="把前面学到的内容串成一个可展示的项目，并完成课程复盘。",
        code=[],
    ),
    dict(
        id="13", part="附录", week="随时查阅",
        title="12 周学习计划",
        src="STUDY_PLAN.md",
        brief="每周读什么、跑什么、记什么；含环境准备、轻重两条路线与常见问题。",
        code=[],
        appendix=True,
    ),
    dict(
        id="14", part="附录", week="随时查阅",
        title="分章自测清单",
        src="课程资料/自测清单.md",
        brief="每章 5–6 个问题，合上书自测；说不清就回到对应小节。",
        code=[],
        appendix=True,
    ),
    dict(
        id="15", part="附录", week="随时查阅",
        title="学习方法：把课程用起来",
        src="课程资料/学习方法.md",
        brief="闭卷回忆、及时反馈、间隔复习、混合练习、修正记录；附证据与边界。",
        code=[],
        appendix=True,
    ),
    dict(
        id="16", part="附录", week="随时查阅",
        title="代码验收清单",
        src="课程资料/代码验收清单.md",
        brief="第 2/5/6/7/8 章的形状、行为、loss mask 与安全检查。",
        code=[],
        appendix=True,
    ),
]

EXTRAS = [
    dict(
        id="x1", part="拓展阅读", week="选读",
        title="为什么微调 0.6B 的小模型",
        src="Extra-Chapter/why-fine-tune-small-large-language-models/readme.md",
        brief="大模型已经很强，小模型微调的价值在哪里。",
        code=[],
    ),
    dict(
        id="x2", part="拓展阅读", week="选读",
        title="Transformer 整体模块设计解读",
        src="Extra-Chapter/transformer-architecture/readme.md",
        brief="从模块设计角度再看一遍 Transformer。",
        code=[],
    ),
    dict(
        id="x3", part="拓展阅读", week="选读",
        title="文本数据处理详解",
        src="Extra-Chapter/text-data-processing/readme.md",
        brief="预训练语料从原始文本到训练样本的完整处理流程。",
        code=[],
    ),
    dict(
        id="x4", part="拓展阅读", week="选读",
        title="Qwen3-VL：超小中文多模态模型的拼接微调",
        src="Extra-Chapter/vlm-concatenation-finetune/README.md",
        brief="多模态模型拼接微调的工程实践。",
        code=[],
    ),
    dict(
        id="x5", part="拓展阅读", week="选读",
        title="S1：Thinking Budget with vLLM",
        src="Extra-Chapter/s1-vllm-thinking-budget/readme.md",
        brief="用 vLLM 控制推理时的思考预算。",
        code=[],
    ),
    dict(
        id="x6", part="拓展阅读", week="选读",
        title="CDDRS：细粒度语义增强的 RAG 检索",
        src="Extra-Chapter/CDDRS/readme.md",
        brief="用细粒度语义信息改进 RAG 检索。",
        code=[],
    ),
    dict(
        id="x7", part="拓展阅读", week="选读",
        title="大模型生成 Token 的方式",
        src="Extra-Chapter/generation-method/readme.md",
        brief="贪心、采样、Beam Search 等解码策略。",
        code=[],
    ),
]

ALL = CHAPTERS + EXTRAS
BY_SRC = {c["src"].replace("\\", "/"): c for c in ALL}
CORE_IDS = [c["id"] for c in CHAPTERS if not c.get("optional") and not c.get("appendix")]
NO_RECALL = {"12", "13", "14", "15", "16"}
PART_ORDER = ["准备", "基础", "实战", "进阶", "收尾", "附录", "拓展阅读"]

# ---------------------------------------------------------------- 路径与资源
MISSING = []
_asset_cache: dict[str, str] = {}
_asset_sources: dict[str, str] = {}


def safe_name(text: str, limit: int = 80) -> str:
    text = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff._-]+", "_", text)
    return text[:limit]


def download(url: str, dest: pathlib.Path) -> bool:
    try:
        parsed = urllib.parse.urlparse(url)
        safe_url = urllib.parse.urlunsplit(
            (parsed.scheme, parsed.netloc,
             urllib.parse.quote(parsed.path, safe="/%"),
             parsed.query, parsed.fragment)
        )
        req = urllib.request.Request(
            safe_url, headers={"User-Agent": "Mozilla/5.0 (Happy-LLM textbook builder)"}
        )
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = resp.read()
        if not data:
            return False
        dest.write_bytes(data)
        return True
    except Exception as exc:  # 网络问题不应让整本书生成失败
        print(f"  ! 图片下载失败：{url} ({exc})")
        return False


def local_asset(target: pathlib.Path) -> str:
    key = str(target)
    if key in _asset_cache:
        return _asset_cache[key]
    name = safe_name(target.parent.name + "__" + target.name)
    dest = ASSETS / name
    if dest.exists() and _asset_sources.get(name) not in (None, key):
        stem = pathlib.Path(name).stem
        suffix = pathlib.Path(name).suffix
        name = f"{stem}__{hashlib.md5(key.encode()).hexdigest()[:6]}{suffix}"
        dest = ASSETS / name
    ASSETS.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, dest)
    _asset_sources[name] = key
    _asset_cache[key] = "assets/" + name
    return _asset_cache[key]


def remote_asset(url: str) -> str | None:
    """只本地化 Happy-LLM 仓库内的图片，badge 等外链保持原样。"""
    parsed = urllib.parse.urlparse(url)
    if parsed.netloc not in ("raw.githubusercontent.com", "github.com"):
        return None
    path = parsed.path
    marker = "/datawhalechina/happy-llm/"
    if marker in path:
        rel = path.split(marker, 1)[1]
        if rel.startswith("main/"):
            rel = rel[len("main/"):]
    else:
        return None
    name = safe_name(rel.replace("/", "__"))
    if not pathlib.Path(name).suffix:
        name += ".png"
    dest = ASSETS / name
    if name in _asset_cache and dest.exists():
        return _asset_cache[name]
    ASSETS.mkdir(parents=True, exist_ok=True)
    if dest.exists() or download(url, dest):
        _asset_cache[name] = "assets/" + name
        return _asset_cache[name]
    return None


def jurl(rel_path: str) -> str:
    """仓库内相对路径 → Jupyter Lab 打开地址。"""
    return JUPYTER + "/lab/tree/" + "/".join(
        urllib.parse.quote(p) for p in rel_path.replace("\\", "/").split("/")
    )


# ---------------------------------------------------------------- 文本处理
CODE_TOKEN = "HAPPYLLMCODETOKEN"
MATH_TOKEN = "HAPPYLLMMATHTOKEN"


def protect_code_and_math(text: str) -> tuple[str, list[str], list[str]]:
    """保护代码块/行内代码与公式，避免 Markdown 把公式里的 _ 当成强调。"""
    codes: list[str] = []
    maths: list[str] = []

    def code_repl(match: re.Match) -> str:
        codes.append(match.group(0))
        return f"{CODE_TOKEN}{len(codes) - 1}END"

    # 围栏代码块（``` / ~~~）
    text = re.sub(r"(?ms)^```.*?^```[ \t]*$", code_repl, text)
    text = re.sub(r"(?ms)^~~~.*?^~~~[ \t]*$", code_repl, text)
    # 行内代码
    text = re.sub(r"`[^`\n]*`", code_repl, text)

    def math_repl(match: re.Match) -> str:
        maths.append(match.group(0))
        return f"{MATH_TOKEN}{len(maths) - 1}END"

    # 块级公式与行内公式（不跨行，避免误伤普通文本）
    text = re.sub(r"\$\$.+?\$\$", math_repl, text, flags=re.S)
    text = re.sub(r"(?<!\\)\$(?!\$)([^\n$]+?)(?<!\\)\$(?!\$)", math_repl, text)
    return text, codes, maths


def restore_math(text: str, maths: list[str]) -> str:
    for i, value in enumerate(maths):
        text = text.replace(f"{MATH_TOKEN}{i}END", value)
    return text


def restore_codes(text: str, codes: list[str]) -> str:
    for i, value in enumerate(codes):
        text = text.replace(f"{CODE_TOKEN}{i}END", value)
    return text


def strip_first_h1(text: str) -> str:
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if line.startswith("# "):
            return "\n".join(lines[i + 1:]).lstrip("\n")
        break
    return text


def render_tasklists(html_text: str) -> str:
    """把 Markdown 里的 - [ ] / - [x] 渲染成真正的复选框。"""
    def repl(match: re.Match) -> str:
        checked = match.group(1).lower() == "x"
        cls = "task done" if checked else "task"
        mark = " checked" if checked else ""
        return f'<li class="{cls}"><input type="checkbox" disabled{mark}> '
    return re.sub(r"<li>\[([ xX])\]\s*", repl, html_text)


def rewrite_html(html_text: str, md_dir: pathlib.Path) -> str:
    """把正文里的相对图片/链接改写成课程站里能用的地址。"""

    def fix_img(match: re.Match) -> str:
        prefix, quote, val = match.group(1), match.group(2), match.group(3)
        if re.match(r"^(data:|#)", val):
            return match.group(0)
        if val.startswith(("http://", "https://", "//")):
            local = remote_asset(val)
            if local:
                return f'{prefix}{quote}{local}{quote}'
            return match.group(0)

        target = (md_dir / urllib.parse.unquote(val.split("#")[0])).resolve()
        if target.exists():
            return f'{prefix}{quote}{local_asset(target)}{quote}'

        # 上游个别图片路径写错（例如 chapter6/images/7.1-1.png）。
        # 在 docs/images 下按文件名兜底找一次。
        fallback = next((ROOT / "docs" / "images").rglob(target.name), None)
        if fallback and fallback.exists():
            return f'{prefix}{quote}{local_asset(fallback)}{quote}'

        MISSING.append(str(target.relative_to(ROOT)) if target.is_relative_to(ROOT) else str(target))
        return 'data-src-missing="1" src=""'

    html_text = re.sub(
        r'(<img\b[^>]*?\bsrc=)(["\'])([^"\']*)\2', fix_img, html_text, flags=re.I
    )

    def fix_link(match: re.Match) -> str:
        prefix, quote, val = match.group(1), match.group(2), match.group(3)
        if re.match(r"^(https?:|data:|mailto:|#|//)", val):
            return match.group(0)

        raw_target = val.split("#")[0]
        target = (md_dir / urllib.parse.unquote(raw_target)).resolve()
        try:
            repo_rel = target.relative_to(ROOT).as_posix()
        except ValueError:
            return match.group(0)

        if target.suffix == ".md":
            chapter = BY_SRC.get(repo_rel)
            if chapter:
                return f'{prefix}{quote}c{chapter["id"]}.html{quote}'
            if target.exists():
                return f'{prefix}{quote}{jurl(repo_rel)}{quote} target="_blank"'
            return match.group(0)

        if target.suffix == ".html" and target.exists():
            try:
                return f'{prefix}{quote}{target.relative_to(OUT).as_posix()}{quote}'
            except ValueError:
                pass

        if target.exists() or target.suffix in (".ipynb", ".py", ".sh", ".json", ".txt"):
            return f'{prefix}{quote}{jurl(repo_rel)}{quote} target="_blank"'

        return match.group(0)

    html_text = re.sub(
        r'(<a\b[^>]*?\bhref=)(["\'])([^"\']*)\2', fix_link, html_text, flags=re.I
    )
    return html_text


MD = markdown.Markdown(
    extensions=["tables", "fenced_code", "sane_lists", "md_in_html", "toc"],
    extension_configs={"toc": {"permalink": False, "toc_depth": "2-3"}},
)


def flatten_toc(tokens) -> list[dict]:
    out: list[dict] = []
    for token in tokens or []:
        if token.get("level") in (2, 3):
            name = re.sub(r"<[^>]+>", "", token.get("name", ""))
            name = re.sub(r"HAPPYLLM(?:MATH|CODE)TOKEN\d+END", "", name)
            out.append(dict(id=token.get("id", ""), name=html.unescape(name), level=token["level"]))
        out.extend(flatten_toc(token.get("children", [])))
    return out


# ---------------------------------------------------------------- 样式
CSS = r"""
:root{
  --ink:#221d3f;--dim:#6d6788;--line:#e6e0f7;--paper:#f8f7ff;
  --side:#f2efff;--accent:#6d5dfc;--accent-soft:#e9e5ff;
  --code:#f1eeff;--soft:#f4f1ff;--warn:#c2410c;
  --c-indigo:#4f46e5;--c-violet:#8b5cf6;--c-pink:#ec4899;
  --c-orange:#fb923c;--c-cyan:#06b6d4;--c-amber:#f59e0b;--c-slate:#64748b;
  --grad:linear-gradient(90deg,#4f46e5,#8b5cf6,#ec4899,#fb923c);
  --ui:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC",sans-serif;
  --serif:"Songti SC","Noto Serif SC",Georgia,"Times New Roman",serif;
  --mono:"SF Mono",Menlo,Consolas,monospace;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);font:17px/1.95 var(--serif);
  background:
    radial-gradient(circle at 8% 0%, #e8ecff 0, transparent 34%),
    radial-gradient(circle at 92% 8%, #ffe8f4 0, transparent 34%),
    radial-gradient(circle at 70% 100%, #fff1e6 0, transparent 38%),
    var(--paper)}
::selection{background:#ddd6fe;color:#312e81}
a{color:#5b4ff0}
a:hover{color:#db2777}
img{max-width:100%;height:auto;display:block;margin:1.4em auto;border-radius:4px}
code{background:var(--code);padding:.12em .35em;border-radius:3px;
  font:.86em/1.4 var(--mono)}
pre{background:var(--code);padding:14px 16px;border-radius:6px;overflow:auto;
  border:1px solid var(--line);position:relative}
pre code{background:none;padding:0;font-size:13px;font-family:var(--mono)}
table{border-collapse:collapse;width:100%;margin:1.4em 0;font-size:15px}
th,td{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}
th{background:#eef2ff;font-weight:600}
hr{border:none;border-top:1px solid var(--line);margin:2.4em 0}
blockquote{margin:1.4em 0;padding:.6em 1.1em;border-left:3px solid #8b5cf6;
  background:#f6f2ff;color:#4a4560}
blockquote p:last-child{margin-bottom:0}
li.task{list-style:none;margin-left:-1.15em}
li.task input{accent-color:var(--accent);margin-right:.45em;transform:translateY(1px)}

/* 每个篇章一种颜色 */
[data-part="准备"]{--part:#f59e0b;--part-soft:#fff7ed}
[data-part="基础"]{--part:#4f46e5;--part-soft:#eef2ff}
[data-part="实战"]{--part:#ec4899;--part-soft:#fdf2f8}
[data-part="进阶"]{--part:#06b6d4;--part-soft:#ecfeff}
[data-part="收尾"]{--part:#8b5cf6;--part-soft:#f5f3ff}
[data-part="附录"]{--part:#64748b;--part-soft:#f1f5f9}
[data-part="拓展阅读"]{--part:#fb923c;--part-soft:#fff7ed}

/* layout */
.app{display:grid;grid-template-columns:286px minmax(0,1fr);min-height:100vh}
.app.with-toc{grid-template-columns:286px minmax(0,1fr) 220px}
.sidebar{position:sticky;top:0;height:100vh;overflow:auto;
  background:linear-gradient(180deg,#f0edff 0%,#fff5fb 100%);
  border-right:1px solid var(--line);padding:20px 16px 24px;z-index:30}
.brand{display:flex;gap:10px;align-items:center;text-decoration:none;color:var(--ink);margin-bottom:18px}
.brand-mark{width:38px;height:38px;border-radius:10px;background:var(--grad);color:#fff;
  display:flex;align-items:center;justify-content:center;font:700 20px/1 var(--ui);flex:0 0 auto;
  box-shadow:0 6px 16px rgba(109,93,252,.28)}
.brand b{display:block;font:700 17px/1.3 var(--ui);color:#2b2255}
.brand small{display:block;color:#6d6788;font:11px/1.5 var(--ui)}
.side-progress{background:rgba(255,255,255,.86);border:1px solid #e6e0f7;border-radius:12px;
  padding:12px 13px;margin-bottom:14px;box-shadow:0 5px 16px rgba(109,93,252,.06)}
.side-progress-top{display:flex;justify-content:space-between;font:12px/1.5 var(--ui);color:var(--dim);margin-bottom:8px}
.side-progress-top b{color:#4f46e5;font-weight:700}
.side-bar{height:7px;background:#e7e2fb;border-radius:99px;overflow:hidden}
.side-bar i{display:block;height:100%;width:0;background:var(--grad);transition:width .2s}
.continue{margin-top:10px;width:100%;border:none;color:#fff;
  background:linear-gradient(135deg,#6366f1,#a855f7 55%,#ec4899);
  border-radius:8px;padding:8px 10px;font:12px/1.4 var(--ui);cursor:pointer;text-align:center;
  box-shadow:0 5px 14px rgba(139,92,246,.24)}
.continue:hover{filter:brightness(1.06)}
.search-wrap{position:relative;margin-bottom:14px}
#searchInput{width:100%;padding:9px 12px;border:1px solid #e6e0f7;border-radius:9px;
  background:rgba(255,255,255,.92);color:var(--ink);font:13px/1.4 var(--ui);outline:none}
#searchInput:focus{border-color:#8b5cf6;box-shadow:0 0 0 3px rgba(139,92,246,.16)}
.search-results{position:absolute;left:0;right:0;top:calc(100% + 6px);background:#fff;border:1px solid var(--line);
  border-radius:10px;box-shadow:0 14px 34px rgba(80,70,160,.16);max-height:60vh;overflow:auto;z-index:50;padding:6px}
.search-results[hidden]{display:none}
.search-hit{display:block;padding:8px 10px;border-radius:7px;text-decoration:none;color:var(--ink)}
.search-hit:hover{background:linear-gradient(90deg,#eef2ff,#fdf2f8)}
.search-hit .hit-title{display:block;font:13px/1.5 var(--ui);font-weight:600}
.search-hit .hit-meta{display:block;color:var(--dim);font:11px/1.5 var(--ui)}
.search-empty{padding:10px;color:var(--dim);font:12px/1.5 var(--ui)}
.nav-group{margin:12px 0 6px}
.nav-group-title{font:11px/1.5 var(--ui);color:#7b74a0;letter-spacing:.12em;padding:0 8px;margin-bottom:4px}
.nav-item{display:flex;align-items:flex-start;gap:8px;padding:7px 9px;border-radius:8px;text-decoration:none;
  color:#3d3758;font:13px/1.5 var(--ui);margin:1px 0}
.nav-item:hover{background:#fff;color:var(--part,var(--accent))}
.nav-item.active{background:var(--part,var(--accent));color:#fff;font-weight:600;
  box-shadow:0 5px 14px rgba(80,70,160,.16)}
.nav-no{font:11px/1.7 var(--mono);color:#7b74a0;min-width:22px;padding-top:1px}
.nav-item.active .nav-no{color:rgba(255,255,255,.82)}
.nav-title{flex:1;min-width:0}
.nav-badge{font:10px/1.6 var(--ui);color:#b45309;background:#fef3c7;border-radius:99px;padding:0 6px;margin-top:1px}
.nav-item.active .nav-badge{background:rgba(255,255,255,.22);color:#fff}
.side-links{display:flex;flex-wrap:wrap;gap:6px;margin-top:18px;padding-top:14px;border-top:1px solid #e6e0f7}
.side-links a{font:11px/1.4 var(--ui);color:#6d6788;text-decoration:none;border:1px solid #e6e0f7;
  border-radius:99px;padding:4px 8px;background:rgba(255,255,255,.8)}
.side-links a:hover{color:#db2777;border-color:#f9a8d4}
.main{min-width:0}
.topbar{position:sticky;top:0;z-index:25;height:56px;display:flex;align-items:center;gap:14px;
  padding:0 26px;background:rgba(248,247,255,.88);border-bottom:1px solid var(--line);
  backdrop-filter:blur(12px);font:13px/1.4 var(--ui)}
.menu-btn{display:none;border:1px solid #e6e0f7;background:#fff;border-radius:8px;padding:5px 9px;font-size:16px;cursor:pointer;color:#4f46e5}
.crumbs{display:flex;align-items:center;gap:7px;color:var(--dim);min-width:0}
.crumbs a{color:#7b74a0;text-decoration:none}
.crumbs b{color:#2b2255;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.crumbs span{color:#c4bfdc}
.top-actions{margin-left:auto;display:flex;align-items:center;gap:14px}
.read-toggle{display:flex;align-items:center;gap:6px;color:var(--dim);cursor:pointer;white-space:nowrap}
.read-toggle input{accent-color:var(--accent);width:15px;height:15px}
.top-next{color:var(--accent);text-decoration:none;white-space:nowrap}
.top-progress{color:var(--dim);white-space:nowrap}
.side-overlay{display:none}

/* article */
.article{max-width:840px;margin:24px auto 0;padding:34px 38px 90px;
  background:rgba(255,255,255,.94);border:1px solid var(--line);border-radius:18px;
  box-shadow:0 12px 40px rgba(80,70,160,.07)}
.article[data-part] .kicker{color:var(--part,var(--dim));font-weight:600}
.kicker{font:13px/1.6 var(--ui);letter-spacing:.08em;margin-bottom:6px}
.article h1{font-size:32px;line-height:1.45;margin:.2em 0 .25em;font-weight:700;color:#231b4d}
.lede{color:var(--dim);font:15px/1.8 var(--ui);margin:0 0 18px;max-width:680px}
h1 .badge{font-size:12px;vertical-align:6px}
.article-body h2{font-size:22px;margin:2.2em 0 .7em;padding-bottom:.45em;border-bottom:1px solid var(--line);color:#2b2255}
.article-body h2::after{content:"";display:block;width:52px;height:3px;margin-top:8px;border-radius:2px;
  background:linear-gradient(90deg,#4f46e5,#ec4899,#fb923c)}
.article-body h3{font-size:18px;margin:1.8em 0 .5em;color:#3a315f}
.article-body h4{font-size:16px;margin:1.5em 0 .4em;color:#3a315f}
.article-body p{margin:0 0 1.15em}
.article-body a{text-decoration-thickness:1px;text-underline-offset:2px}
.cues{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 24px;font:13px/1.5 var(--ui)}
.cues a{display:inline-block;padding:5px 12px;border:1px solid #e6e0f7;
  border-radius:99px;text-decoration:none;color:#3d3758;background:#fff}
.cues a:hover{border-color:var(--accent);color:var(--accent);background:var(--accent-soft)}
.tocbox{display:none;background:linear-gradient(135deg,#f4f1ff,#fff7fb);border:1px solid var(--line);border-radius:8px;
  padding:10px 16px;margin:0 0 26px;font:14px/1.7 var(--ui)}
.tocbox summary{cursor:pointer;color:#6d6788;font-weight:600;letter-spacing:.03em}
.tocbox ul{margin:.4em 0 .2em;padding-left:1.2em}
.tocbox li{margin:.1em 0}
.tocbox a{text-decoration:none;color:#4d4b63}
.tocbox a:hover{color:var(--accent)}
.pager{display:flex;justify-content:space-between;gap:16px;margin-top:60px;
  padding-top:22px;border-top:1px solid var(--line);font:14px/1.6 var(--ui)}
.pager a{text-decoration:none;color:var(--accent);font-weight:600}
.recall-box{margin:48px 0 0;padding:20px 22px;background:#f8fbff;border:1px solid #d2e3fc;border-radius:14px}
.recall-head{display:flex;align-items:center;gap:10px;margin-bottom:8px}
.recall-head h2{font:600 21px/1.4 var(--ui);margin:0;border:none;padding:0;color:#174ea6}
.recall-badge{display:inline-block;padding:2px 8px;border-radius:99px;background:#e8f0fe;color:#1a73e8;
  font:12px/1.6 var(--ui);font-weight:600;white-space:nowrap}
.recall-box p{font:17px/1.8 var(--ui);color:#3c4043;margin:0 0 8px}
.recall-box ol{margin:0 0 10px 1.2em;padding:0;font:17px/1.9 var(--ui);color:#3c4043}
.recall-box li{margin:4px 0}
.recall-note{font-size:15px!important;color:#5f6368!important;margin-top:10px!important}
.recall-note code{font-size:.92em}
.src{margin-top:34px;color:var(--dim);font:12px/1.7 var(--ui)}
.badge{display:inline-block;margin-left:6px;padding:1px 7px;border-radius:99px;
  background:#eef2ff;color:#4f46e5;font:10px/1.6 var(--ui);vertical-align:2px}
.badge.adv{background:#fdf2f8;color:#be185d}
.toc-rail{width:220px;padding:34px 18px 40px 0;position:relative}
.toc-rail-in{position:sticky;top:78px;max-height:calc(100vh - 100px);overflow:auto;
  border-left:1px solid var(--line);padding-left:16px}
.toc-rail-title{font:11px/1.5 var(--ui);letter-spacing:.12em;color:var(--dim);margin-bottom:8px}
.toc-list{list-style:none;margin:0;padding:0;font:12px/1.55 var(--ui)}
.toc-list li{margin:2px 0}
.toc-list a{display:block;color:var(--dim);text-decoration:none;padding:3px 0 3px 8px;
  border-left:2px solid transparent;margin-left:-10px}
.toc-list a:hover,.toc-list a.active{color:#7c3aed;border-left-color:#8b5cf6}
.toc-h3 a{padding-left:20px}

/* landing */
.landing{max-width:1040px;margin:0 auto;padding:34px 28px 90px}
.hero{background:
  radial-gradient(circle at 8% 18%, #e0e7ff 0, transparent 42%),
  radial-gradient(circle at 88% 8%, #ffe4f1 0, transparent 40%),
  radial-gradient(circle at 82% 92%, #ffedd5 0, transparent 42%),
  linear-gradient(135deg,#f5f3ff 0%,#fff7fb 52%,#fff9f2 100%);
  border:1px solid #e2dcfb;border-radius:18px;padding:38px 40px;margin-bottom:20px;
  box-shadow:0 14px 40px rgba(109,93,252,.08)}
.hero-kicker{font:12px/1.5 var(--ui);letter-spacing:.14em;color:var(--dim);margin-bottom:6px}
.hero h1{font-size:46px;line-height:1.2;margin:.1em 0 .15em;letter-spacing:.01em;
  background:linear-gradient(120deg,#4f46e5,#9333ea 42%,#db2777 72%,#ea580c);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.hero-sub{color:var(--ink);font:16px/1.7 var(--ui);margin:0 0 6px}
.hero-desc{max-width:680px;color:var(--dim);font:14px/1.8 var(--ui);margin:0}
.hero-actions{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0 24px}
.btn{display:inline-block;padding:10px 18px;border:1px solid var(--line);border-radius:99px;
  background:#fff;color:var(--ink);text-decoration:none;font:14px/1.2 var(--ui);cursor:pointer}
.btn:hover{border-color:var(--accent);color:var(--accent)}
.btn.primary{background:linear-gradient(135deg,#6366f1,#a855f7 55%,#ec4899);
  border-color:transparent;color:#fff;box-shadow:0 6px 18px rgba(139,92,246,.24)}
.btn.primary:hover{filter:brightness(1.06);color:#fff}
.hero-stats{display:flex;flex-wrap:wrap;gap:22px;border-top:1px solid var(--line);
  padding-top:18px;font:12px/1.5 var(--ui);color:var(--dim)}
.hero-stats b{font-size:18px;margin-right:4px}
.hero-stats span:nth-child(1) b{color:#4f46e5}
.hero-stats span:nth-child(2) b{color:#8b5cf6}
.hero-stats span:nth-child(3) b{color:#ec4899}
.hero-stats span:nth-child(4) b{color:#fb923c}
.panel{position:relative;overflow:hidden;background:linear-gradient(180deg,#fff,#faf8ff);
  border:1px solid var(--line);border-radius:14px;padding:18px 20px;margin-bottom:22px;
  box-shadow:0 8px 24px rgba(80,70,160,.05)}
.panel::before{content:"";position:absolute;top:0;left:0;right:0;height:4px;background:var(--grad)}
.panel-head,.course-map-head{display:flex;justify-content:space-between;align-items:baseline;gap:14px}
.panel h2,.how h2,.course-map h2{font:600 19px/1.4 var(--ui);margin:0 0 12px;border:none;padding:0;color:#2b2255}
.panel-head span,.course-map-head span{font:12px/1.5 var(--ui);color:var(--dim)}
.pbar{height:8px;background:#ece8fb;border-radius:99px;overflow:hidden;margin:6px 0 10px}
.pbar i{display:block;height:100%;width:0;background:var(--grad);transition:width .2s}
.panel-foot{display:flex;justify-content:space-between;gap:14px;align-items:center}
.panel-note{color:var(--dim);font:12px/1.7 var(--ui);margin:0}
.linkbtn{border:none;background:none;color:var(--dim);text-decoration:underline;
  cursor:pointer;font:12px/1.5 var(--ui);padding:0}
.linkbtn:hover{color:var(--accent)}
.how{margin:30px 0 8px}
.how-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.how-card{border:1px solid var(--line);border-radius:12px;padding:16px 16px 14px}
.how-card:nth-child(1){background:#eef2ff;border-color:#c7d2fe;border-top:3px solid #4f46e5}
.how-card:nth-child(2){background:#fdf2f8;border-color:#fbcfe8;border-top:3px solid #ec4899}
.how-card:nth-child(3){background:#fff7ed;border-color:#fed7aa;border-top:3px solid #fb923c}
.how-no{display:inline-flex;width:22px;height:22px;border-radius:50%;background:#fff;
  color:var(--accent);align-items:center;justify-content:center;font:700 11px/1 var(--ui);margin-bottom:8px}
.how-card:nth-child(1) .how-no{color:#4f46e5}
.how-card:nth-child(2) .how-no{color:#be185d}
.how-card:nth-child(3) .how-no{color:#c2410c}
.how-card h3{font:600 15px/1.4 var(--ui);margin:0 0 6px;color:#2b2255}
.how-card p{font:12.5px/1.7 var(--ui);color:#5d5776;margin:0}
.course-map{margin-top:34px}
.map-part{margin-top:26px}
.map-part-head{display:flex;justify-content:space-between;align-items:baseline;gap:14px;
  border-bottom:1px solid var(--line);padding-bottom:8px;margin-bottom:12px}
.map-part-head h3{font:600 16px/1.4 var(--ui);margin:0 0 2px;color:var(--part,var(--ink))}
.map-part-head span{font:11px/1.5 var(--ui);color:var(--dim)}
.map-count{font:11px/1.5 var(--ui);color:var(--part,var(--dim));white-space:nowrap}
.card-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}
.course-card{background:linear-gradient(135deg,var(--part-soft,var(--accent-soft)),#fff 72%);
  border:1px solid var(--line);border-top:3px solid var(--part,var(--accent));
  border-radius:12px;padding:14px 15px 12px;display:flex;flex-direction:column;min-height:132px}
.course-card:hover{border-color:var(--part,var(--accent));box-shadow:0 10px 26px rgba(80,70,160,.12)}
.course-card.done{background:#f4f1ff}
.course-card.done .card-title{color:#9a97aa;text-decoration:line-through}
.card-top{display:flex;align-items:flex-start;gap:8px}
.card-no{font:700 11px/1.8 var(--mono);color:#fff;background:var(--part,var(--accent));
  border-radius:5px;min-width:27px;text-align:center;padding:0 4px;margin-top:1px}
.card-title{font:600 15px/1.5 var(--ui);color:#2b2255;text-decoration:none;flex:1}
.card-title:hover{color:var(--part,var(--accent))}
.card-brief{font:12.5px/1.65 var(--ui);color:#5d5776;margin:6px 0 10px;flex:1}
.card-foot{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:auto;
  font:11px/1.5 var(--ui);color:#6d6788}
.card-week{white-space:nowrap}
.card-check{display:flex;align-items:center;gap:4px;cursor:pointer;white-space:nowrap}
.card-check input{accent-color:var(--part,var(--accent));width:13px;height:13px}
.card-code{padding:2px 7px;border:1px solid #e6e0f7;border-radius:99px;text-decoration:none;
  color:#5a5478;background:rgba(255,255,255,.8);font:11px/1.4 var(--ui)}
.card-code:hover{border-color:var(--part,var(--accent));color:var(--part,var(--accent))}

@media (max-width:1280px){
  .app.with-toc{grid-template-columns:286px minmax(0,1fr)}
  .toc-rail{display:none}
  .tocbox{display:block}
}
@media (max-width:980px){
  .app,.app.with-toc{grid-template-columns:1fr}
  .sidebar{position:fixed;left:-300px;top:0;width:286px;transition:left .25s ease;height:100vh}
  body.nav-open .sidebar{left:0}
  .side-overlay{position:fixed;inset:0;background:rgba(0,0,0,.28);z-index:29}
  body.nav-open .side-overlay{display:block}
  .menu-btn{display:block}
  .topbar{padding:0 14px}
  .article{padding:26px 18px 78px;margin:18px 14px 0;border-radius:16px}
  .landing{padding:26px 18px 78px}
  .how-grid{grid-template-columns:1fr}
  .card-grid{grid-template-columns:1fr}
  .hero{padding:28px 24px}
  .hero h1{font-size:36px}
  .crumbs .hide-mobile{display:none}
  .top-next{display:none}
  .read-toggle span{display:none}
}
@media (max-width:640px){
  body{font-size:16px;line-height:1.85}
  .article{margin:12px 10px 0;padding:22px 16px 72px;border-radius:14px}
  .article h1{font-size:25px}
  .article-body h2{font-size:19px;margin:1.7em 0 .6em}
  .article-body h3{font-size:17px}
  .hero{padding:24px 18px;border-radius:14px}
  .hero h1{font-size:31px}
  .hero-sub{font-size:14px}
  .hero-desc{font-size:13px}
  .hero-stats{gap:14px}
  .cues{gap:8px;margin-bottom:22px}
  .cues a{padding:9px 14px;font-size:12px}
  table{display:block;overflow-x:auto;-webkit-overflow-scrolling:touch;font-size:14px}
  th,td{padding:7px 9px}
  pre{font-size:12px;padding:11px 12px}
  code{font-size:.9em}
  .pager{flex-direction:column;gap:12px;margin-top:44px}
  .pager a{display:block;padding:6px 0}
  .panel,.hero{padding-left:16px;padding-right:16px}
  .course-card{min-height:0}
}

/* ================================================================
   Google-style modern minimalist theme
   白色表面 / 浅灰底 / 蓝色主色 / 轻阴影层级 / 无衬线字体
   ================================================================ */
:root{
  --ink:#202124;--dim:#5f6368;--line:#dadce0;--paper:#f8f9fa;
  --side:#fff;--accent:#1a73e8;--accent-soft:#e8f0fe;
  --code:#f1f3f4;--soft:#f8f9fa;--warn:#b06000;
  --grad:linear-gradient(90deg,#1a73e8,#4285f4);
  --shadow-1:0 1px 2px rgba(60,64,67,.10),0 1px 3px rgba(60,64,67,.08);
  --shadow-2:0 1px 3px rgba(60,64,67,.12),0 4px 8px rgba(60,64,67,.08);
  --shadow-3:0 4px 12px rgba(60,64,67,.12),0 8px 24px rgba(60,64,67,.08);
  --ui:-apple-system,BlinkMacSystemFont,"Google Sans","Segoe UI",Roboto,"PingFang SC","Noto Sans SC",sans-serif;
  --serif:var(--ui);
}
body{
  background:var(--paper);color:var(--ink);
  font:19.2px/1.8 var(--ui);-webkit-font-smoothing:antialiased;
}
a{color:var(--accent)}
a:hover{color:#174ea6}
::selection{background:#d2e3fc;color:#174ea6}
th{background:#f8f9fa;color:#202124}
blockquote{border-left:3px solid #1a73e8;background:#f8fbff;color:#3c4043}
code{background:#f1f3f4}
pre{background:#f8f9fa;border:1px solid #dadce0;border-radius:8px}
table{font-size:18px}
.article-body li{font-size:19.2px;line-height:1.8}
.article-body blockquote{font-size:19.2px;line-height:1.8}

/* 篇章颜色只作为小面积强调 */
[data-part="准备"]{--part:#f9ab00;--part-soft:#fef7e0}
[data-part="基础"]{--part:#1a73e8;--part-soft:#e8f0fe}
[data-part="实战"]{--part:#d93025;--part-soft:#fce8e6}
[data-part="进阶"]{--part:#7b1fa2;--part-soft:#f3e8fd}
[data-part="收尾"]{--part:#1967d2;--part-soft:#e8f0fe}
[data-part="附录"]{--part:#5f6368;--part-soft:#f1f3f4}
[data-part="拓展阅读"]{--part:#e8710a;--part-soft:#fef3e2}

.sidebar{background:#fff;border-right:1px solid #dadce0;box-shadow:1px 0 4px rgba(60,64,67,.04)}
.brand-mark{background:#1a73e8;border-radius:8px;box-shadow:none;font-weight:600}
.brand b{font:600 16px/1.3 var(--ui);color:#202124}
.brand small{color:#5f6368}
.side-progress{background:#f8f9fa;border:1px solid #e8eaed;border-radius:12px;box-shadow:none}
.side-progress-top b{color:#1a73e8}
.side-bar{height:6px;background:#e8eaed}
.side-bar i{background:#1a73e8;border-radius:99px}
.continue{background:#1a73e8;border-radius:8px;box-shadow:none;font-weight:500}
.continue:hover{background:#1765cc;filter:none}
#searchInput{background:#f1f3f4;border:1px solid transparent;border-radius:8px}
#searchInput:focus{background:#fff;border-color:#1a73e8;box-shadow:0 0 0 3px rgba(26,115,232,.15)}
.search-results{border-color:#dadce0;border-radius:8px;box-shadow:var(--shadow-2)}
.search-hit{border-radius:6px}
.search-hit:hover{background:#f1f3f4}
.nav-group-title{color:#5f6368;font-weight:500;display:flex;align-items:center;gap:7px}
.nav-group-title::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--part,#1a73e8);display:inline-block;flex:0 0 auto}
.nav-item{color:#3c4043;border-radius:999px;padding:7px 10px;margin:2px 0;transition:background .15s,color .15s}
.nav-item:hover{background:#f1f3f4;color:#202124}
.nav-item.active{background:#e8f0fe;color:#1a73e8;box-shadow:none;font-weight:600}
.nav-item.active .nav-no{color:#1a73e8}
.nav-no{color:#80868b}
.nav-badge{background:#fef7e0;color:#b06000}
.nav-item.active .nav-badge{background:#fff;color:#1a73e8}
.side-links a{background:#fff;border-color:#dadce0;color:#5f6368}
.side-links a:hover{color:#1a73e8;border-color:#1a73e8;background:#f8fbff}

.topbar{background:rgba(255,255,255,.96);border-bottom:1px solid #dadce0;
  box-shadow:0 1px 2px rgba(60,64,67,.06);height:64px}
.menu-btn{background:#fff;border-color:#dadce0;color:#5f6368}
.crumbs a{color:#5f6368}
.crumbs b{color:#202124;font-weight:500}
.crumbs span{color:#9aa0a6}

.article{background:#fff;border:1px solid #e8eaed;border-radius:16px;
  box-shadow:var(--shadow-2);margin:28px auto 0;padding:44px 52px 88px}
.article[data-part] .kicker{color:var(--part,var(--dim));font-weight:600}
.kicker{color:#5f6368;letter-spacing:.04em}
.article h1{font:700 34px/1.35 var(--ui);color:#202124;letter-spacing:-.01em}
.lede{color:#5f6368;font:19.2px/1.7 var(--ui)}
.article-body p{font:19.2px/1.8 var(--ui);color:#3c4043}
.article-body h2{font:600 22px/1.4 var(--ui);color:#202124;
  border-bottom:1px solid #e8eaed;padding-bottom:.4em}
.article-body h2::after{background:#1a73e8;width:36px;height:3px;border-radius:2px}
.article-body h3{font:600 18px/1.4 var(--ui);color:#202124}
.article-body h4{font:600 16px/1.4 var(--ui);color:#202124}
.article-body a{color:#1a73e8}
.cues a{background:#fff;border-color:#dadce0;color:#3c4043}
.cues a:hover{background:#e8f0fe;border-color:#1a73e8;color:#1a73e8}
.tocbox{background:#f8f9fa;border-color:#e8eaed;border-radius:8px}
.tocbox summary{color:#5f6368}
.tocbox a{color:#3c4043}
.tocbox a:hover{color:#1a73e8}
.pager a{color:#1a73e8;font-weight:500}
.badge{background:#e8f0fe;color:#1a73e8}
.badge.adv{background:#fce8e6;color:#c5221f}
.toc-rail-in{border-left:1px solid #e8eaed}
.toc-rail-title{color:#5f6368;font-weight:500}
.toc-list a{color:#5f6368;border-left:3px solid transparent;padding:4px 0 4px 10px;margin-left:-12px}
.toc-list a:hover,.toc-list a.active{color:#1a73e8;border-left-color:#1a73e8;background:transparent}

.hero{background:linear-gradient(135deg,#e8f0fe 0%,#fff 55%,#fef7e0 100%);
  border:1px solid #e8eaed;border-radius:16px;box-shadow:var(--shadow-1);padding:40px}
.hero-kicker{color:#5f6368;font-weight:500}
.hero h1{background:none;color:#202124;-webkit-text-fill-color:#202124;
  font:700 44px/1.2 var(--ui);letter-spacing:-.02em}
.hero-sub{color:#3c4043;font:16px/1.7 var(--ui)}
.hero-desc{color:#5f6368;font:14px/1.8 var(--ui)}
.btn{border-radius:8px;background:#fff;border:1px solid #dadce0;color:#1a73e8;font-weight:500}
.btn:hover{background:#f8fbff;border-color:#d2e3fc;color:#174ea6}
.btn.primary{background:#1a73e8;border-color:#1a73e8;color:#fff;
  box-shadow:0 1px 2px rgba(60,64,67,.2)}
.btn.primary:hover{background:#1765cc;filter:none}
.hero-stats{border-top:1px solid #e8eaed;color:#5f6368}
.hero-stats b{color:#202124}
.hero-stats span:nth-child(1) b{color:#1a73e8}
.hero-stats span:nth-child(2) b{color:#d93025}
.hero-stats span:nth-child(3) b{color:#f9ab00}
.hero-stats span:nth-child(4) b{color:#7b1fa2}
.panel{background:#fff;border:1px solid #e8eaed;border-radius:16px;
  box-shadow:var(--shadow-1);padding:20px 22px}
.panel::before{display:none}
.panel h2,.how h2,.course-map h2{font:600 18px/1.4 var(--ui);color:#202124}
.pbar{height:8px;background:#e8eaed}
.pbar i{background:#1a73e8}
.linkbtn{color:#1a73e8}
.how-card{background:#fff;border:1px solid #e8eaed;border-radius:12px;
  box-shadow:var(--shadow-1);padding:18px}
.how-card:nth-child(1),.how-card:nth-child(2),.how-card:nth-child(3){
  background:#fff;border-color:#e8eaed;border-top:1px solid #e8eaed}
.how-no{background:#e8f0fe;color:#1a73e8}
.how-card:nth-child(1) .how-no{background:#e8f0fe;color:#1a73e8}
.how-card:nth-child(2) .how-no{background:#fce8e6;color:#c5221f}
.how-card:nth-child(3) .how-no{background:#fef7e0;color:#b06000}
.how-card h3{font:600 15px/1.4 var(--ui);color:#202124}
.how-card p{color:#5f6368}
.course-card{background:#fff;border:1px solid #e8eaed;border-top:1px solid #e8eaed;
  border-radius:12px;box-shadow:0 1px 2px rgba(60,64,67,.06);
  padding:16px;transition:box-shadow .15s,transform .15s}
.course-card:hover{box-shadow:var(--shadow-2);border-color:#dadce0;transform:translateY(-1px)}
.course-card.done{background:#f8f9fa}
.card-no{background:var(--part-soft,#e8f0fe);color:var(--part,#1a73e8);
  font-weight:600;border-radius:6px}
.card-title{color:#202124;font:600 15px/1.5 var(--ui)}
.card-title:hover{color:#1a73e8}
.card-brief{color:#5f6368}
.card-foot{color:#5f6368}
.card-code{background:#f8f9fa;border-color:#e8eaed;color:#5f6368}
.card-code:hover{color:#1a73e8;border-color:#d2e3fc;background:#f8fbff}
.map-part-head h3{color:#202124;font:600 16px/1.4 var(--ui);
  display:flex;align-items:center;gap:8px}
.map-part-head h3::before{content:"";width:8px;height:8px;border-radius:50%;
  background:var(--part,#1a73e8);display:inline-block}
.map-count{color:#5f6368}
.side-overlay{background:rgba(32,33,36,.32)}

@media (max-width:980px){
  .article{margin:16px 12px 0;padding:28px 20px 76px;border-radius:14px}
  .sidebar{box-shadow:var(--shadow-3)}
}
@media (max-width:640px){
  .article{margin:10px 8px 0;padding:22px 16px 70px;border-radius:12px}
  .hero{padding:28px 22px}
  .hero h1{font-size:32px}
}

/* ================================================================
   Typography scale: 全部 UI / 标题 / 卡片文字再上调一个层级
   ================================================================ */
.brand b{font-size:18px}
.brand small{font-size:13px}
.side-progress-top{font-size:14px}
.side-progress-top b{font-size:15px}
.continue{font-size:14px}
#searchInput{font-size:17px}
.nav-group-title{font-size:13px}
.nav-item{font-size:17px}
.nav-no{font-size:13px}
.nav-badge{font-size:12px}
.side-links a{font-size:13px}
.topbar{font-size:15px}

.hero-kicker{font-size:14px}
.hero-sub{font-size:20px}
.hero-desc{font-size:18px}
.btn{font-size:16px}
.hero-stats{font-size:14px}
.hero-stats b{font-size:22px}

.panel h2,.how h2,.course-map h2{font-size:22px}
.panel-head span,.course-map-head span{font-size:15px}
.panel-note{font-size:14px}
.linkbtn{font-size:14px}
.how-no{font-size:13px}
.how-card h3{font-size:19px}
.how-card p{font-size:16px}

.map-part-head h3{font-size:20px}
.map-part-head span{font-size:14px}
.map-count{font-size:14px}
.card-title{font-size:19px}
.card-no{font-size:13px}
.card-brief{font-size:16px}
.card-foot{font-size:13px}
.card-code{font-size:13px}

.kicker{font-size:15px}
.article h1{font-size:42px}
.lede{font-size:22px}
.article-body h2{font-size:29px}
.article-body h3{font-size:23px}
.article-body h4{font-size:22px}
.article-body p{font-size:22px}
.article-body li{font-size:22px}
.cues{font-size:16px}
.tocbox{font-size:18px}
.pager{font-size:18px}
.src{font-size:14px}
.badge{font-size:12px}
.toc-rail-title{font-size:13px}
.toc-list{font-size:16px}
pre code{font-size:15px}
table{font-size:21px}

@media (max-width:980px){
  .article h1{font-size:38px}
  .article-body h2{font-size:27px}
}
@media (max-width:640px){
  .article h1{font-size:34px}
  .article-body h2{font-size:25px}
  .article-body h3{font-size:21px}
  .hero h1{font-size:38px}
  .hero-sub{font-size:18px}
  .hero-desc{font-size:16px}
}
"""


# ---------------------------------------------------------------- 页面脚本
SEARCH_JS = """
const SEARCH = window.HAPPYLLM_SEARCH || [];
const CORE = window.HAPPYLLM_CORE || [];
const input = document.getElementById("searchInput");
const box = document.getElementById("searchResults");
function esc(s){
  return String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
function renderSearch(q){
  if(!input || !box) return;
  q = q.trim();
  if(!q){ box.hidden = true; box.innerHTML = ""; return; }
  const hits = [];
  for(const ch of SEARCH){
    if(ch.title.includes(q) || (ch.brief||"").includes(q)){
      hits.push({href:ch.page, title:ch.title, meta:ch.part + " · 章节"});
    }
    for(const h of (ch.headings || [])){
      if(h.name.includes(q)){
        hits.push({href:ch.page + "#" + h.id, title:h.name, meta:ch.title});
      }
      if(hits.length >= 18) break;
    }
    if(hits.length >= 18) break;
  }
  box.innerHTML = hits.length
    ? hits.slice(0, 14).map(h => `<a class="search-hit" href="${esc(h.href)}"><span class="hit-title">${esc(h.title)}</span><span class="hit-meta">${esc(h.meta)}</span></a>`).join("")
    : '<div class="search-empty">没有找到，换个关键词？</div>';
  box.hidden = false;
}
if(input && box){
  input.addEventListener("input", e => renderSearch(e.target.value));
  input.addEventListener("keydown", e => {
    if(e.key === "Escape"){ box.hidden = true; input.blur(); }
    if(e.key === "Enter"){
      const a = box.querySelector("a");
      if(a){ location.href = a.getAttribute("href"); }
    }
  });
  document.addEventListener("click", e => {
    if(!e.target.closest(".search-wrap")) box.hidden = true;
  });
}
"""

COMMON_JS = """
const LS_KEY="happyllm-progress-v1";
let lastProgress="";
try{
  const wm=window.name||"";
  if(wm.startsWith("happyllm-progress:")) lastProgress=wm.slice("happyllm-progress:".length);
}catch(e){}
try{
  const hp=new URLSearchParams(location.hash.replace(/^#/,"")).get("p");
  if(hp) lastProgress=hp;
}catch(e){}
function rememberProgress(){
  try{ window.name="happyllm-progress:"+lastProgress; }catch(e){}
}
function progressHash(){ return lastProgress ? "#p="+lastProgress : ""; }
function loadDone(){
  let ids=[];
  let h="";
  try{ h=new URLSearchParams(location.hash.replace(/^#/,"")).get("p")||""; }catch(e){}
  if(!h) h=lastProgress;
  if(h) ids=h.split(",").filter(Boolean);
  else { try{ ids=JSON.parse(localStorage.getItem(LS_KEY)||"[]"); }catch(e){ ids=[]; } }
  return new Set(ids);
}
function saveDone(done){
  const arr=[...done];
  lastProgress=arr.join(",");
  rememberProgress();
  try{ localStorage.setItem(LS_KEY,JSON.stringify(arr)); }catch(e){}
  const hash=arr.length?"#p="+arr.join(","):"#";
  try{ history.replaceState(null,"",hash); }catch(e){ location.hash=hash; }
}
window.addEventListener("hashchange",()=>{
  try{
    const p=new URLSearchParams(location.hash.replace(/^#/,"")).get("p");
    if(p!==null){ lastProgress=p; rememberProgress(); }
  }catch(e){}
});
function paintProgress(){
  const core=window.HAPPYLLM_CORE||[];
  const done=loadDone();
  const n=core.length,k=core.filter(i=>done.has(i)).length;
  const pct=n?k/n*100:0;
  const sideCount=document.getElementById("sideCount");
  if(sideCount) sideCount.textContent=`${k} / ${n}`;
  const topProgress=document.getElementById("topProgress");
  if(topProgress) topProgress.textContent=`${k} / ${n}`;
  const cnt=document.getElementById("cnt");
  if(cnt) cnt.textContent=`已学 ${k} / ${n}`;
  ["sideFill","fill"].forEach(id=>{
    const el=document.getElementById(id);
    if(el) el.style.width=pct+"%";
  });
}
function goNextUnread(){
  const core=window.HAPPYLLM_CORE||[];
  const done=loadDone();
  const next=core.find(id=>!done.has(id)) || core[core.length-1];
  if(next) location.href="c"+next+".html"+progressHash();
}
document.addEventListener("click",function(e){
  const a=e.target.closest("a[href]");
  if(!a) return;
  rememberProgress();
  const href=a.getAttribute("href");
  if(!href || href.startsWith("http") || href.startsWith("#") || href.startsWith("assets/")) return;
  const ph=progressHash();
  if(ph && !href.includes("#")) a.setAttribute("href",href+ph);
});
document.getElementById("continueBtn")?.addEventListener("click", goNextUnread);
const menuBtn=document.getElementById("menuBtn");
const overlay=document.getElementById("sideOverlay");
function closeNav(){ document.body.classList.remove("nav-open"); }
function openNav(){
  document.body.classList.add("nav-open");
  requestAnimationFrame(()=>{
    const a=document.querySelector(".nav-item.active");
    if(a) a.scrollIntoView({block:"center"});
  });
}
menuBtn?.addEventListener("click",()=>{
  if(document.body.classList.contains("nav-open")) closeNav(); else openNav();
});
overlay?.addEventListener("click",closeNav);
document.querySelectorAll(".nav-item").forEach(a=>a.addEventListener("click",closeNav));
if(window.matchMedia("(min-width: 981px)").matches){
  const activeNav=document.querySelector(".nav-item.active");
  if(activeNav) requestAnimationFrame(()=>activeNav.scrollIntoView({block:"center"}));
}
const spyHeads=[...document.querySelectorAll(".article-body h2[id], .article-body h3[id]")];
if(spyHeads.length && "IntersectionObserver" in window){
  const links=new Map([...document.querySelectorAll(".toc-list a")].map(a=>[a.getAttribute("href").slice(1),a]));
  const obs=new IntersectionObserver(entries=>{
    for(const en of entries){
      if(en.isIntersecting){
        links.forEach(a=>a.classList.remove("active"));
        const a=links.get(en.target.id);
        if(a) a.classList.add("active");
      }
    }
  },{rootMargin:"-15% 0px -75% 0px"});
  spyHeads.forEach(h=>obs.observe(h));
}
paintProgress();
"""

INDEX_JS = """
const done=loadDone();
document.querySelectorAll(".course-card input[data-id]").forEach(box=>{
  const id=box.dataset.id;
  box.checked=done.has(id);
  box.closest(".course-card").classList.toggle("done",box.checked);
  box.addEventListener("change",()=>{
    if(box.checked) done.add(id); else done.delete(id);
    saveDone(done);
    box.closest(".course-card").classList.toggle("done",box.checked);
    paintProgress();
  });
});
document.getElementById("reset")?.addEventListener("click",()=>{
  if(!confirm("确定清空所有完成标记？")) return;
  done.clear(); saveDone(done);
  document.querySelectorAll(".course-card input[data-id]").forEach(b=>{
    b.checked=false; b.closest(".course-card").classList.remove("done");
  });
  paintProgress();
});
paintProgress();
"""

CHAPTER_JS = """
const chapterId=document.body.dataset.id;
const markBox=document.getElementById("markdone");
if(markBox){
  const chapterDone=loadDone();
  markBox.checked=chapterDone.has(chapterId);
  markBox.addEventListener("change",()=>{
    if(markBox.checked) chapterDone.add(chapterId); else chapterDone.delete(chapterId);
    saveDone(chapterDone);
    paintProgress();
  });
}
"""


# ---------------------------------------------------------------- 页面模板
HEAD_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#f8f7ff">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>__TITLE__ · Happy-LLM 课程</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/themes/prism.min.css">
<style>__CSS__</style>
<script>
window.MathJax = {
  tex: { inlineMath: [['$','$']], displayMath: [['$$','$$']] },
  options: { skipHtmlTags: ['script','noscript','style','textarea','pre','code'] }
};
</script>
<script defer src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-core.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-clike.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-python.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-bash.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/prismjs@1.29.0/components/prism-json.min.js"></script>
</head><body data-id="__BODY_ID__" class="__BODY_CLASS__">
"""


def head_html(title: str, body_id: str, body_class: str) -> str:
    return (
        HEAD_TEMPLATE
        .replace("__TITLE__", html.escape(title))
        .replace("__CSS__", CSS)
        .replace("__BODY_ID__", html.escape(body_id))
        .replace("__BODY_CLASS__", body_class)
    )


def part_label(part: str) -> str:
    return {
        "准备": "第 0 周 · 热身",
        "基础": "第 1–4 周 · 原理",
        "实战": "第 5–9 周 · 动手",
        "进阶": "第 10–11 周 · Agentic RL",
        "收尾": "第 12 周 · 项目",
        "附录": "随时查阅",
        "拓展阅读": "选读 · LLM Blog",
    }.get(part, part)


def badge_html(ch: dict) -> str:
    out = ""
    if ch.get("optional"):
        out += '<span class="badge">选读</span>'
    if ch.get("advanced"):
        out += '<span class="badge adv">进阶</span>'
    return out


def sidebar_html(active_id: str | None) -> str:
    nav: list[str] = []
    current = None
    for ch in ALL:
        if ch["part"] != current:
            if current is not None:
                nav.append("</div>")
            current = ch["part"]
            nav.append(f'<div class="nav-group" data-part="{html.escape(current)}"><div class="nav-group-title">{html.escape(current)}</div>')
        cls = "nav-item active" if ch["id"] == active_id else "nav-item"
        badge = ""
        if ch.get("optional"):
            badge = '<span class="nav-badge">选读</span>'
        elif ch.get("advanced"):
            badge = '<span class="nav-badge">进阶</span>'
        nav.append(
            f'<a class="{cls}" href="c{ch["id"]}.html" data-id="{ch["id"]}" data-part="{html.escape(ch["part"])}">'
            f'<span class="nav-no">{ch["id"]}</span>'
            f'<span class="nav-title">{html.escape(ch["title"])}</span>{badge}</a>'
        )
    if current is not None:
        nav.append("</div>")

    return f"""<aside class="sidebar">
  <a class="brand" href="index.html">
    <span class="brand-mark">H</span>
    <span><b>Happy-LLM</b><small>从零开始构建大模型</small></span>
  </a>
  <div class="side-progress">
    <div class="side-progress-top"><span>学习进度</span><b id="sideCount">0 / {len(CORE_IDS)}</b></div>
    <div class="side-bar"><i id="sideFill"></i></div>
    <button class="continue" id="continueBtn">继续上次 →</button>
  </div>
  <div class="search-wrap">
    <input id="searchInput" type="search" placeholder="搜索章节 / 小节…" autocomplete="off">
    <div id="searchResults" class="search-results" hidden></div>
  </div>
  {''.join(nav)}
  <div class="side-links">
    <a href="c13.html">12 周计划</a>
    <a href="c14.html">自测</a>
    <a href="c15.html">学习方法</a>
    <a href="c16.html">代码验收</a>
    <a href="c12.html">毕业项目</a>
    <a href="index.html">课程首页</a>
  </div>
</aside>"""


def build_toc_rail(headings: list[dict]) -> str:
    if not headings:
        return ""
    items = []
    for h in headings:
        cls = "toc-h3" if h["level"] == 3 else "toc-h2"
        items.append(
            f'<li class="{cls}"><a href="#{h["id"]}">{html.escape(h["name"])}</a></li>'
        )
    return (
        '<aside class="toc-rail"><div class="toc-rail-in">'
        '<div class="toc-rail-title">本讲目录</div>'
        f'<ul class="toc-list">{"".join(items)}</ul>'
        '</div></aside>'
    )


def build_recall_box() -> str:
    return """<section class="recall-box">
  <div class="recall-head"><span class="recall-badge">5 分钟</span><h2>闭卷回忆</h2></div>
  <p>合上书和代码，先不看正文，写下：</p>
  <ol>
    <li>用 3 句话总结这一讲。</li>
    <li>不看书画出 1 个核心结构 / 公式。</li>
    <li>写下 1 个还没弄懂的问题，再回到对应小节核对。</li>
  </ol>
  <p class="recall-note">写完再对照正文；记不住的地方写进 <code>笔记/错题本.md</code>，按 D1 / D3 / D7 复测。</p>
</section>"""


def search_script(search_index: list[dict]) -> str:
    data = json.dumps(search_index, ensure_ascii=False).replace("</", "<\\/")
    core = json.dumps(CORE_IDS)
    return f"window.HAPPYLLM_SEARCH = {data}; window.HAPPYLLM_CORE = {core};"


def render_page(title: str, active_id: str | None, body_class: str,
                topbar: str, main: str, toc_rail: str,
                search_index: list[dict], page_js: str) -> str:
    app_class = "app with-toc" if toc_rail else "app"
    return (
        head_html(title, active_id or "index", body_class)
        + f'<div class="{app_class}">'
        + sidebar_html(active_id)
        + '<div class="side-overlay" id="sideOverlay"></div>'
        + '<div class="main">' + topbar + main + '</div>'
        + toc_rail
        + '</div>'
        + f'<script>{search_script(search_index)}</script>'
        + f'<script>{SEARCH_JS}</script>'
        + f'<script>{COMMON_JS}</script>'
        + f'<script>{page_js}</script>'
        + '</body></html>'
    )


# ---------------------------------------------------------------- 内容准备
def prepare_chapter(ch: dict) -> dict | None:
    src = ROOT / ch["src"]
    if not src.exists():
        print(f"  ! 跳过（找不到源文件）：{ch['src']}")
        return None

    raw = strip_first_h1(src.read_text(encoding="utf-8"))
    protected, codes, maths = protect_code_and_math(raw)
    protected = restore_codes(protected, codes)
    MD.reset()
    body = MD.convert(protected)
    toc_html = getattr(MD, "toc", "")
    headings = flatten_toc(getattr(MD, "toc_tokens", []))
    body = render_tasklists(body)
    body = rewrite_html(body, src.parent)
    body = restore_math(body, maths)
    body = re.sub(r'<img[^>]*data-src-missing="1"[^>]*>', "", body)
    return dict(body=body, toc=toc_html, headings=headings)


# ---------------------------------------------------------------- 页面构建
def build_chapter(ch: dict, data: dict, prev_ch: dict | None, next_ch: dict | None,
                  search_index: list[dict]) -> None:
    badges = badge_html(ch)
    cues = []
    for label, rel in ch.get("code", []):
        if (ROOT / rel).exists():
            cues.append(f'<a href="{jurl(rel)}" target="_blank">▶ {html.escape(label)}</a>')

    topbar = f"""<header class="topbar">
  <button class="menu-btn" id="menuBtn" aria-label="打开目录">☰</button>
  <div class="crumbs">
    <a href="index.html">课程</a><span>/</span>
    <span class="hide-mobile">{html.escape(ch['part'])}</span><span class="hide-mobile">/</span>
    <b>{html.escape(ch['title'])}</b>
  </div>
  <div class="top-actions">
    <label class="read-toggle" title="标记本章已读"><input type="checkbox" id="markdone"><span>本章已读</span></label>
    {f'<a class="top-next" href="c{next_ch["id"]}.html">下一讲 →</a>' if next_ch else ''}
  </div>
</header>"""

    tocbox = ""
    if data["toc"]:
        tocbox = f'<details class="tocbox"><summary>本章目录</summary>{data["toc"]}</details>'

    nav_prev = (
        f'<a href="c{prev_ch["id"]}.html">← {html.escape(prev_ch["title"])}</a>'
        if prev_ch else "<span></span>"
    )
    nav_next = (
        f'<a href="c{next_ch["id"]}.html">{html.escape(next_ch["title"])} →</a>'
        if next_ch else "<span></span>"
    )

    main = f"""<main class="article" data-part="{html.escape(ch['part'])}">
  <div class="article-head">
    <div class="kicker">{html.escape(ch['part'])} · {html.escape(ch['week'])}</div>
    <h1>{html.escape(ch['title'])}{badges}</h1>
    <p class="lede">{html.escape(ch['brief'])}</p>
    <div class="cues">{''.join(cues)}</div>
  </div>
  {tocbox}
  <div class="article-body">{data['body']}</div>
  {build_recall_box() if ch["id"] not in NO_RECALL else ""}
  <div class="pager">{nav_prev}{nav_next}</div>
  <p class="src">内容来自 <a href="https://github.com/datawhalechina/happy-llm" target="_blank">Happy-LLM（Datawhale）</a>，遵循 CC BY-NC-SA 4.0。本页由本地工具生成。</p>
</main>"""

    toc_rail = build_toc_rail(data["headings"])
    page = render_page(
        ch["title"], ch["id"], "page-chapter", topbar, main, toc_rail,
        search_index, CHAPTER_JS,
    )
    (OUT / f"c{ch['id']}.html").write_text(page, encoding="utf-8")


def chapter_card(ch: dict) -> str:
    badges = badge_html(ch)
    check = ""
    if not ch.get("optional") and not ch.get("appendix"):
        check = f'<label class="card-check"><input type="checkbox" data-id="{ch["id"]}"><span>已读</span></label>'
    tags = []
    for label, rel in ch.get("code", []):
        if (ROOT / rel).exists():
            tags.append(f'<a class="card-code" href="{jurl(rel)}" target="_blank">▶ {html.escape(label)}</a>')
    return f"""<article class="course-card" data-id="{ch['id']}" data-part="{html.escape(ch['part'])}">
  <div class="card-top">
    <span class="card-no">{ch['id']}</span>
    <a class="card-title" href="c{ch['id']}.html">{html.escape(ch['title'])}</a>{badges}
  </div>
  <p class="card-brief">{html.escape(ch['brief'])}</p>
  <div class="card-foot">
    <span class="card-week">{html.escape(ch['week'])}</span>
    {check}{''.join(tags)}
  </div>
</article>"""


def build_index(search_index: list[dict]) -> None:
    parts: list[str] = []
    for ch in ALL:
        if ch["part"] not in parts:
            parts.append(ch["part"])

    img_count = len([
        p for p in ASSETS.glob("*")
        if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg")
    ])

    sections = []
    for part in parts:
        chapters = [c for c in ALL if c["part"] == part]
        cards = "".join(chapter_card(c) for c in chapters)
        sections.append(f"""<section class="map-part" data-part="{html.escape(part)}">
  <div class="map-part-head">
    <div><h3>{html.escape(part)}</h3><span>{html.escape(part_label(part))}</span></div>
    <span class="map-count">{len(chapters)} 讲</span>
  </div>
  <div class="card-grid">{cards}</div>
</section>""")

    topbar = f"""<header class="topbar">
  <button class="menu-btn" id="menuBtn" aria-label="打开目录">☰</button>
  <div class="crumbs"><b>课程首页</b></div>
  <div class="top-actions">
    <a class="top-next" href="c13.html">12 周计划</a>
    <span class="top-progress" id="topProgress">0 / {len(CORE_IDS)}</span>
  </div>
</header>"""

    main = f"""<main class="landing">
  <section class="hero">
    <div class="hero-kicker">DATAWHALE · 开源课程</div>
    <h1>Happy-LLM</h1>
    <p class="hero-sub">从零开始构建大模型 · 8 章正文 + 7 篇拓展阅读</p>
    <p class="hero-desc">读原理、手写 LLaMA2、跑预训练/SFT、做 RAG 与 Agent。不是调用 API，而是把 LLM 拆开看一遍。</p>
    <div class="hero-actions">
      <a class="btn primary" href="c00.html">从第 00 讲开始 →</a>
      <button class="btn" id="continueBtn">继续上次</button>
      <a class="btn" href="c13.html">12 周计划</a>
    </div>
    <div class="hero-stats">
      <span><b>8</b> 章正文</span>
      <span><b>12</b> 周</span>
      <span><b>{len(ALL)}</b> 个页面</span>
      <span><b>{img_count}</b> 张图</span>
    </div>
  </section>

  <section class="panel progress-panel">
    <div class="panel-head"><h2>学习进度</h2><span id="cnt">已学 0 / {len(CORE_IDS)}</span></div>
    <div class="pbar"><i id="fill"></i></div>
    <div class="panel-foot">
      <p class="panel-note">勾选章节卡片或正文右上角「本章已读」，进度会保存在本机。</p>
      <button id="reset" class="linkbtn">重置进度</button>
    </div>
  </section>

  <section class="how">
    <h2>怎么开始</h2>
    <div class="how-grid">
      <div class="how-card"><span class="how-no">1</span><h3>启动</h3><p>双击 <code>开始学习.command</code>，后台启动 Jupyter 并打开本页。</p></div>
      <div class="how-card"><span class="how-no">2</span><h3>阅读</h3><p>按周读正文；公式、代码、图片都已排好，左侧可搜索。</p></div>
      <div class="how-card"><span class="how-no">3</span><h3>动手</h3><p>点「▶ 代码」在 Jupyter 打开对应目录，改参数、看结果。</p></div>
    </div>
  </section>

  <section class="course-map">
    <div class="course-map-head"><h2>课程地图</h2><span>{len(ALL)} 个页面 · 点击卡片进入</span></div>
    {''.join(sections)}
  </section>
</main>"""

    page = render_page(
        "课程首页", None, "page-index", topbar, main, "", search_index, INDEX_JS,
    )
    (OUT / "index.html").write_text(page, encoding="utf-8")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    ASSETS.mkdir(exist_ok=True)

    prepared: dict[str, dict] = {}
    for ch in ALL:
        data = prepare_chapter(ch)
        if data:
            prepared[ch["id"]] = data

    search_index = []
    for ch in ALL:
        data = prepared.get(ch["id"])
        if not data:
            continue
        search_index.append(dict(
            page=f"c{ch['id']}.html",
            title=ch["title"],
            part=ch["part"],
            brief=ch["brief"],
            headings=data["headings"],
        ))

    for i, ch in enumerate(ALL):
        if ch["id"] not in prepared:
            continue
        prev_ch = ALL[i - 1] if i > 0 else None
        next_ch = ALL[i + 1] if i + 1 < len(ALL) else None
        build_chapter(ch, prepared[ch["id"]], prev_ch, next_ch, search_index)

    build_index(search_index)
    (OUT / ".jupyter-url").write_text(JUPYTER + "\n", encoding="utf-8")
    print(f"已生成 {len(prepared)} 讲 + 课程首页 → {OUT}")
    print(f"代码链接端口：{JUPYTER}")
    if MISSING:
        print("缺失的本地资源：")
        for item in sorted(set(MISSING)):
            print("  -", item)


if __name__ == "__main__":
    main()
