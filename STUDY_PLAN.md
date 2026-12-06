# Happy-LLM 学习计划（中文版）

> 课程来源：[Datawhale / Happy-LLM](https://github.com/datawhalechina/happy-llm)，完全免费。
> 本仓库保留了上游全部正文、代码与图片，另外加了「课本」、学习计划、笔记模板、自测清单和毕业项目。
>
> **一句话定位**：不是“调用 API 做大模型应用”，而是**把 LLM 拆开，亲手搭一遍、训一遍、用一遍**。

---

## 0. 先看这里：这门课怎么用

### 三种入口，各管一件事

| 你想干什么 | 打开什么 | 说明 |
| --- | --- | --- |
| 按顺序读正文 | `课本/index.html` | 课程首页：左侧章节栏、全文搜索、阅读进度、公式渲染 |
| 跑代码 / 看 Notebook | 双击 `开始学习.command` | 后台启动 Jupyter Lab，再打开课本 |
| 看排期 / 做笔记 / 自测 | `STUDY_PLAN.md`、`课程资料/`、`笔记/` | 学习计划、自测清单、毕业项目、笔记模板 |

### 每天开始学习

1. 双击 **`开始学习.command`**。
2. 它会进入一个可用的 conda 环境（优先 `happyllm`，没有就用 `ai4beg`），后台启动 Jupyter，并打开 `课本/index.html`。
3. 读完一讲，勾选页面右上角「本章已读」；左侧栏和课程首页会记录进度。
4. 看到 **▶ 代码** 标签就点，Jupyter 会打开对应目录或脚本。
5. 学完关掉终端窗口不影响服务；要停服务双击 **`停止学习.command`**。

> 如果你只想读，不跑代码，直接双击 `课本/index.html` 也能看。公式和代码高亮需要联网加载 CDN；正文和图片已经本地化。

### 每讲固定五步

1. **读**：先读课本正文，建立概念地图，不急着抠公式。
2. **跑**：打开对应代码，先原样跑通，再**故意改参数**（学习率、batch size、层数、上下文长度）。
3. **记**：用 `笔记/模板.md` 写三段——一句话总结、核心结构、踩坑与实验结果。
4. **测**：用 `课程资料/自测清单.md` 对照，能不看书画出来才算过。
5. **复测**：D1 / D3 / D7 各回忆一次；做错、跑挂、讲不清的写进 `笔记/错题本.md`，按 `课程资料/代码验收清单.md` 检查。

> 方法依据、哪些有研究支持、哪些只是习惯，见 `课程资料/学习方法.md`。
> 不要用“连续打卡”代替“能闭卷讲清/能跑通”。

---

## 1. 课程定位与先修

### 适合谁

- 学过 Python，能读懂函数、类、`for` 循环。
- 了解一点深度学习（张量、梯度、反向传播）会轻松很多；没有也能补。
- 想真正理解 Transformer / 预训练 / SFT / RAG / Agent，而不是只会调 API。

### 先修补什么

| 缺口 | 最少补到什么程度 | 建议 |
| --- | --- | --- |
| Python | 会写函数、类、读文件、装包 | 先做一个小脚本：读文本、切词、统计词频 |
| PyTorch | 知道 `Tensor`、`nn.Module`、`loss.backward()`、`optimizer.step()` | 跑一遍官方 60 分钟入门 |
| 深度学习 | 知道什么是训练集/验证集、过拟合、梯度下降 | 能解释“为什么需要反向传播” |
| 线性代数 | 矩阵乘法、转置、softmax | 不必系统学，遇到公式再查 |

### 时间预算

- **轻量路径**：每周 6–8 小时，12 周读完前 7 章 + 做一个 RAG/评测项目。
- **完整路径**：每周 10–15 小时，12 周读完 8 章 + 跑通第 5/6 章训练 + 一个毕业项目。
- **只读不跑**：20–30 小时可以通读一遍，但第 5、6、8 章会明显吃力。

---

## 2. 环境准备（第 0 周）

Happy-LLM 的一个特点：**不同章节依赖差异大，官方建议分章建环境**。不要试图一个环境装完所有章节。

### 2.1 最低可用环境

如果你只想读正文 + 跑第 2 章 Transformer：

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r docs/chapter2/code/requirements.txt
```

### 2.2 按章安装

| 章节 | 依赖文件 | 硬件建议 |
| --- | --- | --- |
| 第 2 章 Transformer | `docs/chapter2/code/requirements.txt` | CPU 或单卡 GPU |
| 第 5 章 手写 LLaMA2 | `docs/chapter5/code/requirements.txt` | 单卡 GPU；小模型可先 CPU 调试 |
| 第 6 章 训练实践 | `docs/chapter6/code/requirements.txt` | 建议多卡；最小可单卡小样本 |
| 第 7 章 RAG | `docs/chapter7/RAG/requirements.txt` | CPU 可体验，检索吃内存 |
| 第 7 章 Agent | `docs/chapter7/Agent/requirements.txt` | CPU 可体验，按工具配置联网 |
| 第 8 章 Agentic RL | `docs/chapter8/requirements.txt` | CPU + 稳定网络；需要 TRIO 账号 |

安装示例：

```bash
python -m venv .venv-ch6
source .venv-ch6/bin/activate
pip install -r docs/chapter6/code/requirements.txt
```

> 第 8 章官方推荐 Python 3.13 + `uv`，并且使用 PyTRIO 远端完成模型采样与训练。**会产生费用**，第一次一定用单步、小 batch、短轨迹配置。

### 2.3 第 0 周检查清单

- [ ] 能打开 `课本/index.html`，目录、公式、代码块显示正常。
- [ ] 双击 `开始学习.command` 能启动 Jupyter，并在浏览器打开。
- [ ] 能新建一个 Notebook，`import torch` 成功（如果跑第 2 章）。
- [ ] 建好 `笔记/`，复制一份 `笔记/模板.md`。
- [ ] 决定自己的路线：**轻量路径**还是**完整路径**。

### 2.4 模型与数据下载

第 5 章跑不动完整训练时，可以直接下载作者训练好的 215M 模型做推理/对比：

| 资源 | 地址 |
| --- | --- |
| Happy-LLM-Chapter5-Base-215M | <https://www.modelscope.cn/models/kmno4zx/happy-llm-215M-base> |
| Happy-LLM-Chapter5-SFT-215M | <https://www.modelscope.cn/models/kmno4zx/happy-llm-215M-sft> |
| 第 5 章预训练数据（序列猴子） | <https://www.modelscope.cn/datasets/ddzhu123/seq-monkey> |
| 在线阅读 / PDF / PPT | 见上游 README 的「模型下载」「PDF 版本下载」「PPT 资源下载」 |

ModelScope 下载示例：

```bash
pip install modelscope
modelscope download --model kmno4zx/happy-llm-215M-sft --local_dir ./happy-llm-215M-sft
```

---

## 3. 12 周排期

> 周次是建议，不是 deadline。卡住就停一周，比假装学完更有用。
> 每讲后面的 `cXX` 是课本页码，例如 `c03` = `课本/c03.html`。

### 第 0 周：准备

- [ ] 读 `课本/c00.html`（学习与环境准备）
- [ ] 读 `课本/c01.html`（前言）
- [ ] 装好一个能跑第 2 章代码的环境
- [ ] 建好笔记目录
- [ ] 写下一句话：我学这门课是为了 ______

### 第 1 周：NLP 基础

- [ ] 读 `课本/c02.html`（第 1 章 NLP 基础概念）
- [ ] 重点：NLP 任务分类、分词/子词切分、BoW/TF-IDF、Word2Vec
- [ ] 动手：用 Python 统计一段中文/英文文本的词频，做一次简单分词
- [ ] 笔记：`笔记/01-NLP基础.md`
- [ ] 自测：第 1 章 5 问

### 第 2 周：Transformer

- [ ] 读 `课本/c03.html`（第 2 章 Transformer 架构）
- [ ] 重点：Attention 公式、Self-Attention、Multi-Head、位置编码、Encoder-Decoder
- [ ] 跑：`docs/chapter2/code/transformer.py`
- [ ] 改：把 `d_model`、`n_heads`、`n_layers` 各改一次，记录输出形状变化
- [ ] 笔记：手画一遍 Attention 和 Encoder Layer
- [ ] 自测：第 2 章 6 问

### 第 3 周：预训练语言模型

- [ ] 读 `课本/c04.html`（第 3 章 预训练语言模型）
- [ ] 重点：Encoder-only / Encoder-Decoder / Decoder-only 的差异
- [ ] 对比：BERT、T5、GPT 的训练目标与适用任务
- [ ] 笔记：画一张“三种架构 → 代表模型 → 典型任务”的表
- [ ] 自测：第 3 章 5 问

### 第 4 周：大语言模型

- [ ] 读 `课本/c05.html`（第 4 章 大语言模型）
- [ ] 重点：LLM 定义、预训练/SFT/偏好对齐、Scaling Law、涌现能力、幻觉
- [ ] 笔记：用 300 字解释“为什么大模型不是把 BERT 放大”
- [ ] 自测：第 4 章 5 问

### 第 5 周：手写 LLaMA2（上）

- [ ] 读 `课本/c06.html` 的 5.1 节
- [ ] 重点：RMSNorm、RoPE、Attention、MLP、Decoder Layer、完整 LLaMA2
- [ ] 跑：`docs/chapter5/code/model_sample.py` 里的模型定义
- [ ] 改：把 `n_heads` / `n_kv_heads` 改成 GQA 配置，观察参数量
- [ ] 笔记：画出 LLaMA2 Decoder Layer
- [ ] 自测：第 5 章前 2 问

### 第 6 周：手写 LLaMA2（下）

- [ ] 读 `课本/c06.html` 的 5.2–5.3 节
- [ ] 重点：Tokenizer 训练、预训练数据、Dataset、预训练、SFT
- [ ] 跑：`docs/chapter5/code/train_tokenizer.py`（小语料即可）
- [ ] 有 GPU：按第 5 章流程训练 215M 小模型；没有 GPU：只跑通数据与模型前向
- [ ] 笔记：记录 loss 曲线、显存、batch size、学习率
- [ ] 自测：第 5 章后 4 问

### 第 7 周：训练框架与 SFT

- [ ] 读 `课本/c07.html`（第 6 章 大模型训练流程实践）的 6.1–6.2
- [ ] 重点：Transformers、Trainer、DeepSpeed、SFT 数据格式、loss mask
- [ ] 跑：`docs/chapter6/code/` 里的数据下载 / 预处理脚本（先小样本）
- [ ] 笔记：画一张“数据 → tokenize → collate → forward → loss → backward”的图
- [ ] 自测：第 6 章前 5 问

### 第 8 周：PEFT 与偏好对齐

- [ ] 读 `课本/c07.html` 的 6.3–6.4
- [ ] 读 `课本/c08.html`（第六章实践说明）
- [ ] 选读 `课本/c09.html`（偏好对齐专题）
- [ ] 重点：LoRA、QLoRA、DPO、RLHF 的取舍
- [ ] 有 GPU：跑一次 LoRA 微调；没有 GPU：读懂 `finetune.py` 的关键参数
- [ ] 笔记：LoRA 为什么省显存？QLoRA 多省了什么？
- [ ] 自测：第 6 章后 5 问

### 第 9 周：应用层（评测 / RAG / Agent）

- [ ] 读 `课本/c10.html`（第 7 章 大模型应用）
- [ ] 重点：评测、RAG 全链路、Agent 工具调用
- [ ] 跑：`docs/chapter7/RAG/` 的最小 demo（用自己的 1–2 篇文档）
- [ ] 跑：`docs/chapter7/Agent/` 的最小 demo（先接一个工具）
- [ ] 笔记：画 RAG 链路图；记录一次检索失败案例
- [ ] 自测：第 7 章 6 问

### 第 10 周：Agentic RL（上）

- [ ] 读 `课本/c11.html` 的 8.1–8.2
- [ ] 重点：PPO → GRPO、group advantage、On-Policy Distillation
- [ ] 跑：`docs/chapter8/grpo/01-demo-sync.py` 的单步/小 batch
- [ ] 跑：`docs/chapter8/opd/01-demo-sync.py`（先确认模型可用）
- [ ] 笔记：PPO 和 GRPO 的对比表
- [ ] 自测：第 8 章前 3 问

### 第 11 周：Agentic RL（下）

- [ ] 读 `课本/c11.html` 的 8.3–8.4
- [ ] 重点：Search-R1 多轮 rollout、ReTool 工具协议、reward 与 mask
- [ ] 跑：Search-R1 的 Wikipedia 后端小实验；ReTool 只在隔离环境跑
- [ ] 安全：不要在 ReTool 环境里放 API Key、SSH、云凭证
- [ ] 笔记：画多轮 rollout 状态机
- [ ] 自测：第 8 章后 3 问

### 第 12 周：毕业项目与复盘

- [ ] 读 `课本/c12.html`（毕业项目与课程复盘）
- [ ] 从 A–F 里选一个项目，按交付物清单完成
- [ ] 写 `项目/README.md` 和 `项目/report.md`
- [ ] 写 `笔记/课程复盘.md`
- [ ] 自测：把八章的自测清单过一遍，标出还欠的
- [ ] 给自己一句话：下一步深入 ______

---

## 4. 两条路线：没 GPU 也能学

### 轻量路径（CPU / 核显 / 无 TRIO）

重点：**原理 + 应用**，不硬刚大规模训练。

- 第 1–4 章：完整读。
- 第 2 章：跑 `transformer.py`，改结构、看形状。
- 第 5 章：只跑模型定义、Tokenizer、数据预处理和前向；不训练 215M。
- 第 6 章：读懂训练脚本和 LoRA 参数；不跑完整 DeepSpeed。
- 第 7 章：完整做 RAG 或评测项目（最容易出成果）。
- 第 8 章：读 GRPO/OPD 的同步版代码，理解算法；不跑大实验。

**毕业项目建议**：C（RAG 知识库问答）或 F（模型评测报告）。

### 完整路径（单卡 / 多卡 GPU）

- 第 2 章：手写 Transformer，跑通。
- 第 5 章：训练 Tokenizer + 预训练 215M + SFT。
- 第 6 章：Qwen2.5-0.5B/1.5B LoRA/QLoRA，做一次领域微调。
- 第 7 章：RAG + Agent 各做一个 demo。
- 第 8 章：有 TRIO 就复现 GRPO/OPD 小实验。

**毕业项目建议**：A（从零训练）或 B（LoRA 微调）或 E（Agentic RL）。

---

## 5. 笔记与自测

### 笔记模板

每次复制 `笔记/模板.md`，最少写三段：

```markdown
## 第 X 章 · 标题
- 解决什么问题：
- 核心结构/公式（画图）：
- 我踩的坑 & 实验结果：
```

### 自测

`课程资料/自测清单.md` 按章列了问题。用法：

1. 合上书，先写答案。
2. 回去对照，标出“说不清”的。
3. 说不清的，不是背答案，而是回到对应小节重读。

### 复习节奏（D1 / D3 / D7）

不要学完就丢。每讲至少复测三次：

| 时间 | 做什么 |
| --- | --- |
| 当天 | 闭卷回忆 5 分钟：3 句话总结 + 1 个核心结构 + 1 个没懂的问题 |
| 第 2 天（D1） | 只看问题，不看答案，复述一遍 |
| 第 4 天（D3） | 做一道跨章对比题，或重跑一次代码检查 |
| 第 8 天（D7） | 再测一次；还会错的地方，重新排 D1 / D3 |
| 每周末 | 30–60 分钟混合复习：本周 + 上周内容混着测 |

> 1/3/7 天是合理启发式，不是最优解；如果你两周都记不住一半，缩短间隔；如果连续两次都能不看资料讲清/跑通，拉长间隔。

### 修正记录

做错、跑挂、讲不清，不要只写“下次注意”。写进 `笔记/错题本.md`：

- 我错在哪（具体到公式、形状、参数、步骤）；
- 正确做法是什么；
- 我怎么验证它真的对了；
- D1 / D3 / D7 复测是否还会错。

代码章用 `课程资料/代码验收清单.md` 做检查；概念章用“能否讲给外行听”做检查。

### 每周复盘（10 分钟）

- 这周真正理解的一个概念：______
- 这周没跑通的一件事：______
- 下周第一件事：______

---

## 6. 毕业项目

见 `课程资料/毕业项目.md`，里面有 6 个方向、交付物模板和验收标准。

最小要求：

- [ ] 代码能按 README 跑通
- [ ] 有一个可展示的结果（截图 / 样例 / 曲线）
- [ ] 写了失败案例
- [ ] 写了 1–2 页技术报告
- [ ] 写了课程复盘

---

## 7. 常见问题

### Q1：必须按顺序学吗？

前 4 章建议按顺序；第 5–8 章可以按兴趣跳，但第 5 章是第 6 章的地基，第 7 章是第 8 章的应用背景。

### Q2：没有 GPU 能学吗？

能。走“轻量路径”：第 1–4 章完整读，第 5 章跑前向和 Tokenizer，第 6 章读代码，第 7 章做 RAG/评测。不要假装自己训了 215M。

### Q3：数学不好怎么办？

遇到公式先问三个问题：输入输出是什么形状？在算什么？为什么要这一步？把这三个问题答出来，比推导更重要。需要时再补矩阵乘法和 softmax。

### Q4：代码跑不通怎么办？

1. 先确认环境是不是对应章节的 `requirements.txt`。
2. 先跑最小样例，不要一上来全量数据。
3. 看显存 / 路径 / 版本，不要先怀疑算法。
4. 把报错原文和你的环境写进笔记，再去 issue 区搜。

### Q5：第 8 章一定要学吗？

不一定。它是进阶内容，依赖 TRIO 账号和费用。先确保第 1–7 章扎实；第 8 章可以只读算法部分，代码作为选修。

### Q6：学完能做什么？

你能：读懂主流 LLM 的结构；手写一个 LLaMA2；理解预训练/SFT/LoRA；搭 RAG 和 Agent；知道 Agentic RL 在做什么。**不等于**能训一个 GPT-4，但足以让你在看论文、读源码、做项目时不再发懵。

---

## 8. 全量状态表（本地新增文件）

| 文件 / 目录 | 作用 |
| --- | --- |
| `STUDY_PLAN.md` | 本文件：12 周学习计划 |
| `课本/index.html` | 课程首页：左侧栏 + 搜索 + 进度 + 课程地图 |
| `课本/c00.html` … `c12.html` | 正文各讲 |
| `课本/c13.html` | 12 周学习计划 |
| `课本/c14.html` | 分章自测清单 |
| `课本/c15.html` | 学习方法（检索练习、间隔复习、修正记录） |
| `课本/c16.html` | 代码验收清单 |
| `课本/cx1.html` … `cx7.html` | 拓展阅读 |
| `课本/assets/` | 本地化图片 |
| `工具/生成课本.py` | 从 Markdown 重新生成课本 |
| `工具/requirements.txt` | 生成器依赖（`markdown`） |
| `AGENTS.md` | 项目最高优先级强制规则 |
| `RULES.md` | 快速执行清单 |
| `MEMORY.md` | 稳定事实、决策、已知限制 |
| `工作日志/` | 每次改动的记录 |
| `tests/` | 课程站静态检查 |
| `AGENTS.local.md` | 本地补充说明（部分已并入 `AGENTS.md`） |
| `opencode.json` | 让 OpenCode 读取 `AGENTS.md` / `RULES.md` / `AGENTS.local.md` |
| `开始学习.command` | 启动 Jupyter + 打开课本 |
| `停止学习.command` | 停止后台 Jupyter |
| `课程资料/毕业项目.md` | 毕业项目说明 |
| `课程资料/自测清单.md` | 分章自测问题 |
| `课程资料/学习方法.md` | 学习方法的证据、边界和 7 步用法 |
| `课程资料/代码验收清单.md` | 各章代码的形状/行为/安全检查 |
| `笔记/模板.md` | 笔记模板 |
| `笔记/错题本.md` | 修正记录 + D1/D3/D7 复测 |
| `笔记/README.md` | 笔记目录说明 |

### 重新生成课本

课程内容更新后：

```bash
source ~/miniforge3/etc/profile.d/conda.sh
conda activate ai4beg        # 或任何装了 markdown 的环境
python 工具/生成课本.py
```

会覆盖 `课本/`。如果你自己改过 `课本/` 里的页面，先备份。

### 更新上游课程

```bash
# origin = 上游 datawhalechina/happy-llm
git pull origin main
python 工具/生成课本.py
```

> 日常保存版本推到 `github`（个人仓库 `zxsunny/happy-llm-course`）：
> `git push`。当前 `main` 跟踪 `github/main`。
>
> 上游是 CC BY-NC-SA 4.0，非商业使用、署名、相同方式共享。本仓库只是本地学习组织，不改变上游协议。
