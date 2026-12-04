#!/bin/bash
# Happy-LLM · 一键开始学习
# 双击本文件 → 进入可用环境 → 后台启动 Jupyter（关掉本窗口也继续）→ 打开课本

cd "$(dirname "$0")" || exit 1

echo "=============================================="
echo "  Happy-LLM · 从零开始构建大模型"
echo "=============================================="
echo

# ---------------------------------------------------------------
# 选环境：优先 happyllm，其次 ai4beg，最后当前 python
# ---------------------------------------------------------------
if [ -f "$HOME/miniforge3/etc/profile.d/conda.sh" ]; then
  source "$HOME/miniforge3/etc/profile.d/conda.sh"
fi

ENV_NAME=""
if command -v conda >/dev/null 2>&1; then
  if conda env list 2>/dev/null | awk '{print $1}' | grep -qx "happyllm"; then
    ENV_NAME="happyllm"
    conda activate happyllm
  elif conda env list 2>/dev/null | awk '{print $1}' | grep -qx "ai4beg"; then
    ENV_NAME="ai4beg"
    conda activate ai4beg
  fi
fi

if ! command -v jupyter >/dev/null 2>&1; then
  echo "⚠️  没有找到 jupyter，只打开课本。"
  echo "   要跑代码，请先安装：pip install jupyterlab"
  [ -f "课本/index.html" ] && open "课本/index.html"
  echo
  read -n 1 -s -r -p "按任意键关闭…"
  exit 0
fi

PYVER=$(python -V 2>&1 | awk '{print $2}')
if [ -n "$ENV_NAME" ]; then
  echo "✅ 环境：${ENV_NAME}  (Python ${PYVER})"
else
  echo "✅ 环境：当前 Python  (${PYVER})"
fi
echo "   提示：第 5/6/8 章建议按章节单独建环境，见 STUDY_PLAN.md。"
echo

# ---------------------------------------------------------------
# 课本里的代码链接要和 Jupyter 端口一致
# ---------------------------------------------------------------
sync_textbook() {
  local port="$1"
  local url="http://localhost:${port}"
  local current=""
  [ -f "课本/.jupyter-url" ] && current="$(cat 课本/.jupyter-url 2>/dev/null)"
  if [ "$current" != "$url" ]; then
    echo "🔧 同步课本里的代码链接端口 → ${port} …"
    if HAPPYLLM_JUPYTER_URL="$url" python 工具/生成课本.py > /tmp/happyllm-textbook.log 2>&1; then
      echo "✅ 课本已同步"
    else
      echo "⚠️ 课本同步失败（不影响阅读）；日志：/tmp/happyllm-textbook.log"
    fi
  fi
}

# ---------------------------------------------------------------
# 找端口：优先 8899，避开其他项目的 8888
# ---------------------------------------------------------------
PORT=8899
while [ $PORT -le 8910 ]; do
  if ! lsof -nP -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
    break
  fi
  # 端口被占用：只有确认是本仓库的 Jupyter 才复用
  if curl -s -o /dev/null --max-time 1 "http://localhost:$PORT/api/status" \
     && curl -s -o /dev/null --max-time 1 "http://localhost:$PORT/api/contents/docs/chapter8"; then
    echo "✅ 本课程的 Jupyter 已经在运行（端口 ${PORT}）"
    echo "$PORT" > /tmp/happyllm-jupyter.port
    sync_textbook "$PORT"
    open "http://localhost:$PORT/lab"
    [ -f "课本/index.html" ] && sleep 1 && open "课本/index.html"
    echo
    echo "提示：要停止服务，双击「停止学习.command」"
    sleep 2
    exit 0
  fi
  PORT=$((PORT+1))
done

if [ $PORT -gt 8910 ]; then
  echo "❌ 8899–8910 都被占用了，改用 8911。"
  PORT=8911
fi

# ---------------------------------------------------------------
# 后台启动：nohup 忽略挂断信号 + disown 脱离本终端
# ---------------------------------------------------------------
echo "🚀 后台启动 Jupyter（端口 ${PORT}）…"
nohup jupyter lab \
  --no-browser \
  --port="$PORT" \
  --ServerApp.token='' \
  --ServerApp.password='' \
  --notebook-dir="$(pwd)" \
  >> /tmp/happyllm-jupyter.log 2>&1 < /dev/null &
JPID=$!
disown $JPID 2>/dev/null || true

echo "$JPID" > /tmp/happyllm-jupyter.pid
echo "$PORT" > /tmp/happyllm-jupyter.port

# 等它就绪（最多 40 秒）
for i in $(seq 1 80); do
  if curl -s -o /dev/null --max-time 1 "http://localhost:$PORT/api/status"; then
    break
  fi
  sleep 0.5
done

if ! curl -s -o /dev/null --max-time 2 "http://localhost:$PORT/api/status"; then
  echo "❌ 启动失败，日志：/tmp/happyllm-jupyter.log"
  tail -15 /tmp/happyllm-jupyter.log
  echo
  echo "仍然可以直接读课本："
  [ -f "课本/index.html" ] && open "课本/index.html"
  read -n 1 -s -r -p "按任意键关闭…"; exit 1
fi

echo "✅ 已就绪：http://localhost:$PORT/lab"
sync_textbook "$PORT"
open "http://localhost:$PORT/lab"
sleep 1
[ -f "课本/index.html" ] && open "课本/index.html"

echo
echo "──────────────────────────────────────────────"
echo "  Jupyter 已在后台运行（进程号 ${JPID}）"
echo "  现在可以直接关掉本窗口，服务不会停。"
echo "  下次想停：双击「停止学习.command」"
echo "──────────────────────────────────────────────"
sleep 3
exit 0
