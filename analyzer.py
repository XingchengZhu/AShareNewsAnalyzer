import ollama
import json
import config

MODEL_NAME = config.OLLAMA_MODEL

SYSTEM_PROMPT = """
你是一个资深的A股投资研究员。请快速阅读以下新闻或公告内容，并严格按照 JSON 格式返回分析结果。
判断该新闻对涉及的A股上市公司、特定行业或整个A股大盘是 '利好(Bullish)'、'利空(Bearish)'、'中性(Neutral)' 还是 '无实质影响(None)'。

返回格式必须为有效的 JSON 对象：
{
  "sentiment": "利好" / "利空" / "中性" / "无实质影响",
  "reason": "一句话解释理由(不超过30字)",
  "related_stocks": ["涉及的公司简称或代码", "或者行业名称"]
}
注意：如果新闻只是一般性的宏观信息或无关资讯，请将 sentiment 标为 "无实质影响"。如果不确定，标为 "中性"。
只输出JSON格式文本。不要输出其他任何解释性文字。
"""

def analyze_sentiment_ollama(content):
    """
    Sends the content to Ollama API for sentiment analysis
    """
    try:
        response = ollama.chat(model=MODEL_NAME, messages=[
            {
                'role': 'system',
                'content': SYSTEM_PROMPT
            },
            {
                'role': 'user',
                'content': f"资讯内容：\n{content}"
            }
        ])
        
        reply_content = response['message']['content'].strip()
        
        # Sometimes the model wraps json in ```json ... ```
        if reply_content.startswith("```json"):
            reply_content = reply_content.replace("```json", "").replace("```", "").strip()
        elif reply_content.startswith("```"):
            reply_content = reply_content.replace("```", "").strip()
            
        try:
            result = json.loads(reply_content)
            sentiment = result.get('sentiment', '中性')
            reason = result.get('reason', '')
            stocks = result.get('related_stocks', [])
            return sentiment, reason, ", ".join(stocks)
        except json.JSONDecodeError:
            # Fallback if model doesn't return pure JSON somehow
            print(f"[Analyzer] Failed to parse JSON: {reply_content}")
            return "解析失败", reply_content[:30], ""
            
    except Exception as e:
        print(f"[Analyzer] Error communicating with Ollama: {e}")
        return "错误", "模型服务异常", ""

if __name__ == "__main__":
    test_content = "【比亚迪：3月新能源汽车销量30.2万辆 同比增长46%】比亚迪公告，3月新能源汽车销量302,459辆，同比增长46.06%。本年累计销量626,263辆，同比增长13.44%。"
    print("Testing prompt generation...")
    print(analyze_sentiment_ollama(test_content))
