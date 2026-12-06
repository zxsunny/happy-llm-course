# MEMORY.md · 项目稳定事实与决策

> 本文件只记录**已核实**的项目事实、决策和已知限制。
> 未核实的推测不能写进这里；需要记录时标注“未核实”。
> 最后更新：2026-12-06

---

## 1. 项目身份

- 项目名：Happy-LLM 从零开始构建大模型（本地课程站）
- 上游：<https://github.com/datawhalechina/happy-llm>
- 上游协议：CC BY-NC-SA 4.0
- 本地定位：把上游 8 章正文 + 7 篇拓展阅读整理成可读课程站，并补充学习计划、自测、毕业项目、笔记模板和启动脚本。
- 当前 Git 分支：`main`
- 上游基线 commit：`1e0b3a1e6f8936b8ba4bbd0673e8e2227d196c96`
  - 来源：`git log -1 --format='%H%n%h %s'`
  - 标题：`docs: use raw URLs for chapter 8 images`

---

## 2. 当前可用入口

| 入口 | 路径 | 说明 |
| --- | --- | --- |
| 本地首页 | `index.html` | 点击「进入课程」 |
| 课程站首页 | `课本/index.html` | 左侧栏 + 搜索 + 进度 + 课程地图 |
| 正文页 | `课本/c00.html` … `c12.html` | 各讲正文 |
| 附录 | `课本/c13.html` / `c14.html` / `c15.html` / `c16.html` | 12 周计划 / 分章自测 / 学习方法 / 代码验收 |
| 拓展阅读 | `课本/cx1.html` … `cx7.html` | 7 篇 Extra Chapter |
| 学习方法 | `课程资料/学习方法.md` | 证据、边界、7 步用法 |
| 代码验收 | `课程资料/代码验收清单.md` | 各章形状/行为/安全检查 |
| 错题本 | `笔记/错题本.md` | 修正记录 + D1/D3/D7 |
| 一键启动 | `开始学习.command` | 启动/复用 Jupyter，打开课程首页 |
| 一键停止 | `停止学习.command` | 停止本课程 Jupyter |
| 桌面快捷方式 | `~/Desktop/Happy-LLM 学习助手.app` | 内部复用 `开始学习.command` |
| 学习计划 | `STUDY_PLAN.md` | 12 周排期、环境、路线 |
| 毕业项目 | `课程资料/毕业项目.md` | 6 个项目方向 |
| 自测 | `课程资料/自测清单.md` | 按章问题 |
| 笔记 | `笔记/模板.md` | 笔记模板 |

---

## 3. 已核实的事实

| 事实 | 值 | 依据 |
| --- | --- | --- |
| 生成页面数 | 25 个 HTML（1 首页 + 24 内容页） | `ls 课本/*.html \| wc -l` |
| 本地化图片数 | 102 张 | `ls 课本/assets \| wc -l` |
| Jupyter 默认端口 | 8899 | `课本/.jupyter-url`、`开始学习.command` |
| 启动脚本实测 | 启动 8899 成功，`/api/status` 返回 200，随后已停止 | 实际运行 `开始学习.command` + `curl` |
| 桌面 App 实测 | `open ~/Desktop/Happy-LLM 学习助手.app` 后 8899 返回 200，随后已停止 | 实际运行 + `curl` |
| 当前风格 | Google Material：浅灰底、白色表面、蓝色 `#1a73e8`、轻阴影、无衬线 | `工具/生成课本.py` 主题覆盖层 + 浏览器截图 |
| 正文字号 | 22px | 浏览器 `getComputedStyle` |
| 侧栏导航字号 | 17px | 浏览器 `getComputedStyle` |
| 正文字号层级 | h1 42px / h2 29px / h3 23px | 浏览器 `getComputedStyle` |
| 进度保存 | localStorage + URL hash + `window.name` 兜底 | `工具/生成课本.py` 的 `COMMON_JS` |
| 代码链接 | 指向 `http://localhost:8899/lab/tree/...` | 生成器 `JUPYTER` 变量 + 页面 HTML |
| 公式/高亮 | MathJax / Prism 通过 CDN 加载 | 生成器 `HEAD_TEMPLATE` |
| Git 远程 | `origin` = 上游；`github` = `git@github.com:zxsunny/happy-llm-course.git` | `git remote -v` |
| 远端 main | `0402f22fb66bc375b76b0159ae25586553249ded` | `git ls-remote github` / `git rev-parse github/main` |
| 推送状态 | 本地 HEAD 与 `github/main` 一致，`git diff --stat HEAD github/main` 为空 | 实际 fetch + diff |
| 静态检查 | 15 项 unittest 全部通过 | `python -m unittest discover -s tests -v` |
| 学习方法页 | 检索练习、间隔复习、修正记录；不采用“几周速成” | `课程资料/学习方法.md` |

---

## 4. 关键决策

1. **静态课程站，不做后端**
   - 原因：零依赖、离线可读、方便分享。
   - 代价：进度只保存在本机，不能跨设备同步。

2. **Jupyter 使用 8899，不复用 8888**
   - 原因：参考项目已经占用 8888；避免误把别的课程目录当成当前项目。
   - 保障：`开始学习.command` 只在确认是本项目 Jupyter 时复用；端口变化会重新生成课本链接。

3. **正文和图片本地化，公式/高亮走 CDN**
   - 原因：正文离线可读；MathJax/Prism 体积大，放 CDN 更轻。
   - 代价：完全断网时公式显示为源码、代码不高亮。

4. **上游文件不改**
   - `docs/`、`Extra-Chapter/`、上游 `README.md`、`LICENSE.txt` 保持原样。
   - 本地更新方式：`git pull origin main` + `python 工具/生成课本.py`。
   - `origin` = 上游；`github` = 个人仓库；日常 `git push` 推个人仓库。

5. **桌面快捷方式复用项目脚本**
   - `.app` 只是启动器，不复制 Jupyter 逻辑，避免两套逻辑漂移。

6. **学习方法采用“检索练习 + 间隔复习 + 修正记录”**
   - 每讲加闭卷回忆框；学习计划加 D1/D3/D7；新增错题本。
   - 不采用“几周学会任何东西”“25 分钟是研究结论”“修正次数 KPI”等过度说法。

---

## 5. 已知限制 / 未验证

- 没有实际训练第 5/6/8 章模型：本机没有对应 GPU / TRIO 环境；只验证了页面、代码链接、启动脚本。
- 没有实测第 6 章 DeepSpeed 多卡训练、第 8 章 PyTRIO 远端训练。
- 公式和代码高亮依赖 CDN；完全离线时可能降级。
- `课本/.jupyter-url` 是生成文件，记录当前端口；端口变化后由启动脚本同步。
- 进度在 `file://` 下的浏览器存储行为可能因浏览器而异；已用 URL hash + `window.name` 做兜底。

---

## 6. 验证命令

```bash
# 规则/静态检查
python -m unittest discover -s tests -v

# 生成器语法 + 重新生成
python -m py_compile 工具/生成课本.py
python 工具/生成课本.py

# 脚本语法
bash -n 开始学习.command
bash -n 停止学习.command

# 查看当前基线
git log -1 --oneline
```

---

## 7. 维护方式

- 每次改动后：更新 `工作日志/YYYY-MM-DD.md`。
- 事实变化时：更新本文件，并注明依据。
- 规则变化时：更新 `AGENTS.md` 与 `RULES.md`。
- 测试变化时：更新 `tests/`。
