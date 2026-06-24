import os
import requests
import json
import time

# 1. 安全读取加密秘钥
APIFY_TOKEN = os.getenv("APIFY_TOKEN")
FEISHU_WEBHOOK = os.getenv("FEISHU_WEBHOOK")

if not APIFY_TOKEN or not FEISHU_WEBHOOK:
    print("❌ 错误：请检查 GitHub Settings 中是否已正确配置 APIFY_TOKEN 和 FEISHU_WEBHOOK！")
    exit(1)

# 2. 检索监控配置
TARGET_SUBREDDITS = ["forhire", "Shopify", "SaaS", "dropshipping"]
KEYWORDS = ["shopify", "wordpress", "webflow", "scraping", "scraper", "automation", "webhook", "api"]

def send_feishu_notification(keyword, subreddit, title, url, snippet):
    """向飞书群推送格式化的富文本消息"""
    payload = {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": f"🚨 发现高价值订单！【匹配词：{keyword}】", # 触发飞书自定义关键词限制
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
    print("🚀 启动 Apify 官方标准 URL 传参数据雷达...")
    
    # 3. 将 Token 强行挂在 URL 后面，这是 Apify 官方 100% 认可的万能通路
    start_url = f"https://apify.com{APIFY_TOKEN}"
    
    actor_input = {
        "subreddits": TARGET_SUBREDDITS,
        "sort": "new",
        "maxItems": 15,
        "skipComments": True
    }
    
    try:
        # 第一步：通知 Apify 启动采集
        print("http 正在向云端发送异步指令...")
        response = requests.post(start_url, json=actor_input, headers={"Content-Type": "application/json"})
        
        # 如果不是 200 或 201，直接把原文字符打出来，不强行解析 JSON
        if response.status_code not in [200, 201]:
            print(f"❌ 启动失败，状态码: {response.status_code}")
            print(f"📄 对方返回的原始报错信息: {response.text}")
            return
            
        try:
            run_info = response.json().get("data", {})
        except Exception:
            print(f"❌ 解析返回数据失败！对方返回的内容其实是: {response.text}")
            return
            
        run_id = run_info.get("id")
        dataset_id = run_info.get("defaultDatasetId")
        
        print(f"⏳ 任务已在云端排队。Run ID: {run_id}，正在进行动态状态轮询...")
        
        # 第二步：安全轮询执行状态 (修复了上一版 status_check 的手误 Bug)
        for i in range(12):
            time.sleep(5)
            check_url = f"https://apify.com{run_id}?token={APIFY_TOKEN}"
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
        fetch_url = f"https://apify.com{dataset_id}/items?token={APIFY_TOKEN}"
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
            
            # r/forhire 板块强制过滤 [Hiring] 招人标签
            if subreddit.lower() == "forhire" and "[hiring]" not in title_lower:
                continue
                
            for keyword in KEYWORDS:
                if keyword in title_lower or keyword in text_lower:
                    snippet = text[:300].replace("\n", " ")
                    send_feishu_notification(keyword, subreddit, title, url, snippet)
                    break
                    
    except Exception as e:
        print(f"❌ 运行异常，拦截原因: {e}")

if __name__ == "__main__":
    main()
