import os
import praw
import requests

# 1. 安全读取 GitHub 环境变量
try:
    reddit = praw.Reddit(
        client_id=os.environ["REDDIT_CLIENT_ID"],
        client_secret=os.environ["REDDIT_CLIENT_SECRET"],
        user_agent="script:order_hunter:v1.0 (by /u/your_username)"
    )
    # 读取飞书 Webhook 链接
    FEISHU_WEBHOOK = os.getenv("FEISHU_WEBHOOK", "")
except KeyError as e:
    print(f"❌ 环境变量配置错误，缺少: {e}")
    exit(1)

# 2. 监控配置
TARGET_SUBREDDITS = "forhire+Shopify+SaaS+dropshipping"
KEYWORDS = ["shopify", "wordpress", "webflow", "scraping", "scraper", "automation", "webhook", "api"]

def send_feishu_notification(keyword, title, url, snippet):
    """通过 Webhook 向飞书推送结构化的富文本消息"""
    if not FEISHU_WEBHOOK:
        print("⚠️ 未配置飞书 Webhook，跳过推送。")
        return

    # 飞书自定义机器人富文本（post）消息协议
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": f"🚨 发现高价值订单！【匹配词：{keyword}】", # 包含“订单”触发飞书关键词风控
                    "content": [
                        [
                            {"tag": "text", "text": "📌 来源板块: "},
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
        response = requests.post(FEISHU_WEBHOOK, json=payload, headers={"Content-Type": "application/json"})
        if response.status_code == 200:
            print("📱 飞书群消息推送成功！")
        else:
            print(f"❌ 飞书推送失败，状态码: {response.status_code}, 响应: {response.text}")
    except Exception as e:
        print(f"❌ 发送飞书通知时发生网络异常: {e}")

def main():
    print("🚀 开始检索最新帖子...")
    subreddit = reddit.subreddit(TARGET_SUBREDDITS)
    
    # 每次跑抓取最新 30 条
    for submission in subreddit.new(limit=30):
        title_lower = submission.title.lower()
        if "forhire" in submission.subreddit.display_name.lower() and "[hiring]" not in title_lower:
            continue
            
        text_lower = submission.selftext.lower()
        for keyword in KEYWORDS:
            if keyword in title_lower or keyword in text_lower:
                sub_name = f"r/{submission.subreddit.display_name}"
                post_url = f"https://www.reddit.com{submission.permalink}"
                text_snippet = submission.selftext[:400].replace("\n", " ") # 清洗换行符
                
                print(f"🎯 命中关键词: {keyword}")
                # 触发飞书推送
                send_feishu_notification(keyword, sub_name, post_url, text_snippet)
                break

if __name__ == "__main__":
    main()
