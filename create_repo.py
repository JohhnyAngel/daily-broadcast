"""用 GitHub MCP 创建仓库 —— 第 5 幕部署的第一步。"""
import os
import json
import subprocess
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN", "")

proc = subprocess.Popen(
    "npx -y @modelcontextprotocol/server-github",
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    env={**os.environ, "GITHUB_PERSONAL_ACCESS_TOKEN": TOKEN},
    text=True,
    bufsize=1,
    shell=True,
)


def send(msg):
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def read_resp():
    while True:
        line = proc.stdout.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            continue
        try:
            return json.loads(line)
        except json.JSONDecodeError:
            continue


# 1. initialize
send({
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "deploy", "version": "0.1"}}
})
read_resp()
send({"jsonrpc": "2.0", "method": "notifications/initialized"})

# 2. 调用 create_repository 工具
send({
    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
    "params": {
        "name": "create_repository",
        "arguments": {
            "name": "daily-broadcast",
            "description": "每日播报 Agent —— 从 arXiv/HN/GitHub Trending 抓取、生成摘要、推送到飞书。Parallight Lab 作业。",
            "private": False,  # 公开仓库，Actions 免费
            "autoInit": True,  # 自动初始化，带 README
        }
    }
})

resp = read_resp()
print("MCP 返回:")
print(json.dumps(resp, indent=2, ensure_ascii=False))

proc.terminate()
