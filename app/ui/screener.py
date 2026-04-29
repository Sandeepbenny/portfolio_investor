# app/ui/screener.py
import yfinance as yf
import pandas as pd
import streamlit as st

@st.cache_data(ttl=300) # Cache for 5 minutes so it doesn't freeze the app
def run_market_screener():
    """Scans a list of popular stocks to find Top Gainers and stocks near 52-week highs."""
    
    # You can expand this list to include Nifty 50 or S&P 500 tickers
    universe = [
        "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS", 
        "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", "ASIANPAINT.NS", "HINDUNILVR.NS"
    ]
    
    screener_data = []
    
    for ticker in universe:
        try:
            stock = yf.Ticker(ticker)
            info = stock.info
            
            latest_price = info.get("currentPrice", info.get("regularMarketPrice"))
            prev_close = info.get("previousClose")
            
            if latest_price and prev_close:
                change_pct = ((latest_price - prev_close) / prev_close) * 100
                high_52w = info.get("fiftyTwoWeekHigh")
                
                # Check if it is within 2% of its 52 week high
                near_high = False
                if high_52w:
                    dist_to_high = ((high_52w - latest_price) / latest_price) * 100
                    if dist_to_high <= 2.0:
                        near_high = True

                screener_data.append({
                    "Ticker": ticker,
                    "Name": info.get("shortName", ticker),
                    "Price": round(latest_price, 2),
                    "% Change": round(change_pct, 2),
                    "Volume": info.get("volume", 0),
                    "52W High": high_52w,
                    "Near 52W High?": "Yes 🚀" if near_high else "No"
                })
        except Exception:
            pass
            
    return pd.DataFrame(screener_data)

def render_screener_tab():
    st.subheader("🔍 Live Market Screener")
    st.info("Scanning the market universe for opportunities...")
    
    with st.spinner("Running screener..."):
        df = run_market_screener()
        
    if not df.empty:
        # Top Gainers
        st.markdown("### 🔥 Top Gainers Today")
        top_gainers = df.sort_values(by="% Change", ascending=False).head(3)
        st.dataframe(top_gainers, use_container_width=True, hide_index=True)
        
        # 52 Week Highs
        st.markdown("### 🚀 Stocks Near 52-Week High")
        highs_df = df[df["Near 52W High?"] == "Yes 🚀"]
        if not highs_df.empty:
            st.dataframe(highs_df, use_container_width=True, hide_index=True)
        else:
            st.write("No stocks in the universe are currently within 2% of their 52-week high.")
            
        # Full Universe Data
        with st.expander("View Full Screener Data"):
            st.dataframe(df, use_container_width=True, hide_index=True)