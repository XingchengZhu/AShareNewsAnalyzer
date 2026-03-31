import requests
import json
import time

def fetch_cninfo_announcements():
    """
    Fetches the latest announcements from Cninfo (巨潮资讯网)
    Focusing on main board and szse/sse notices.
    """
    url = "http://www.cninfo.com.cn/new/hisAnnouncement/query"
    
    # We query for the latest page
    data = {
        'pageNum': 1,
        'pageSize': 30,
        'column': 'szse',
        'tabName': 'fulltext',
        'plate': '',
        'searchkey': '',
        'secid': '',
        'category': '',
        'trade': '',
        'seDate': '',
        'sortName': 'pubdate',
        'sortType': 'desc',
        'isHLtitle': 'true'
    }
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'http://www.cninfo.com.cn/new/disclosure/stock?orgId=gssz0000001&stockCode=000001',
        'X-Requested-With': 'XMLHttpRequest'
    }
    
    try:
        response = requests.post(url, data=data, headers=headers, timeout=15)
        res_json = response.json()
        
        parsed_news = []
        if 'announcements' in res_json and res_json['announcements']:
            for item in res_json['announcements']:
                # The timestamp from cninfo is usually an epoch integer in ms
                pub_time_ms = item.get('announcementTime', time.time() * 1000)
                pub_time = int(pub_time_ms / 1000)
                
                title = item.get('announcementTitle', '')
                sec_name = item.get('secName', '')
                
                # Sometime title has html highlight
                title = title.replace('<em>', '').replace('</em>', '')
                
                # Combine sec_name with title if possible
                full_content = f"[{sec_name}] {title} (ID: {item.get('announcementId')})"
                
                parsed_news.append({
                    'source': 'Cninfo',
                    'publish_time': pub_time,
                    'title': f"[{sec_name}] {title[:30]}...",
                    'content': full_content,
                    'url': f"http://www.cninfo.com.cn/new/disclosure/detail?announcementId={item.get('announcementId')}"
                })
        return parsed_news
    except Exception as e:
        print(f"[Cninfo Scraper] Error fetching data: {e}")
        return []

if __name__ == "__main__":
    news = fetch_cninfo_announcements()
    for n in news[:3]:
        print(n)
