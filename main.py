import time
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.events import EVENT_JOB_ERROR
import database
import config
from scrapers import cls_scraper, eastmoney_scraper, cninfo_scraper
from analyzer import analyze_sentiment_ollama

# 配置日志 (Robustness)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE, encoding='utf-8'),
        logging.StreamHandler()
    ]
)

def fetch_and_store_cls():
    try:
        news = cls_scraper.fetch_cls_news()
        count = database.insert_news(news)
        if count > 0:
            logging.info(f"[Main] 财联社 (CLS): 抓取 {len(news)} 条, 新增 {count} 条")
    except Exception as e:
        logging.error(f"[Main] 财联社拉取失败: {e}")

def fetch_and_store_eastmoney():
    try:
        news = eastmoney_scraper.fetch_eastmoney_news()
        count = database.insert_news(news)
        if count > 0:
            logging.info(f"[Main] 东方财富 (EM): 抓取 {len(news)} 条, 新增 {count} 条")
    except Exception as e:
        logging.error(f"[Main] 东方财富拉取失败: {e}")

def fetch_and_store_cninfo():
    try:
        news = cninfo_scraper.fetch_cninfo_announcements()
        count = database.insert_news(news)
        if count > 0:
            logging.info(f"[Main] 巨潮资讯 (Cninfo): 抓取 {len(news)} 条, 新增 {count} 条")
    except Exception as e:
        logging.error(f"[Main] 巨潮拉取失败: {e}")

def process_ai_queue():
    """
    Fixed AI queue processing.
    Now follows a single batch per run to avoid scheduler instance overlap warnings.
    """
    try:
        items = database.get_unprocessed_news(limit=config.AI_BATCH_SIZE)
        if not items:
            return
            
        logging.info(f"[AI] 开始分析队列: {len(items)} 条待查...")
        for item in items:
            # Simple cleaning for common scraping noise
            text = (item['content'] or item['title']).strip()
            
            # 使用 Ollama
            sentiment, reason, stocks = analyze_sentiment_ollama(text)
            
            # 写库
            database.update_news_ai_result(item['id'], sentiment, reason, stocks)
            logging.info(f"[AI] 已评估 ID {item['id']} -> {sentiment} ({reason})")
    except Exception as e:
        logging.error(f"[AI] 分析队列遇到异常: {e}")

def job_error_listener(event):
    logging.error(f"调度任务异常崩溃: 内部错误 {event.exception}")

def start_scheduler():
    logging.info("初始化本地 SQLite 数据库...")
    database.init_db()
    
    # Configure scheduler with coalesce=True to handle stalls gracefully
    scheduler = BackgroundScheduler()
    scheduler.add_listener(job_error_listener, EVENT_JOB_ERROR)
    
    # Use intervals from .env
    scheduler.add_job(fetch_and_store_cls, 'interval', seconds=config.FETCH_INTERVAL_CLS, max_instances=1)
    scheduler.add_job(fetch_and_store_eastmoney, 'interval', seconds=config.FETCH_INTERVAL_EM, max_instances=1)
    scheduler.add_job(fetch_and_store_cninfo, 'interval', seconds=config.FETCH_INTERVAL_CNINFO, max_instances=1)
    
    # AI 队列 - Using longer interval and smaller batch to avoid resource starvation
    scheduler.add_job(process_ai_queue, 'interval', seconds=config.AI_PROCESS_INTERVAL, max_instances=1)
    
    scheduler.start()
    logging.info("==============================================")
    logging.info(" 监控系统启动成功 - (按 Ctrl+C 可退出)")
    logging.info("==============================================")
    
    # Initial manual trigger
    fetch_and_store_cls()
    fetch_and_store_eastmoney()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logging.info("系统正在安全关闭...")
        scheduler.shutdown()

if __name__ == '__main__':
    start_scheduler()
