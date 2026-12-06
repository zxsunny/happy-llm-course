# tests

## 运行

```bash
cd "/Users/zhangxu/2.1 学习 AI 笔记与练习/2.1. 课程/Happy-LLM从零开始构建大模型"
python -m unittest discover -s tests -v
```

## 覆盖范围

- 四类治理文件：`AGENTS.md`、`RULES.md`、`MEMORY.md`、`工作日志/`
- `opencode.json` 是否加载 `AGENTS.md` / `RULES.md`
- 课程站页面是否齐全（25 个 HTML）
- 页面是否有模板残留 token
- 页面本地链接 / 图片是否都存在
- 正文页是否有闭卷回忆框；附录/项目页是否没有
- 学习方法页、代码验收页、错题本模板是否包含关键内容
- Google 主题与关键字号（正文 22px、侧栏 17px）
- `.jupyter-url` 端口格式
- 启动 / 停止脚本可执行且 `bash -n` 通过
- 桌面快捷方式（存在时检查结构，不存在时跳过）

## 说明

这是静态检查，不替代浏览器目测。涉及 UI 的改动仍必须实际打开页面，检查桌面和窄屏。
