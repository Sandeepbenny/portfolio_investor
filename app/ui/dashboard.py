import streamlit as st
import plotly.graph_objects as go
from datetime import datetime, timezone, timedelta
import pandas as pd

# Internal module imports
from analysis.pipeline import StrategyPipeline
from analysis.strategies import SMACrossoverStrategy, RSIReversalStrategy, MAEBounceStrategy
from trading.broker import SimulatedBroker
from ui.screener import render_screener_tab

def format_large_number(num):
    if num is None or not isinstance(num, (int, float)): return "N/A"
    if num >= 1e12: return f"₹{num/1e12:.2f}T"
    if num >= 1e9: return f"₹{num/1e9:.2f}B"
    if num >= 1e6: return f"₹{num/1e6:.2f}M"
    return f"₹{num:,.0f}"

def get_market_status():
    """Calculates if the Indian Market is currently Open/Closed based on IST."""
    ist = timezone(timedelta(hours=5, minutes=30))
    now_ist = datetime.now(ist)
    
    if now_ist.weekday() >= 5:
        return "🔴 Market Closed (Weekend)"
        
    market_open = now_ist.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now_ist.replace(hour=15, minute=30, second=0, microsecond=0)
    
    if market_open <= now_ist <= market_close:
        return "🟢 Market Open"
    return "🔴 Market Closed"

def render_dashboard(stock_data):
    st.title("Terminal Overview")
    
    # Render Market Status in Sidebar
    status = get_market_status()
    st.sidebar.markdown("---")
    st.sidebar.subheader("🏛️ Market Status (IST)")
    if "Open" in status:
        st.sidebar.success(status)
    else:
        st.sidebar.error(status)
    
    valid_stocks = {k: v for k, v in stock_data.items() if v is not None}
    
    if not valid_stocks:
        st.warning("No valid stock data found. Please add valid tickers.")
        return

    # --- TOP METRICS BANNER ---
    top_gainer = max(valid_stocks.values(), key=lambda x: x['change_pct'])
    top_loser = min(valid_stocks.values(), key=lambda x: x['change_pct'])
    
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Tracked", len(valid_stocks))
    m2.metric("Market Sentiment", "Bullish" if top_gainer['change_pct'] + top_loser['change_pct'] > 0 else "Bearish")
    m3.metric(f"🔥 Top Gainer ({top_gainer['name'][:10]})", f"₹{top_gainer['price']}", f"+{top_gainer['change_pct']}%")
    m4.metric(f"🔻 Top Loser ({top_loser['name'][:10]})", f"₹{top_loser['price']}", f"{top_loser['change_pct']}%")
    
    st.markdown("---")

    # --- TABBED INTERFACE ---
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Watchlist Overview", 
        "🔬 Deep Dive Analysis", 
        "📰 News & Signals", 
        "💼 My Portfolio",
        "⚙️ Algo Engine & Journal",
        "🔍 Market Screener"
    ])

    # TAB 1: WATCHLIST OVERVIEW
    with tab1:
        cols = st.columns(3)
        for i, (ticker, info) in enumerate(valid_stocks.items()):
            with cols[i % 3]:
                with st.container(border=True):
                    delta_color = "normal" if info['change'] >= 0 else "inverse"
                    st.metric(
                        label=f"{info['name']} ({ticker})",
                        value=f"₹{info['price']}",
                        delta=f"{info['change']} ({info['change_pct']}%)",
                        delta_color=delta_color
                    )
                    
                    st.caption(f"{info['sector']} | {info['industry']}")
                    
                    # 52 Week mini-visual
                    if info['52w_high'] and info['52w_low']:
                        range_span = info['52w_high'] - info['52w_low']
                        if range_span > 0:
                            pos = max(0.0, min(1.0, (info['price'] - info['52w_low']) / range_span))
                            st.progress(pos, text=f"52W Range: ₹{info['52w_low']} - ₹{info['52w_high']}")

    # TAB 2: DEEP DIVE (Advanced Charting & Fundamentals)
    with tab2:
        selected_ticker = st.selectbox("Select Asset for Deep Dive:", list(valid_stocks.keys()))
        info = valid_stocks[selected_ticker]
        
        c1, c2 = st.columns([2, 1])
        
        with c1:
            st.subheader(f"Price Action: {info['name']}")
            # Plotly Candlestick Chart
            df = info['history']
            fig = go.Figure(data=[go.Candlestick(x=df.index,
                            open=df['Open'], high=df['High'],
                            low=df['Low'], close=df['Close'],
                            name="Price")])
            fig.update_layout(margin=dict(l=0, r=0, t=30, b=0), height=400, xaxis_rangeslider_visible=False)
            st.plotly_chart(fig, use_container_width=True)
            
        with c2:
            st.subheader("Key Fundamentals")
            with st.container(border=True):
                st.write(f"**Market Cap:** {format_large_number(info['market_cap'])}")
                st.write(f"**P/E Ratio:** {info['pe_ratio']}")
                st.write(f"**EPS (TTM):** {info['eps']}")
                
                beta_val = info['beta']
                if beta_val != "N/A":
                    beta_color = "red" if beta_val > 1.2 else "green" if beta_val < 0.8 else "orange"
                    st.markdown(f"**Beta (Volatility):** :{beta_color}[{beta_val}]")
                else:
                    st.write(f"**Beta:** N/A")
                
                div_yield = info['dividend_yield']
                st.write(f"**Div Yield:** {round(div_yield*100, 2)}%" if div_yield != "N/A" and div_yield else "**Div Yield:** 0%")
                st.write(f"**Today's Volume:** {info['volume']:,}")

    # TAB 3: NEWS & SIGNALS
    with tab3:
        st.subheader("Recent Market News")
        st.info("🤖 **AI Ready:** This text data will be processed by your future AI to generate 'Buy/Sell' sentiment scores.")
        
        for ticker, info in valid_stocks.items():
            if info.get('news'):
                with st.expander(f"News for {info['name']} ({ticker})", expanded=False):
                    for article in info['news']:
                        pub_time = datetime.fromtimestamp(article.get('providerPublishTime', 0)).strftime('%Y-%m-%d %H:%M')
                        st.markdown(f"**[{article.get('title')}]({article.get('link')})**")
                        st.caption(f"{article.get('publisher')} | {pub_time}")
                        st.write("---")

    # TAB 4: PORTFOLIO DASHBOARD
    with tab4:
        st.subheader("💼 My Portfolio Dashboard")
        
        # MOCK PORTFOLIO DATA (Replace this list with your actual database fetch later)
        my_portfolio = [
            {"Asset": "RELIANCE.NS", "Shares": 50, "Avg Price": 2400.0},
            {"Asset": "TCS.NS", "Shares": 20, "Avg Price": 3100.0},
            {"Asset": "INFY.NS", "Shares": 100, "Avg Price": 1400.0}
        ]
        
        total_invested = 0.0
        current_value = 0.0
        daily_pnl = 0.0
        portfolio_history = pd.Series(dtype=float)
        portfolio_table = []
        
        for item in my_portfolio:
            ticker = item["Asset"]
            shares = item["Shares"]
            avg_price = item["Avg Price"]
            
            invested = shares * avg_price
            total_invested += invested
            
            if ticker in valid_stocks:
                info = valid_stocks[ticker]
                cur_price = info["price"]
                cur_val = shares * cur_price
                current_value += cur_val
                
                # Daily change contribution
                daily_pnl += (info["change"] * shares)
                
                # Overall stock PnL
                net_profit = cur_val - invested
                net_profit_pct = (net_profit / invested) * 100
                
                # Build history for cumulative chart
                hist = info['history']['Close'] * shares
                if portfolio_history.empty:
                    portfolio_history = hist
                else:
                    portfolio_history = portfolio_history.add(hist, fill_value=0)
                
                portfolio_table.append({
                    "Asset": ticker,
                    "Shares": shares,
                    "Invested (₹)": f"₹{invested:,.2f}",
                    "Current Value (₹)": f"₹{cur_val:,.2f}",
                    "Day's Change": f"₹{(info['change'] * shares):,.2f}",
                    "Net PnL (₹)": net_profit,
                    "Net PnL (%)": net_profit_pct
                })
        
        total_pnl = current_value - total_invested
        total_pnl_pct = (total_pnl / total_invested) * 100 if total_invested > 0 else 0
        
        # --- SCORECARD ---
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("Total Invested", f"₹{total_invested:,.2f}")
        sc2.metric("Current Value", f"₹{current_value:,.2f}")
        
        daily_color = "normal" if daily_pnl >= 0 else "inverse"
        sc3.metric("Today's PnL", f"₹{daily_pnl:,.2f}", delta="Gain" if daily_pnl >= 0 else "Loss", delta_color=daily_color)
        
        total_color = "normal" if total_pnl >= 0 else "inverse"
        sc4.metric("Cumulative Net Profit", f"₹{total_pnl:,.2f}", delta=f"{total_pnl_pct:.2f}%", delta_color=total_color)
        
        st.divider()
        
        # --- PORTFOLIO CHART ---
        st.markdown("**📈 Portfolio Growth (1 Year)**")
        if not portfolio_history.empty:
            fig_port = go.Figure()
            fig_port.add_trace(go.Scatter(x=portfolio_history.index, y=portfolio_history.values, fill='tozeroy', mode='lines', line=dict(color='#00b4d8'), name='Portfolio Value'))
            fig_port.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=300)
            st.plotly_chart(fig_port, use_container_width=True)
            
        # --- PORTFOLIO TABLE ---
        st.markdown("**📊 Asset Breakdown**")
        if portfolio_table:
            df_port = pd.DataFrame(portfolio_table)
            # Formatting the numeric columns for styling
            st.dataframe(df_port.style.applymap(lambda x: 'color: green' if x > 0 else ('color: red' if x < 0 else ''), subset=['Net PnL (₹)', 'Net PnL (%)']).format({'Net PnL (₹)': '₹{:,.2f}', 'Net PnL (%)': '{:.2f}%'}), use_container_width=True)

    # TAB 5: ALGO ENGINE & JOURNAL
    with tab5:
        st.subheader("⚙️ Quantitative Strategy Simulation")
        st.info("Run backtests and visualize exactly where the algorithm tells you to Buy or Sell.")

        broker = SimulatedBroker()
        pipeline = StrategyPipeline()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            strategy_choice = st.selectbox(
                "1. Select Strategy:", 
                ["SMA Crossover (20/50)", "RSI Reversal", "MAE Bounce"]
            )
        with col2:
            sim_ticker = st.selectbox("2. Select Asset to Simulate:", list(valid_stocks.keys()))
        with col3:
            sim_shares = st.number_input("3. Number of Shares:", min_value=1, value=10, step=1)
        
        if strategy_choice == "SMA Crossover (20/50)":
            pipeline.set_strategy(SMACrossoverStrategy())
        elif strategy_choice == "RSI Reversal":
            pipeline.set_strategy(RSIReversalStrategy())
        else:
            pipeline.set_strategy(MAEBounceStrategy())

        col_run, col_clear = st.columns([1, 4])
        
        if col_run.button("🚀 Run Backtest", type="primary"):
            with st.spinner(f"Simulating {strategy_choice} on {sim_ticker} with {sim_shares} shares..."):
                info = valid_stocks[sim_ticker]
                df = info['history']
                
                signals_df = pipeline.run(df)
                broker.run_simulation(sim_ticker, signals_df, df, shares=sim_shares)
                
            st.success("Simulation complete! Check the visual markers and summary below.")
            
            # --- VISUAL STRATEGY OVERLAY ---
            st.markdown(f"### 🎯 Strategy Overlay: {sim_ticker}")
            fig_algo = go.Figure()
            
            # Base price line
            fig_algo.add_trace(go.Scatter(x=df.index, y=df['Close'], mode='lines', name='Price', line=dict(color='gray', width=1)))
            
            # Extract Buy/Sell points
            buys = signals_df[signals_df['signal'] == 1.0]
            sells = signals_df[signals_df['signal'] == -1.0]
            
            # Plot Buy markers (Green Up Arrow)
            if not buys.empty:
                fig_algo.add_trace(go.Scatter(
                    x=buys.index, y=df.loc[buys.index, 'Close'], 
                    mode='markers', name='BUY Signal',
                    marker=dict(color='green', symbol='triangle-up', size=14, line=dict(width=1, color='darkgreen'))
                ))
                
            # Plot Sell markers (Red Down Arrow)
            if not sells.empty:
                fig_algo.add_trace(go.Scatter(
                    x=sells.index, y=df.loc[sells.index, 'Close'], 
                    mode='markers', name='SELL Signal',
                    marker=dict(color='red', symbol='triangle-down', size=14, line=dict(width=1, color='darkred'))
                ))
                
            fig_algo.update_layout(height=400, margin=dict(l=0, r=0, t=30, b=0), hovermode="x unified")
            st.plotly_chart(fig_algo, use_container_width=True)
            
        with col_clear:
            if st.button("🗑️ Clear Journal"):
                broker.clear_journal()
                st.rerun()

        st.divider()

        summary = broker.get_summary()
        if summary:
            st.subheader("📊 Opportunity Summary")
            s1, s2, s3 = st.columns(3)
            
            s1.metric("Total Closed Trades", summary["Total Closed Trades"])
            
            pnl_val = summary["Total PnL"]
            pnl_color = "normal" if pnl_val >= 0 else "inverse"
            pnl_label = f"₹{pnl_val:,.2f}"
            s2.metric("Net Profit / Loss", pnl_label, delta="Profitable" if pnl_val >= 0 else "Loss", delta_color=pnl_color)
            
            s3.metric("Win Rate", f"{summary['Win Rate']:.1f}%")
            st.divider()

        st.subheader("📓 Paper Trading Journal")
        journal = broker.get_journal()
        if journal:
            journal_df = pd.DataFrame(journal)
            st.dataframe(journal_df, use_container_width=True)
        else:
            st.write("No trades logged yet. Run a backtest to generate historical signals.")

    # TAB 6: MARKET SCREENER
    with tab6:
        render_screener_tab()