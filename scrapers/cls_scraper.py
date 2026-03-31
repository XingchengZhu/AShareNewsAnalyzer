import time
import akshare as ak
from datetime import datetime
import pandas as pd

def fetch_cls_news():
    """
    Fetches the latest telegraph news from CLS using akshare for robustness.
    """
    try:
        # returns df: ['标题', '内容', '发布日期', '发布时间']
        df = ak.stock_info_global_cls()
        if df.empty:
            return []
            
        parsed_news = []
        for index, row in df.iterrows():
            title = str(row.get('标题', ''))
            content = str(row.get('内容', ''))
            date_str = str(row.get('发布日期', ''))
            time_str = str(row.get('发布时间', ''))
            
            # Combine to datetime
            try:
                datetime_str = f"{date_str} {time_str}"
                pub_time = int(datetime.strptime(datetime_str, '%Y-%m-%d %H:%M:%S').timestamp())
            except Exception:
                pub_time = int(time.time())

            if not content:
                content = title
                
            if content:
                parsed_news.append({
                    'source': 'CLS',
                    'publish_time': pub_time,
                    'title': title[:50] + "..." if title else content[:50] + "...",
                    'content': content,
                    'url': ''
                })
        return parsed_news
    except Exception as e:
        print(f"[CLS Scraper] Error fetching data with akshare: {e}")
        return []

if __name__ == "__main__":
    news = fetch_cls_news()
    for n in news[:3]:
        print(n)
