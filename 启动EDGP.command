#!/bin/bash

# EDGP 本地管理端一键启动入口
# 双击此文件后启动 Django 开发服务器，并自动打开本地管理入口页。

cd "$(dirname "$0")" || exit 1

PORT="${EDGP_PORT:-8000}"
PYTHON=".venv/bin/python"
URL="http://127.0.0.1:${PORT}/"

printf '\n========================================\n'
printf '  EDGP 本地博客管理端\n'
printf '========================================\n\n'

if [ ! -x "$PYTHON" ]; then
    printf '错误：没有找到虚拟环境 Python：%s\n' "$PYTHON"
    printf '请先在项目目录执行：\n'
    printf '  python3 -m venv .venv\n'
    printf '  .venv/bin/pip install -r requirements.txt\n\n'
    exit 1
fi

if lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    printf '检测到端口 %s 已有服务在运行，直接打开管理入口：\n' "$PORT"
    printf '  %s\n\n' "$URL"
    open "$URL" >/dev/null 2>&1 &
    exit 0
fi

printf '正在启动本地服务：%s\n' "$URL"
printf '启动后会自动打开浏览器。\n'
printf '停止服务：在此终端按 Ctrl+C，或直接关闭窗口。\n\n'
printf '常用流程：\n'
printf '  1. 进入后台撰写/编辑博文\n'
printf '  2. 保存时点击“保存并生成静态页面”或“保存并发布上线”\n'
printf '  3. 发布后等待 GitHub Pages 刷新\n\n'

(
    sleep 2
    open "$URL" >/dev/null 2>&1
) &

"$PYTHON" manage.py runserver "127.0.0.1:${PORT}"
