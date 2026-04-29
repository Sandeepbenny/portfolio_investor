import streamlit as st
import plotly.graph_objects as go
from datetime import datetime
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

def render_dashboard(stock_data):
    st.title("Terminal Overview")
    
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
        "💼 My Portfolio (Setup)",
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
                
                # Beta explanation for UI
                beta_val = info['beta']
                if beta_val != "N/A":
                    beta_color = "red" if beta_val > 1.2 else "green" if beta_val < 0.8 else "orange"
                    st.markdown(f"**Beta (Volatility):** :{beta_color}[{beta_val}]")
                else:
                    st.write(f"**Beta:** N/A")
                
                div_yield = info['dividend_yield']
                st.write(f"**Div Yield:** {round(div_yield*100, 2)}%" if div_yield != "N/A" and div_yield else "**Div Yield:** 0%")
                st.write(f"**Today's Volume:** {info['volume']:,}")

    # TAB 3: NEWS & SIGNALS (Pre-AI context)
    with tab3:
        st.subheader("Recent Market News")
        st.info("🤖 **AI Ready:** This text data will be processed by your future AI to generate 'Buy/Sell' sentiment scores.")
        
        for ticker, info in valid_stocks.items():
            if info.get('news'):
                with st.expander(f"News for {info['name']} ({ticker})", expanded=False):
                    for article in info['news']:
                        # Convert timestamp to readable date
                        pub_time = datetime.fromtimestamp(article.get('providerPublishTime', 0)).strftime('%Y-%m-%d %H:%M')
                        st.markdown(f"**[{article.get('title')}]({article.get('link')})**")
                        st.caption(f"{article.get('publisher')} | {pub_time}")
                        st.write("---")

    # TAB 4: PORTFOLIO PREP
    with tab4:
        st.subheader("💼 My Portfolio")
        st.warning("🚧 Integration Pending: This section is ready for your personal holdings logic.")
        
        # Mockup of what it will look like
        st.markdown("""
        When connected, this tab will feature:
        * **Total Portfolio Value** & **Total P&L**
        * **Asset Allocation Pie Chart** (Diversification check)
        * **AI Suggestions:** *"You are heavily invested in Tech. Consider diversifying into {Sector}."*
        """)
        
        # Simple mock table
        st.table({
            "Asset": ["RELIANCE.NS", "TCS.NS", "CASH"],
            "Holdings": ["50 shares", "20 shares", "₹50,000"],
            "Avg Price": ["₹2,500", "₹3,200", "-"],
            "Current P&L": ["+12%", "-2%", "-"]
        })

    # TAB 5: ALGO ENGINE & JOURNAL
    with tab5:
        st.subheader("⚙️ Quantitative Strategy Simulation")
        st.info("Run backtests on specific stocks to see how a strategy would have performed over the last year.")

        # Setup Pipeline and Broker
        broker = SimulatedBroker()
        pipeline = StrategyPipeline()
        
        # UI: Pick Strategy, Stock, and Position Size
        col1, col2, col3 = st.columns(3)
        with col1:
            strategy_choice = st.selectbox(
                "1. Select Strategy:", 
                ["SMA Crossover (20/50)", "RSI Reversal", "MAE Bounce"]
            )
        with col2:
            sim_ticker = st.selectbox("2. Select Asset to Simulate:", list(valid_stocks.keys()))
        with col3:
            # New input for actual position sizing!
            sim_shares = st.number_input("3. Number of Shares:", min_value=1, value=10, step=1)
        
        # Set the strategy
        if strategy_choice == "SMA Crossover (20/50)":
            pipeline.set_strategy(SMACrossoverStrategy())
        elif strategy_choice == "RSI Reversal":
            pipeline.set_strategy(RSIReversalStrategy())
        else:
            pipeline.set_strategy(MAEBounceStrategy())

        col_run, col_clear = st.columns([1, 4])
        # Execution Button
        with col_run:
            if st.button("🚀 Run Backtest", type="primary"):
                with st.spinner(f"Simulating {strategy_choice} on {sim_ticker} with {sim_shares} shares..."):
                    info = valid_stocks[sim_ticker]
                    df = info['history']
                    
                    # 1. Pipeline generates signals
                    signals_df = pipeline.run(df)
                    
                    # 2. Broker runs the full historical simulation (now passing shares!)
                    broker.run_simulation(sim_ticker, signals_df, df, shares=sim_shares)
                    
                st.success("Simulation complete! Check opportunity summary and journal.")
        
        with col_clear:
            if st.button("🗑️ Clear Journal"):
                broker.clear_journal()
                st.rerun()

        st.divider()

        # DISPLAY OPPORTUNITY SUMMARY IF AVAILABLE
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