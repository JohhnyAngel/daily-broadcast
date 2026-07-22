"""第 1 幕实验：亲手做一次 MCP 工具发现。
不依赖 mcp SDK —— 直接用子进程 + JSON-RPC 跟 GitHub MCP server 说话，
证明『协议就是约定怎么对话』。启动 server → 发 initialize → 发 tools/list → 打印工具清单。
"""
import os
import json
import subprocess
import sys
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.environ.get("GITHUB_PERSONAL_ACCESS_TOKEN", "")
if not TOKEN:
    print("❌ GITHUB_PERSONAL_ACCESS_TOKEN 没读到，检查 .env")
    sys.exit(1)

# 启动 GitHub MCP server（stdio 模式）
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
    """JSON-RPC over stdio：一行一个 JSON 消息。"""
    line = json.dumps(msg)
    proc.stdin.write(line + "\n")
    proc.stdin.flush()


def read_resp():
    """读一行返回（跳过 stderr 噪声）。"""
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
            continue  # server 的日志行，跳过


# 1) initialize —— 协议握手
send({
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {"name": "probe", "version": "0.1"},
    },
})
init = read_resp()
server_info = init.get("result", {}).get("serverInfo", {}) if init else {}
print(f"✅ 握手成功 — server: {server_info.get('name')} {server_info.get('version')}")

# 2) initialized 通知
send({"jsonrpc": "2.0", "method": "notifications/initialized"})

# 3) tools/list —— 这就是『工具发现』那一刻
send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
resp = read_resp()
tools = resp.get("result", {}).get("tools", []) if resp else []

print(f"\n📦 GitHub MCP 一共发现了 {len(tools)} 个工具：\n")
for i, t in enumerate(tools, 1):
    print(f"  {i:2d}. {t['name']}")

proc.terminate()
