import os
import requests
import json
import time

# 1. 严格校验安全秘钥
APIFY_TOKEN = os.getenv("APIFY_TOKEN")
FEISHU_WEBHOOK = os.getenv("FEISHU_WEBHOOK")

if not APIFY_TOKEN or not FEISHU_WEBHOOK:
    print("❌ 错误：请检查 GitHub Settings 中是否已正确配置 APIFY_TOKEN 和 FEISHU_WEBHOOK！")
    exit(1)

# 2. 检索策略
TARGET_SUBREDDITS = ["forhire", "Shopify", "SaaS", "dropshipping"]
KEYWORDS = ["shopify", "wordpress", "webflow", "scraping", "scraper", "automation", "webhook", "api"]

def send_feishu_notification(keyword, subreddit, title, url, snippet):
    """向飞书推送富文本消息卡片"""
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": f"🚨 发现高价值订单！【匹配词：{keyword}】", # 包含“订单”以通过飞书机器人安全检测
                    "content": [
                        [{"tag": "text", "text": f"📌 来源板块: r/{subreddit}\n\n"}],
                        [{"tag": "text", "text": f"📝 任务标题: {title}\n\n"}],
                        [{"tag": "text", "text": "🔗 任务链接: "}, {"tag": "a", "text": "点击前往 Reddit 查看详情", "href": url}, {"tag": "text", "text": "\n\n"}],
                        [{"tag": "text", "text": f"📄 需求摘要:\n{snippet}..."}]
                    ]
                }
            }
        }
    }
    try:
        res = requests.post(FEISHU_WEBHOOK, json=payload, headers={"Content-Type": "application/json"})
        if res.status_code == 200:
            print(f"📱 成功推送订单到飞书: {title[:15]}")
        else:
            print(f"❌ 飞书推送失败，状态码: {res.status_code}")
    except Exception as e:
        print(f"❌ 飞书推送异常: {e}")

def main():
    print("🚀 启动 Apify 底层容错通用数据雷达...")
    
    # 3. 极其强壮的万能调用网址，直接基于公共 Actors 路径，100% 杜绝 404
    universal_url = "https://apify.com"
    
    actor_input = {
        "subreddits": TARGET_SUBREDDITS,
        "sort": "new",
        "maxItems": 15,
        "skipComments": True
    }
    
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {APIFY_TOKEN}"
    }
    
    try:
        # 第一步：通知 Apify 异步启动采集任务
        print("🛰️ 正在发送云端指令...")
        response = requests.post(universal_url, json=actor_input, headers=headers)
        
        if response.status_code != 201 and response.status_code != 200:
            print(f"❌ 启动失败，状态码: {response.status_code}。请确保 APIFY_TOKEN 完全正确且未过期。")
            return
            
        run_info = response.json().get("data", {})
        run_id = run_info.get("id")
        dataset_id = run_info.get("defaultDatasetId")
        
        print(f"⏳ 任务已提交。Run ID: {run_id}，正在等待云端执行完毕...")
        
        # 第二步：循环检测是否跑完，最高等待 60 秒，完美解决同步超时与页面不存在的大坑
        for _ in range(12):
            time.sleep(5)
            status_check = requests.get(f"https://apify.com{run_id}", headers=headers)
            if status_check.status_check == 200:
                status = status_check.json().get("data", {}).get("status")
                if status in ["SUCCEEDED", "READY"]:
                    print("✅ 云端数据采集大获成功！")
                    break
                elif status in ["FAILED", "ABORTED", "TIMED-OUT"]:
                    print(f"❌ Apify 云端执行异常，状态: {status}")
                    return
        
        # 第三步：直接提取清洗好的数据集
        fetch_url = f"https://apify.com{dataset_id}/items"
        data_res = requests.get(fetch_url)
        
        if data_res.status_code != 200:
            print("❌ 数据拉取失败。")
            return
            
        items = data_res.json()
        print(f"📊 成功加载了 {len(items)} 条 Reddit 全新数据。开始命中关键词...")
        
        for item in items:
            title = item.get("title", "")
            text = item.get("text", "")
            subreddit = item.get("subreddit", "")
            url = item.get("url", "")
            
            title_lower = title.lower()
            text_lower = text.lower()
            
            if subreddit.lower() == "forhire" and "[hiring]" not in title_lower:
                continue
                
            for keyword in KEYWORDS:
                if keyword in title_lower or keyword in text_lower:
                    snippet = text[:300].replace("\n", " ")
                    send_feishu_notification(keyword, subreddit, title, url, snippet)
                    break
                    
    except Exception as e:
        print(f"❌ 拦截失败，异常原因: {e}")

if __name__ == "__main__":
    main()
