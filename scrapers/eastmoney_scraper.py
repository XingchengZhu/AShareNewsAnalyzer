import time
import akshare as ak
from datetime import datetime

def fetch_eastmoney_news():
    """
    Fetches the latest 7x24 live news from EastMoney using akshare.
    """
    try:
        # returns df: ['标题', '摘要', '发布时间', '链接']
        df = ak.stock_info_global_em()
        if df.empty:
            return []
            
        parsed_news = []
        for index, row in df.iterrows():
            title = str(row.get('标题', ''))
            content = str(row.get('摘要', ''))
            pub_time_str = str(row.get('发布时间', ''))
            url = str(row.get('链接', ''))
            
            try:
                pub_time = int(datetime.strptime(pub_time_str, '%Y-%m-%d %H:%M:%S').timestamp())
            except Exception:
                pub_time = int(time.time())

            if not content and not title:
                continue
            
            if not title:
                title = content[:50] + "..."

            parsed_news.append({
                'source': 'EastMoney',
                'publish_time': pub_time,
                'title': title,
                'content': content,
                'url': url
            })
                
        return parsed_news
    except Exception as e:
        print(f"[EastMoney Scraper] Error fetching data with akshare: {e}")
        return []

if __name__ == "__main__":
    news = fetch_eastmoney_news()
    for n in news[:3]:
        print(n)
