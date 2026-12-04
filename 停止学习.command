#!/bin/bash
# Happy-LLM · 停止后台服务
# 双击本文件即可停掉在后台运行的 Jupyter

echo "=============================================="
echo "  停止 Happy-LLM 的后台服务"
echo "=============================================="
echo

FOUND=0

# 1) 按记录的端口停
for P in $(cat /tmp/happyllm-jupyter.port 2>/dev/null); do
  PID=$(lsof -nP -iTCP:$P -sTCP:LISTEN -t 2>/dev/null | head -1)
  if [ -n "$PID" ]; then
    echo "找到服务：端口 ${P}，进程 ${PID}"
    kill "$PID" 2>/dev/null
    FOUND=1
  fi
done

# 2) 兜底：在 8899-8911 里找 jupyter
for P in $(seq 8899 8911); do
  PID=$(lsof -nP -iTCP:$P -sTCP:LISTEN -t 2>/dev/null | head -1)
  if [ -n "$PID" ] && ps -p "$PID" -o command= 2>/dev/null | grep -q "jupyter"; then
    echo "找到 Jupyter：端口 ${P}，进程 ${PID}"
    kill "$PID" 2>/dev/null
    FOUND=1
  fi
done

sleep 1

if [ $FOUND -eq 1 ]; then
  echo
  echo "✅ 已停止。浏览器里的页面刷新后会显示连不上，这是正常的。"
else
  echo "没有发现正在运行的服务。"
fi

rm -f /tmp/happyllm-jupyter.pid /tmp/happyllm-jupyter.port

echo
read -n 1 -s -r -p "按任意键关闭…"
exit 0
