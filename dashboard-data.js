// dashboard-data.js — 常驻 dashboard 的数据源（模板占位版）。
// Parallight 不变要求：课程每一步都可视化。学习者每跑完一个实验，
// Mentor 就往 window.DASHBOARD 末尾 append 一条 {key,label,file,hint,code,steps}。
// HTML(tool-mechanism.html) 会自动按这个数组生成 tab —— append 时不用碰 HTML。
//
// entry schema:
//   { key:'唯一英文短名', label:'① 一句话标题', file:'对应的源文件',
//     hint:'这个实验一句话看到了什么',
//     code:[[行号, '<该行高亮 HTML>'], …],
//     steps:[{ n:'STEP 1', t:'这一步在干嘛', who:'model|you|spec', whoTxt:'谁在动手',
//              lines:[行号…], io:'<这一步真实的请求/返回/输出 HTML>' }, …] }

window.DASHBOARD = [
  { key:'mcp-discovery', label:'① MCP 工具发现', file:'probe_mcp.py',
    hint:'用别人的 MCP = 加一段 config，不写工具代码。26 个工具在握手那一刻「递」进来。',
    code:[
      [47, 'send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})'],
      [48, 'resp = read_resp()'],
      [49, 'tools = resp.get("result", {}).get("tools", []) if resp else []'],
    ],
    steps:[
      { n:'STEP 1', t:'initialize 握手', who:'you', whoTxt:'client (你)',
        lines:[35,36,37,38,39,40,41,42],
        io:'<div class="card"><div class="box">→ {"method":"initialize", ...}<br>← {"result":{"serverInfo":{"name":"github-mcp-server","version":"0.6.2"}}}</div></div>' },
      { n:'STEP 2', t:'tools/list 工具发现', who:'you', whoTxt:'client (你)',
        lines:[47,48,49],
        io:'<div class="card"><div class="box">→ {"method":"tools/list"}<br>← {"result":{"tools":[{name:"create_or_update_file"},{name:"search_repositories"},...共 26 个]}}</div></div>' },
      { n:'TAKEAWAY', t:'核心结论', who:'spec', whoTxt:'理解',
        lines:[],
        io:'<div class="card"><div class="box">工具不在模型里，是<b>连接时</b>由 server <b>动态告知</b> client，client 再把清单塞进 prompt 的 tools 字段。所以模型不是「天生会调 GitHub」，是<b>每次被喂了工具说明书才知道能用什么</b>。</div></div>' },
    ] },

  { key:'token-compare', label:'② 隔离+按需 vs 无脑塞', file:'token_compare.py',
    hint:'按需 = 在模型看到正文之前用轻量指针筛选，筛掉的正文不进 context。省 61% token。',
    code:[
      [73, 'messages_step1 = [{"role": "user", "content": f"...请选出最值得深入阅读的 3 条..."}]'],
      [82, 'selected_ids = [int(x) - 1 for x in selected_str.split(",")]'],
      [91, 'content = fetch_content(item["url"])  # 只抓被选中的'],
    ],
    steps:[
      { n:'方案 A', t:'无脑塞：10 条全抓正文 → 全塞', who:'you', whoTxt:'你的代码',
        lines:[],
        io:'<div class="card"><div class="box">input_tokens = <b>7,844</b></div></div>' },
      { n:'方案 B STEP1', t:'只给标题+链接（轻量指针）', who:'model', whoTxt:'模型选',
        lines:[73,74,75,76,77],
        io:'<div class="card"><div class="box">→ "以下是 10 条标题，选 3 条"<br>← "7,9,10"<br>花费: 几百 token</div></div>' },
      { n:'方案 B STEP2', t:'只抓被选中的 3 条正文', who:'you', whoTxt:'你的代码',
        lines:[89,90,91,92],
        io:'<div class="card"><div class="box">7 条正文<b>从未进过模型</b><br>input_tokens = <b>3,034</b></div></div>' },
      { n:'TAKEAWAY', t:'核心结论', who:'spec', whoTxt:'理解',
        lines:[],
        io:'<div class="card"><div class="box">「按需」不是让模型跳着读——模型看见就要 attention。<br>真正的按需 = <b>你的代码</b>先用指针筛，筛完才喂正文。<br>差距: <b>2.6 倍</b>，节省 <b>61%</b> token。</div></div>' },
    ] },

  { key:'offload-compact', label:'③ 卸载 + 压缩 + 去重', file:'broadcast/digest.py',
    hint:'agent 的记忆不在模型里，在你给它的文件里。卸载让它跨天记得，压缩让历史不爆 context。',
    code:[
      [22, 'def load_seen() -> set:  # 卸载：读回来'],
      [40, 'def append(title, body):  # 卸载：写出去'],
      [47, 'def history_compacted(max_chars=800):  # 压缩：只取最后 800 字符'],
    ],
    steps:[
      { n:'卸载-读', t:'load_seen()：从 digest.md 读历史 URL', who:'you', whoTxt:'你的代码',
        lines:[22,23,24,25,26,27,28,29,30,31],
        io:'<div class="card"><div class="box">digest.md → set(["https://...", "https://...", ...])</div></div>' },
      { n:'去重', t:'dedup()：比对 URL，去掉播过的', who:'you', whoTxt:'你的代码',
        lines:[34,35,36,37],
        io:'<div class="card"><div class="box">今天 10 条 → 去掉 seen 里有的 → 剩 7 条新的</div></div>' },
      { n:'卸载-写', t:'append()：今日播报追加到 digest.md', who:'you', whoTxt:'你的代码',
        lines:[40,41,42,43,44],
        io:'<div class="card"><div class="box">播报结果 → digest.md（带日期戳）</div></div>' },
      { n:'压缩', t:'history_compacted()：只取最后 800 字符', who:'you', whoTxt:'你的代码',
        lines:[47,48,49,50,51,52],
        io:'<div class="card"><div class="box">100 天历史 200k → 只取 800 字符<br>永远可控，不会撞 context 上限</div></div>' },
      { n:'TAKEAWAY', t:'核心结论', who:'spec', whoTxt:'理解',
        lines:[],
        io:'<div class="card"><div class="box">模型是失忆症患者，但它会读文件。<br><b>agent 的记忆 = 你给它读的文件</b>。<br>卸载、压缩、去重都是<b>你的代码</b>做的，不是模型做的。</div></div>' },
    ] },

  { key:'deliver-feishu', label:'④ 投递：飞书测试', file:'broadcast/deliver/feishu.py',
    hint:'投递 = 一个 POST + 一段 JSON。send path + 收件端两头都要通。凭据即密码，绝不进 git/聊天/截图。',
    code:[
      [28, 'def push(title: str, markdown: str) -> dict:'],
      [46, 'r = httpx.post(url, json=payload, timeout=20)'],
      [51, 'return {"ok": data.get("code") == 0, ...}'],
    ],
    steps:[
      { n:'POST', t:'httpx.post(webhook_url, json=payload)', who:'you', whoTxt:'你的代码',
        lines:[45,46,47],
        io:'<div class="card"><div class="box">→ POST https://open.feishu.cn/.../hook/80a9...<br>body: {"msg_type":"text","content":{"text":"📡 投递测试..."}}</div></div>' },
      { n:'RESP', t:'飞书返回', who:'spec', whoTxt:'飞书服务器',
        lines:[],
        io:'<div class="card"><div class="box">← 200<br>{"StatusCode":0,"code":0,"msg":"success"}<br><b>ok: True ✅</b></div></div>' },
      { n:'TAKEAWAY', t:'核心结论', who:'spec', whoTxt:'理解',
        lines:[],
        io:'<div class="card"><div class="box">投递 = send path（agent 在哪发）+ 收件端（你在哪读），两头都要通。<br>webhook URL 本身就是凭据——拿到 = 能往群里发。<br>「发出去」(transport) ≠ 「收得到」(deliverability)。</div></div>' },
    ] },
];
