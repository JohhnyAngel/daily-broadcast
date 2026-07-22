"""第 2 幕实验：无脑塞 vs 隔离+按需，亲眼看 input_tokens 差多少。

方案 A（无脑塞）：抓 HN 10 条 + 每条正文 → 全塞进一个 prompt → 模型摘要
方案 B（隔离+按需）：只给标题+链接 → 模型选 3 条 → 单独抓那 3 条正文 → 摘要

输出：两种方案的 input_tokens，以及差距倍数。
"""
import os
import sys
import httpx
from dotenv import load_dotenv

load_dotenv()

# ── LLM 客户端（复用 lab 的 agent_llm）──
sys.path.insert(0, os.path.dirname(__file__))
from broadcast.agent_llm import complete, text_of

# ── 抓 HN 数据 ──
def fetch_hn_items(n=10):
    """抓 HN 最新 n 条（带标题、链接、分数）。"""
    r = httpx.get(
        "https://hn.algolia.com/api/v1/search_by_date",
        params={"tags": "story", "hitsPerPage": n, "numericFilters": "points>30"},
        timeout=30,
        follow_redirects=True,
    )
    r.raise_for_status()
    items = []
    for h in r.json().get("hits", []):
        items.append({
            "title": h.get("title") or "(no title)",
            "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
            "points": h.get("points", 0),
        })
    return items


def fetch_content(url, max_chars=3000):
    """抓 URL 正文（简化：只取前 max_chars 字符，真实场景会用 readability 提取）。"""
    try:
        r = httpx.get(url, timeout=15, follow_redirects=True)
        r.raise_for_status()
        text = r.text[:max_chars]
        return text
    except Exception as e:
        return f"(fetch error: {e})"


# ── 方案 A：无脑塞 ──
def naive_all_in(items):
    """把所有条目 + 正文塞进一个 prompt，让模型摘要。返回 input_tokens。"""
    print("\n🅰️  方案 A：无脑塞（抓正文 → 全塞）")
    print("   正在抓取每条正文...")

    full_content = []
    for i, item in enumerate(items):
        print(f"   [{i+1}/{len(items)}] {item['title'][:40]}...")
        content = fetch_content(item["url"])
        full_content.append(f"### {item['title']}\nURL: {item['url']}\nPoints: {item['points']}\n\n{content}\n")

    big_prompt = "\n---\n".join(full_content)

    messages = [{"role": "user", "content": f"""以下是 Hacker News 上的 {len(items)} 篇文章，请阅读全部内容，生成一份 300 字以内的中文摘要，突出最值得关注的 3 个要点。

{big_prompt}
"""}]

    resp = complete(messages, max_tokens=500)
    print(f"   ✅ 完成")
    return resp.usage.input_tokens, resp.usage.output_tokens, text_of(resp)


# ── 方案 B：隔离+按需 ──
def isolated_on_demand(items):
    """先只给标题，让模型选 3 条，再单独抓那 3 条。返回总 input_tokens。"""
    print("\n🅱️  方案 B：隔离+按需（先给指针 → 选 3 条 → 再抓正文）")

    # STEP 1：只给标题+链接（轻量指针）
    pointer_list = "\n".join([f"{i+1}. [{item['title']}]({item['url']}) (points: {item['points']})"
                               for i, item in enumerate(items)])

    messages_step1 = [{"role": "user", "content": f"""以下是 Hacker News 上的 {len(items)} 条新闻标题。请从中选出最值得深入阅读的 3 条（考虑技术价值和热度），只返回它们的编号，用逗号分隔，如 "1,5,7"。

{pointer_list}
"""}]

    print("   STEP 1: 只给标题，让模型选 3 条...")
    resp1 = complete(messages_step1, max_tokens=50)
    selected_str = text_of(resp1)
    print(f"   模型选了: {selected_str}")

    # 解析选中的编号
    try:
        selected_ids = [int(x.strip()) - 1 for x in selected_str.replace(" ", "").split(",") if x.strip().isdigit()]
        selected_ids = [i for i in selected_ids if 0 <= i < len(items)][:3]
    except:
        selected_ids = [0, 1, 2]  # fallback

    if not selected_ids:
        selected_ids = [0, 1, 2]

    # STEP 2：只抓选中的 3 条正文
    print(f"   STEP 2: 只抓选中的 {len(selected_ids)} 条正文...")
    selected_content = []
    for idx in selected_ids:
        item = items[idx]
        print(f"   抓取: {item['title'][:40]}...")
        content = fetch_content(item["url"])
        selected_content.append(f"### {item['title']}\n{content}\n")

    small_prompt = "\n---\n".join(selected_content)

    messages_step2 = [{"role": "user", "content": f"""以下是 3 篇精选文章，请生成一份 300 字以内的中文摘要，突出最值得关注的要点。

{small_prompt}
"""}]

    resp2 = complete(messages_step2, max_tokens=500)
    print(f"   ✅ 完成")

    total_input = resp1.usage.input_tokens + resp2.usage.input_tokens
    total_output = resp1.usage.output_tokens + resp2.usage.output_tokens
    return total_input, total_output, text_of(resp2)


# ── 主流程 ──
if __name__ == "__main__":
    print("=" * 60)
    print("第 2 幕实验：无脑塞 vs 隔离+按需")
    print("=" * 60)

    # 抓 HN 数据
    print("\n📥 正在抓取 Hacker News 前 10 条...")
    items = fetch_hn_items(10)
    print(f"   抓到 {len(items)} 条")

    # 方案 A
    input_a, output_a, summary_a = naive_all_in(items)

    # 方案 B
    input_b, output_b, summary_b = isolated_on_demand(items)

    # 对比结果
    print("\n" + "=" * 60)
    print("📊 对比结果")
    print("=" * 60)
    print(f"\n🅰️  无脑塞:     input_tokens = {input_a:,}")
    print(f"🅱️  隔离+按需:  input_tokens = {input_b:,}")
    print(f"\n💡 差距: 方案 A 是方案 B 的 {input_a / input_b:.1f} 倍")
    print(f"   节省: {input_a - input_b:,} tokens ({(1 - input_b/input_a)*100:.0f}%)")
