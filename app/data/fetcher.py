# app/data/fetcher.py

import yfinance as yf
import streamlit as st

@st.cache_data(ttl=30) # Increased TTL slightly because we are fetching much more data
def get_stock_data_cached(tickers):
    return get_stock_data(tickers)

def get_stock_data(tickers):
    data = {}

    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            # Fetching 1 year of data for better candlestick charts and to calculate 50-day SMAs
            hist = stock.history(period="1y", interval="1d")

            if not hist.empty:
                # --- Native TA-Lib Equivalent Calculations ---
                
                # Simple Moving Averages
                hist['SMA_20'] = hist['Close'].rolling(window=20).mean()
                hist['SMA_50'] = hist['Close'].rolling(window=50).mean()
                
                # MAE (Moving Average Envelopes) - 5% above/below 20 SMA
                hist['MAE_Upper'] = hist['SMA_20'] * 1.05
                hist['MAE_Lower'] = hist['SMA_20'] * 0.95
                
                # RSI (Relative Strength Index 14-day)
                delta = hist['Close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                hist['RSI_14'] = 100 - (100 / (1 + rs))

                latest = hist["Close"].iloc[-1]
                high = hist["High"].max()
                low = hist["Low"].min()
                volume = int(hist["Volume"].iloc[-1]) # Today's volume

                info = stock.info
                prev_close = info.get("previousClose", latest)

                change = round(latest - prev_close, 2)
                change_pct = round((change / prev_close) * 100, 2)
                
                # Extended Fundamentals for Pro Dashboard & Future AI
                data[ticker] = {
                    "price": round(latest, 2),
                    "change": change,
                    "change_pct": change_pct,
                    "high": round(high, 2),
                    "low": round(low, 2),
                    "volume": volume,
                    "name": info.get("longName", info.get("shortName", ticker)),
                    "sector": info.get("sector", "N/A"),
                    "industry": info.get("industry", "N/A"),
                    "52w_high": info.get("fiftyTwoWeekHigh", None),
                    "52w_low": info.get("fiftyTwoWeekLow", None),
                    "market_cap": info.get("marketCap", None),
                    "pe_ratio": info.get("trailingPE", "N/A"),
                    "eps": info.get("trailingEps", "N/A"),
                    "beta": info.get("beta", "N/A"), # Volatility measure against market
                    "dividend_yield": info.get("dividendYield", "N/A"),
                    "history": hist, # Passing the whole dataframe for advanced plotting
                    "news": stock.news[:3] # Top 3 recent news articles
                }
            else:
                data[ticker] = None

        except Exception as e:
            print(f"Error fetching {ticker}: {e}")
            data[ticker] = None

    return data