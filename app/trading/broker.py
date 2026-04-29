# app/trading/broker.py
import streamlit as st
import datetime
import pandas as pd

class SimulatedBroker:
    """Acts as a paper-trading broker, reading pipeline signals and logging results to a Journal."""
    def __init__(self):
        # Initialize Journal in Streamlit Session State to persist across UI refreshes
        if "trade_journal" not in st.session_state:
            st.session_state["trade_journal"] = []
        if "last_sim_summary" not in st.session_state:
            st.session_state["last_sim_summary"] = None
            
    def execute_signals(self, ticker, signals_df, current_price, shares=1):
        """Original Live Execution: Checks only today's signal."""
        if signals_df.empty:
            print(f"[Broker Log] No signals data received for {ticker}.")
            return
            
        # Extract the latest signal for today
        latest_signal = signals_df.iloc[-1]['signal']
        strategy_name = signals_df.iloc[-1].get('strategy_name', 'Unknown')
        
        print(f"[Broker Log] LIVE CHECK: {ticker} | Latest Signal: {latest_signal} | Strategy: {strategy_name}")
        
        action = None
        if latest_signal == 1.0:
            action = "BUY"
        elif latest_signal == -1.0:
            action = "SELL"
            
        if action:
            journal = st.session_state["trade_journal"]
            # Avoid logging the exact same trade continuously if the signal persists over refreshes
            has_existing = any(t['Ticker'] == ticker and t['Action'] == action and t['Strategy Trigger'] == strategy_name for t in journal[:5])
            
            if not has_existing:
                position_value = current_price * shares
                print(f"[Broker Log] >>> EXECUTING LIVE {action} FOR {ticker} <<<")
                trade = {
                    "Timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "Ticker": ticker,
                    "Action": action,
                    "Shares": shares,
                    "Price Executed": f"₹{current_price:,.2f}",
                    "Position Value": f"₹{position_value:,.2f}",
                    "Trade PnL": "-", # Live trades don't have immediate PnL
                    "Strategy Trigger": strategy_name,
                    "Mode": "Live"
                }
                # Log to Journal (Insert at the top)
                st.session_state["trade_journal"].insert(0, trade)
            else:
                print(f"[Broker Log] Live trade for {ticker} already logged recently.")

    def run_simulation(self, ticker, signals_df, price_df, shares=1):
        """Historical Simulation: Backtests the strategy over the entire dataset for a specific stock with position sizing."""
        print(f"[Broker Log] Starting Historical Simulation for {ticker} with {shares} shares...")
        
        if signals_df.empty:
            return None

        simulation_journal = []
        open_position_price = None
        total_pnl = 0.0
        winning_trades = 0
        losing_trades = 0
        
        # Transparency: Record the exact start and end dates of the data being analyzed
        start_date = signals_df.index[0].strftime("%Y-%m-%d") if not signals_df.empty else "N/A"
        end_date = signals_df.index[-1].strftime("%Y-%m-%d") if not signals_df.empty else "N/A"
        print(f"[Broker Log] Data Date Range: {start_date} to {end_date}")

        for date, row in signals_df.iterrows():
            signal = row['signal']
            strategy_name = row.get('strategy_name', 'Unknown')
            
            if signal == 1.0 or signal == -1.0:
                action = "BUY" if signal == 1.0 else "SELL"
                # Get the closing price for that specific historical date
                hist_price = price_df.loc[date, 'Close'] if date in price_df.index else 0.0
                position_value = hist_price * shares
                
                pnl_str = "-"
                
                # Calculate Profit/Loss based on NUMBER OF SHARES for completed trades
                if action == "BUY":
                    open_position_price = hist_price
                elif action == "SELL" and open_position_price is not None:
                    trade_pnl = (hist_price - open_position_price) * shares
                    total_pnl += trade_pnl
                    
                    if trade_pnl > 0:
                        pnl_str = f"✅ +₹{trade_pnl:,.2f}"
                        winning_trades += 1
                    else:
                        pnl_str = f"❌ -₹{abs(trade_pnl):,.2f}"
                        losing_trades += 1
                        
                    open_position_price = None # Reset the position after selling
                
                print(f"[Broker Log] SIMULATION TRIGGER: {action} {ticker} on {date.date()} for {shares} shares.")
                
                trade = {
                    "Timestamp": date.strftime("%Y-%m-%d"), # Log the historical date
                    "Ticker": ticker,
                    "Action": action,
                    "Shares": shares,
                    "Price Executed": f"₹{hist_price:,.2f}",
                    "Position Value": f"₹{position_value:,.2f}",
                    "Trade PnL": pnl_str,
                    "Strategy Trigger": strategy_name,
                    "Mode": f"Simulation ({start_date} to {end_date})"
                }
                simulation_journal.insert(0, trade) # Insert at top
                
        # Add these simulation trades to the main journal
        st.session_state["trade_journal"] = simulation_journal + st.session_state["trade_journal"]
        
        # Calculate Opportunity Insights
        total_trades = winning_trades + losing_trades
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
        
        summary = {
            "Ticker": ticker,
            "Strategy": strategy_name,
            "Shares": shares,
            "Total PnL": total_pnl,
            "Win Rate": win_rate,
            "Total Closed Trades": total_trades
        }
        st.session_state["last_sim_summary"] = summary
        
        print(f"[Broker Log] Simulation complete. Net PnL: ₹{total_pnl:,.2f} | Win Rate: {win_rate:.1f}%")
        return summary

    def get_journal(self):
        return st.session_state["trade_journal"]
        
    def get_summary(self):
        return st.session_state.get("last_sim_summary")
        
    def clear_journal(self):
        st.session_state["trade_journal"] = []
        st.session_state["last_sim_summary"] = None
        print("[Broker Log] Journal and summaries cleared by user.")    