import streamlit as st
import pandas as pd
import plotly.express as px
import os
from datetime import datetime
import koreanize_matplotlib

# 페이지 설정
st.set_page_config(page_title="2026 선글라스 시장 통합 분석 대시보드", layout="wide")

# 스타일 설정
st.markdown("""
<style>
    .main { background-color: #f8f9fa; }
    .stMetric { background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
</style>
""", unsafe_allow_html=True)

# 데이터 디렉토리 설정 (GitHub 배포 시 상대 경로 준수)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

@st.cache_data
def get_available_keywords():
    """데이터 폴더에서 가용 키워드 리스트 추출"""
    keywords = set()
    if not os.path.exists(DATA_DIR):
        return []
    for f in os.listdir(DATA_DIR):
        if f.endswith('.csv'):
            parts = f.split('_')
            keywords.add(parts[0])
    return sorted(list(keywords))

@st.cache_data
def load_data(keyword):
    """키워드별 데이터 로드"""
    data = {
        "trend": pd.DataFrame(),
        "shopping": pd.DataFrame(),
        "blog": pd.DataFrame(),
        "news": pd.DataFrame()
    }
    
    if not os.path.exists(DATA_DIR):
        return data

    for f in os.listdir(DATA_DIR):
        if not f.startswith(keyword) or not f.endswith('.csv'):
            continue
            
        file_path = os.path.join(DATA_DIR, f)
        df = pd.read_csv(file_path)
        
        if "쇼핑트랜드" in f:
            data["trend"] = df
        elif "네이버쇼핑" in f:
            data["shopping"] = df
        elif "블로그" in f:
            data["blog"] = df
        elif "뉴스" in f:
            data["news"] = df
            
    return data

# 사이드바
st.sidebar.title("🔍 Market Intelligence")
all_keywords = get_available_keywords()
selected_keywords = st.sidebar.multiselect("분석 키워드 선택", all_keywords, default=all_keywords[:3] if all_keywords else [])

st.title("🕶️ 2026 선글라스 시장 통합 분석 대시보드")
st.info("네이버 쇼핑 트렌드 및 검색 데이터를 기반으로 한 실시간 시장 분석 리포트입니다.")

if not selected_keywords:
    st.warning("분석할 키워드를 왼쪽 사이드바에서 선택해주세요.")
else:
    # 데이터 통합 로드
    combined_data = {"trend": [], "shopping": [], "blog": [], "news": []}
    for kw in selected_keywords:
        kw_data = load_data(kw)
        for key in combined_data:
            if not kw_data[key].empty:
                kw_data[key]['query'] = kw
                combined_data[key].append(kw_data[key])
    
    # 탭 구성
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📉 Trend Comparison", 
        "💰 Price Analysis", 
        "📊 Competition & Brand", 
        "📰 Public Opinion", 
        "🗂️ Raw Data Explorer"
    ])

    # --- TAB 1: Trend Comparison ---
    with tab1:
        st.header("📈 검색량 트렌드 시각화")
        if combined_data["trend"]:
            df_trend = pd.concat(combined_data["trend"])
            df_trend['period'] = pd.to_datetime(df_trend['period'])
            
            fig_trend = px.line(df_trend, x='period', y='ratio', color='query',
                                title="키워드별 검색 트렌드 비교 (상대 지수)",
                                labels={'ratio': '검색 비율', 'period': '날짜'})
            st.plotly_chart(fig_trend, use_container_width=True)
            
            # 요약 통계
            st.subheader("📊 트렌드 요약 통계")
            summary = df_trend.groupby('query')['ratio'].agg(['mean', 'max', 'min', 'std']).reset_index()
            st.dataframe(summary.style.highlight_max(axis=0))
        else:
            st.write("트렌드 데이터가 없습니다.")

    # --- TAB 2: Price Analysis ---
    with tab2:
        st.header("💰 가격 세그먼트 및 분포 분석")
        if combined_data["shopping"]:
            df_shop = pd.concat(combined_data["shopping"])
            df_shop = df_shop.dropna(subset=['lprice'])
            
            col1, col2 = st.columns(2)
            with col1:
                fig_box = px.box(df_shop, x='query', y='lprice', color='query',
                                 title="키워드별 가격 분포 (Box Plot)",
                                 labels={'lprice': '가격 (원)', 'query': '키워드'})
                st.plotly_chart(fig_box, use_container_width=True)
            
            with col2:
                # 가격대 분류
                def price_segment(price):
                    if price < 50000: return "저가 (~5만)"
                    elif price < 150000: return "중가 (~15만)"
                    else: return "고가 (15만~)"
                
                df_shop['segment'] = df_shop['lprice'].apply(price_segment)
                fig_pie = px.pie(df_shop, names='segment', title="시장 가격대별 상품 비중",
                                 hole=0.4, color_discrete_sequence=px.colors.qualitative.Pastel)
                st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.write("쇼핑 상품 데이터가 없습니다.")

    # --- TAB 3: Competition & Brand ---
    with tab3:
        st.header("📊 브랜드 점유율 및 경쟁 구도")
        if combined_data["shopping"]:
            df_shop = pd.concat(combined_data["shopping"])
            
            brand_counts = df_shop.groupby(['query', 'brand']).size().reset_index(name='count')
            brand_counts = brand_counts.sort_values(['query', 'count'], ascending=[True, False])
            
            fig_brand = px.bar(brand_counts.groupby('query').head(10), 
                               x='brand', y='count', color='query', barmode='group',
                               title="키워드별 상위 10개 브랜드 점유율",
                               labels={'count': '상품 수', 'brand': '브랜드'})
            st.plotly_chart(fig_brand, use_container_width=True)
            
            # 브랜드 포지셔닝 (평균가 vs 상품수)
            brand_stats = df_shop.groupby('brand')['lprice'].agg(['mean', 'count']).dropna().reset_index()
            brand_stats = brand_stats[brand_stats['count'] > 1]
            if not brand_stats.empty:
                fig_scatter = px.scatter(brand_stats, x='mean', y='count', text='brand',
                                         title="브랜드 포지셔닝 (평균 가격 vs 상품 수)",
                                         labels={'mean': '평균 가격 (원)', 'count': '상품 수/인지도'})
                st.plotly_chart(fig_scatter, use_container_width=True)
        else:
            st.write("브랜드 분석 데이터가 없습니다.")

    # --- TAB 4: Public Opinion ---
    with tab4:
        st.header("📰 미디어 노출 및 여론 분석")
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📝 최근 블로그 버즈")
            if combined_data["blog"]:
                df_blog = pd.concat(combined_data["blog"])
                st.dataframe(df_blog[['query', 'title', 'postdate']].head(15), use_container_width=True)
            else: st.write("블로그 데이터가 없습니다.")
            
        with col2:
            st.subheader("🗞️ 최신 관련 뉴스")
            if combined_data["news"]:
                df_news = pd.concat(combined_data["news"])
                st.dataframe(df_news[['query', 'title', 'pubDate']].head(15), use_container_width=True)
            else: st.write("뉴스 데이터가 없습니다.")

    # --- TAB 5: Raw Data Explorer ---
    with tab5:
        st.header("🗂️ 원본 데이터 조회")
        data_type = st.selectbox("데이터 타입 선택", ["Shopping", "Trend", "Blog", "News"])
        
        target_key = data_type.lower()
        if combined_data[target_key]:
            df_raw = pd.concat(combined_data[target_key])
            st.write(f"총 {len(df_raw)} 건의 데이터가 검색되었습니다.")
            st.dataframe(df_raw, use_container_width=True)
            
            csv = df_raw.to_csv(index=False).encode('utf-8-sig')
            st.download_button("데이터 다운로드 (CSV)", data=csv, file_name=f"{data_type}_raw_data.csv", mime='text/csv')
        else:
            st.write("조회할 데이터가 없습니다.")

st.sidebar.markdown("---")
st.sidebar.caption("© 2026 Blue Elephant Market Intelligence Unit")
