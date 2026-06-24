import os
import requests
import json
import time

# 1. 严格读取并清洗秘钥
raw_token = os.getenv("APIFY_TOKEN", "")
FEISHU_WEBHOOK = os.getenv("FEISHU_WEBHOOK", "")

# 自动剔除可能不小心夹带的 http、域名或前后空格，只保留纯粹的密钥真身
APIFY_TOKEN = raw_token.replace("https://", "").replace("http://", "").replace("apify.com", "").strip()

if not APIFY_TOKEN or not FEISHU_WEBHOOK:
    print("❌ 错误：请检查 GitHub Settings 中是否已正确配置 APIFY_TOKEN 和 FEISHU_WEBHOOK！")
    exit(1)

# 2. 检索监控配置
TARGET_SUBREDDITS = ["forhire", "Shopify", "SaaS", "dropshipping"]
KEYWORDS = ["shopify", "wordpress", "webflow", "scraping", "scraper", "automation", "webhook", "api"]

def send_feishu_notification(keyword, subreddit, title, url, snippet):
    """向飞书群推送格式化的富文本消息卡片"""
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": f"🚨 发现高价值订单！【匹配词：{keyword}】",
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
    print("🚀 启动 Apify 终极容错标准雷达...")
    
    # 使用最牢固的独立字符串拼接，绝对不会再发生域名融合的惨剧
    base_url = "https://apify.com"
    start_url = base_url + "?token=" + APIFY_TOKEN
    
    actor_input = {
        "subreddits": TARGET_SUBREDDITS,
        "sort": "new",
        "maxItems": 15,
        "skipComments": True
    }
    
    try:
        # 第一步：通知 Apify 启动采集
        print("🛰️ 正在向云端发送任务激活指令...")
        response = requests.post(start_url, json=actor_input, headers={"Content-Type": "application/json"})
        
        # 【此处已完美修复】校验返回状态码是否合法
        if response.status_code not in:
            print(f"❌ 启动失败，状态码: {response.status_code}")
            print(f"📄 对方返回的原始信息: {response.text}")
            return
            
        run_info = response.json().get("data", {})
        run_id = run_info.get("id")
        dataset_id = run_info.get("defaultDatasetId")
        
        print(f"⏳ 任务已在云端排队。Run ID: {run_id}，开始进行动态状态轮询...")
        
        # 第二步：安全轮询执行状态
        for i in range(6):
            time.sleep(10) # 每次延长到10秒，减少请求次数
            check_url = "https://apify.com" + run_id + "?token=" + APIFY_TOKEN
            status_check = requests.get(check_url)
            
            if status_check.status_code == 200:
                status = status_check.json().get("data", {}).get("status")
                print(f"⏱️ 第 {i+1} 次检查，当前云端状态: {status}")
                if status in ["SUCCEEDED", "READY"]:
                    print("✅ Apify 机器人执行完毕，数据已备齐！")
                    break
                elif status in ["FAILED", "ABORTED", "TIMED-OUT"]:
                    print(f"❌ 云端任务执行失败，状态: {status}")
                    return
        
        # 第三步：拉取洗干净的数据集
        fetch_url = "https://apify.com" + dataset_id + "/items?token=" + APIFY_TOKEN
        data_res = requests.get(fetch_url)
        
        if data_res.status_code != 200:
            print(f"❌ 数据拉取失败，状态码: {data_res.status_code}")
            return
            
        items = data_res.json()
        print(f"📊 成功加载了 {len(items)} 条贴文，开始过滤国内高附加值关键词...")
        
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
        print(f"❌ 运行异常，原因: {e}")

if __name__ == "__main__":
    main()
