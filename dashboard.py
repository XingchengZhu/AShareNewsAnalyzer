import streamlit as st
import pandas as pd
import database
import config
from datetime import datetime
import altair as alt
from streamlit_autorefresh import st_autorefresh

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="A股全天候实时监控终端", 
    page_icon="📈", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS ---
st.markdown("""
<style>
    .reportview-container {
        background: #f0f2f6;
    }
    .metric-card {
        background-color: #ffffff;
        border-radius: 8px;
        padding: 15px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    .metric-value {
        font-size: 24px;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 14px;
        color: #7f8c8d;
    }
    div[data-testid="stMetricValue"] {
        font-size: 28px;
    }
</style>
""", unsafe_allow_html=True)

# Ensure DB is initialized
database.init_db()

# --- HEADER ---
st.title("📈 A股全天候实时资讯监控终端")
st.markdown("经由本地 **Ollama (Qwen3.5:9b)** 强力驱动，毫秒级捕捉全网情绪异动。")
st.divider()

# --- SIDEBAR CONTROL ---
with st.sidebar:
    st.header("⚙️ 终端控制台")
    auto_refresh = st.checkbox("🔄 开启实时刷新 (10秒)", value=True)
    
    st.markdown("### 📊 数据筛选器")
    
    # We will get unique sources and sentiments later to populate these
    status_filter = st.selectbox("AI 处理状态", ["全部", "已处理", "等待中"])
    
    st.markdown("---")
    st.caption("系统状态: 🟢 运行中")
    st.caption("AI引擎: Ollama Qwen3.5:9B (本地)")
    if auto_refresh:
        st_autorefresh(interval=10 * 1000, key="data_refresh")
        st.caption(f"上次刷新: {datetime.now().strftime('%H:%M:%S')}")


# --- DATA LOADING & STATS ---
stats = database.get_stats()

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(label="全网拦截总资讯", value=stats.get('total', 0), delta=f"+{stats.get('last_hour', 0)} (近1小时)")
with col2:
    st.metric(label="AI 已深度分析", value=stats.get('ai_processed', 0))
with col3:
    st.metric(label="AI 队列等待中", value=stats.get('ai_pending', 0), delta_color="inverse")
with col4:
    # Just a placeholder for positive sentiment count
    good_news = stats.get('by_sentiment', {}).get('利好', 0)
    st.metric(label="累计发现利好", value=good_news)

st.write("") # Spacer

# --- CHARTS ---
if stats.get('ai_processed', 0) > 0:
    row1_col1, row1_col2 = st.columns([1, 2])
    
    with row1_col1:
        st.subheader("🤖 AI 情绪大盘")
        sentiment_data = stats.get('by_sentiment', {})
        if sentiment_data:
            # Prepare data for Altair
            df_sent = pd.DataFrame(list(sentiment_data.items()), columns=['情绪', '数量'])
            # Chart colors mapping
            color_scale = alt.Scale(
                domain=['利好', '利空', '中性', '无实质影响'],
                range=['#ff4b4b', '#09ab3b', '#fccc2e', '#95a5a6']
            )
            
            chart = alt.Chart(df_sent).mark_arc(innerRadius=40).encode(
                theta=alt.Theta(field="数量", type="quantitative"),
                color=alt.Color(field="情绪", type="nominal", scale=color_scale),
                tooltip=['情绪', '数量']
            ).properties(height=250)
            
            st.altair_chart(chart, use_container_width=True)
            
    with row1_col2:
        st.subheader("📡 信源雷达监测")
        source_data = stats.get('by_source', {})
        if source_data:
            df_source = pd.DataFrame(list(source_data.items()), columns=['媒体来源', '拦截数量'])
            chart2 = alt.Chart(df_source).mark_bar().encode(
                x=alt.X('媒体来源:N', axis=alt.Axis(labelAngle=0)),
                y=alt.Y('拦截数量:Q'),
                color=alt.Color('媒体来源:N', legend=None),
                tooltip=['媒体来源', '拦截数量']
            ).properties(height=250)
            st.altair_chart(chart2, use_container_width=True)

st.divider()

# --- MAIN DATA TABLE ---
st.subheader("📰 实时资讯滚动播报")

# Fetch recent data
raw_data = database.get_latest_news(limit=300)

if raw_data:
    df = pd.DataFrame(raw_data)
    
    # Pre-process Time
    df['Time'] = df['publish_time'].apply(
        lambda x: datetime.fromtimestamp(x).strftime('%Y-%m-%d %H:%M:%S') if pd.notnull(x) else ""
    )
    
    # Apply filtering
    if status_filter == "已处理":
        df = df[df['ai_sentiment'].notnull()]
    elif status_filter == "等待中":
        df = df[df['ai_sentiment'].isnull()]
        
    # Extra filters in main area
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        sources = ['全部'] + list(df['source'].unique())
        source_filter = st.selectbox("过滤来源", sources)
    with col_f2:
        # Handling NaN sentiments before calling unique
        sent_choices = df['ai_sentiment'].fillna("未分析").unique()
        sentiments = ['全部'] + list(sent_choices)
        sentiment_filter = st.selectbox("情绪筛选", sentiments)
        
    if source_filter != '全部':
        df = df[df['source'] == source_filter]
        
    if sentiment_filter != '全部':
        if sentiment_filter == "未分析":
            df = df[df['ai_sentiment'].isnull()]
        else:
            df = df[df['ai_sentiment'] == sentiment_filter]

    # Display configuration
    display_df = df[['Time', 'source', 'title', 'ai_sentiment', 'ai_reason', 'related_stocks', 'url']].copy()
    display_df.columns = ['发生时间', '信源', '核心摘要', 'AI 研判', '研判依据', '异动标的', '信源链接']
    display_df = display_df.fillna("⏳ 等待中...")
    
    # Color logic mapping for dataframe
    def color_sentiment(val):
        color = ''
        if isinstance(val, str):
            if '利好' in val: color = 'color: #ff4b4b; font-weight: bold; background-color: rgba(255, 75, 75, 0.1);'
            elif '利空' in val: color = 'color: #09ab3b; font-weight: bold; background-color: rgba(9, 171, 59, 0.1);'
            elif '中性' in val: color = 'color: #fccc2e;'
        return color

    st.dataframe(
        display_df.style.map(color_sentiment, subset=['AI 研判']), 
        use_container_width=True,
        hide_index=True,
        height=600,
        column_config={
            "信源链接": st.column_config.LinkColumn("信源链接", display_text="阅读原文"),
            "发生时间": st.column_config.TextColumn("发生时间", width="medium"),
            "核心摘要": st.column_config.TextColumn("核心摘要", width="large"),
        }
    )
else:
    st.info("🕒 当前数据库为空。请确认 `main.py` 采集器正在后台运行。")

# --- AUTO REFRESH LOGIC ---
# Already handled by st_autorefresh in sidebar
