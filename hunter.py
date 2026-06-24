import os
import requests
import json

# 1. 安全读取 GitHub 环境变量
APIFY_TOKEN = os.getenv("APIFY_TOKEN")
FEISHU_WEBHOOK = os.getenv("FEISHU_WEBHOOK")

if not APIFY_TOKEN or not FEISHU_WEBHOOK:
    print("❌ 错误：请检查 GitHub Settings 中是否已正确配置 APIFY_TOKEN 和 FEISHU_WEBHOOK！")
    exit(1)

# 2. 过滤配置（要抓取的板块以及国内擅长且溢价高的关键词）
TARGET_SUBREDDITS = ["forhire", "Shopify", "SaaS", "dropshipping"]
KEYWORDS = ["shopify", "wordpress", "webflow", "scraping", "scraper", "automation", "webhook", "api"]

def send_feishu_notification(keyword, subreddit, title, url, snippet):
    """通过 Webhook 向飞书推送结构化的富文本消息"""
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": f"🚨 发现高价值订单！【匹配词：{keyword}】", # 触发飞书自定义关键词“订单”
                    "content": [
                        [
                            {"tag": "text", "text": "📌 来源板块: "},
                            {"tag": "text", "text": f"r/{subreddit}\n\n"}
                        ],
                        [
                            {"tag": "text", "text": "📝 帖子标题: "},
                            {"tag": "text", "text": f"{title}\n\n"}
                        ],
                        [
                            {"tag": "text", "text": "🔗 任务链接: "},
                            {"tag": "a", "text": "点击前往 Reddit 查看详情", "href": url},
                            {"tag": "text", "text": "\n\n"}
                        ],
                        [
                            {"tag": "text", "text": "📄 需求摘要:\n"},
                            {"tag": "text", "text": f"{snippet}..."}
                        ]
                    ]
                }
            }
        }
    }
    
    try:
        res = requests.post(FEISHU_WEBHOOK, json=payload, headers={"Content-Type": "application/json"})
        if res.status_code == 200:
            print(f"📱 成功推送订单到飞书: {title[:20]}")
        else:
            print(f"❌ 飞书推送失败，状态码: {res.status_code}")
    except Exception as e:
        print(f"❌ 飞书推送异常: {e}")

def main():
    print("🚀 正在通过 Apify 第三方管道抓取 Reddit 最新数据...")
    
    # 3. 构建 Apify 的输入参数 (调用行业经典的 solidcode/reddit-scraper 机器人)
    # 每次仅抓取最新发布的 20 个帖子，极速且节省你的免费额度
    actor_input = {
        "subreddits": TARGET_SUBREDDITS,
        "sort": "new",
        "maxItems": 20,
        "skipComments": True
    }
    
    # Apify 运行 Actor 的同步 API 接口
    apify_url = f"https://apify.com{APIFY_TOKEN}"
    
    try:
        response = requests.post(apify_url, json=actor_input, headers={"Content-Type": "application/json"})
        
        if response.status_code != 201 and response.status_code != 200:
            print(f"❌ 调用 Apify 失败，状态码: {response.status_code}, 请检查你的 APIFY_TOKEN 是否正确。")
            return
            
        items = response.json()
        print(f"✅ 成功抓取到 {len(items)} 条基础贴文，开始进行关键词检索...")
        
        for item in items:
            # 过滤掉非帖子类型的数据（部分机器人会返回评论）
            if item.get("recordType") != "post":
                continue
                
            title = item.get("title", "")
            text = item.get("text", "")
            subreddit = item.get("subreddit", "")
            url = item.get("url", "")
            
            title_lower = title.lower()
            text_lower = text.lower()
            
            # 如果是官方招聘板块 r/forhire，则必须包含招人标识 [Hiring]
            if subreddit.lower() == "forhire" and "[hiring]" not in title_lower:
                continue
                
            # 执行关键词矩阵匹配
            for keyword in KEYWORDS:
                if keyword in title_lower or keyword in text_lower:
                    snippet = text[:400].replace("\n", " ") # 清洗掉多余的换行符
                    send_feishu_notification(keyword, subreddit, title, url, snippet)
                    break
                    
    except Exception as e:
        print(f"❌ 运行过程中发生不可预知的异常: {e}")

if __name__ == "__main__":
    main()
