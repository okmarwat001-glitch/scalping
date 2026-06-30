import streamlit as st
import ccxt
import pandas as pd
import time
import requests

# App Configuration
st.set_page_config(
    page_title="Alpha Velocity Spot Scalper",
    page_icon="⚡",
    layout="wide"
)

# --- Title and Strategy Description ---
st.title("⚡ Alpha Velocity Spot Scalper (5%-10% Target)")
st.markdown("""
Professional Edge: This scanner isolates coins on **Binance**, **MEXC**, and **BingX** showing a **High-Volume Momentum Chase** pattern on the 4H timeframe.

**FFUSDT_2026-06-30_11-58-32.png Reference Strategy:** 
The setup (seen in `FFUSDT_2026-06-30_11-58-32.png`) filters for coins in a long consolidation zone that suddenly form a **Bullish Marubozu/Long Green Body Candle** that closes strictly above the recent local structural high. Crucially, this must be accompanied by a **Volume Shock Inflow** (as seen in the large volume bar in `FFUSDT_2026-06-30_11-58-32.png`) to confirm the breakout and maximize profitability for a spot scalp.
""")

# --- Exchange Connections (Strictly Spot Only) ---
exchanges = {
    'binance': ccxt.binance({'options': {'defaultType': 'spot'}, 'enableRateLimit': True}),
    'mexc': ccxt.mexc({'options': {'defaultType': 'spot'}, 'enableRateLimit': True}),
    'bingx': ccxt.bingx({'options': {'defaultType': 'spot'}, 'enableRateLimit': True})
}

# --- Scalping Core Logic ---
def get_scalp_setups():
    scanned_coins = {}
    
    for ex_name, ex_obj in exchanges.items():
        try:
            markets = ex_obj.load_markets()
            # Only pick active USDT spot pairs
            symbols = [
                s for s, m in markets.items() 
                if s.endswith('/USDT') and m.get('spot', True) and m.get('active', True)
            ]
            
            # Limiting to ensure rapid, fresh data execution for scalping
            target_symbols = symbols[:600] 
            
            try:
                tickers = ex_obj.fetch_tickers(target_symbols)
            except Exception:
                continue
                
            for symbol in target_symbols:
                if symbol not in tickers:
                    continue
                    
                ticker = tickers[symbol]
                base_coin = symbol.split('/')[0]
                
                # Suppress benchmarks to catch velocity alpha coins
                if base_coin in ['BTC', 'ETH', 'BNB', 'SOL'] or base_coin in scanned_coins:
                    continue
                    
                close_price = ticker.get('last')
                current_volume = ticker.get('quoteVolume')
                
                # Min liquidity threshold for safe exit/entry
                if not close_price or not current_volume or current_volume < 80000:
                    continue
                
                try:
                    # Fetching 4H Candles to match strategy profile
                    ohlcv = ex_obj.fetch_ohlcv(symbol, timeframe='4h', limit=150)
                    if len(ohlcv) < 60:
                        continue
                        
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                    
                    # --- NO INDICATOR PURE PRICE ACTION LOGIC ---
                    
                    # 1. PUMP FROM BOTTOM ZONE (Safety/Accumulation Filter)
                    atl = df['low'].min()
                    pump_from_bottom = ((close_price - atl) / atl) * 100
                    
                    # Ensure coin is not already hyper-extended (max 35% buffer)
                    if not (0 <= pump_from_bottom <= 35):
                        continue
                    
                    # 2. LOCAL HIGH BREAKOUT (Matching FFUSDT Structure)
                    # Current 4H candle must close above the highest high of the previous 15 candles
                    recent_local_high = df['high'].iloc[-16:-1].max()
                    current_close = df['close'].iloc[-1]
                    current_open = df['open'].iloc[-1]
                    
                    is_breakout = current_close > recent_local_high
                    is_bullish_momentum = current_close > current_open # Must be a solid green candle
                    
                    # 3. VOLUME SHOCK INFLOW (The Crucial Confirmation)
                    # Average volume of the last 40 candles (approx 1 week base)
                    avg_volume_base = df['volume'].iloc[-41:-1].mean()
                    current_candle_volume = df['volume'].iloc[-1]
                    
                    # Must have substantial volume thrust (Minimum 1.8x average)
                    volume_burst = current_candle_volume > (avg_volume_base * 1.8)
                    
                    # --- FINAL SCALP ALIGNMENT ---
                    if is_breakout and is_bullish_momentum and volume_burst:
                        scanned_coins[base_coin] = {
                            "Coin": base_coin,
                            "Exchange": ex_name.upper(),
                            "Price": f"${close_price:,.4f}",
                            "Volume Expansion": f"{current_candle_volume / avg_volume_base:.1f}x",
                            "Pump from Base": f"{pump_from_bottom:.2f}%",
                            "24h Vol (USDT)": f"${current_volume:,.0f}",
                            "TV_Link": f"https://www.tradingview.com/chart/?symbol={ex_name.upper()}:{base_coin}USDT"
                        }
                        
                except Exception:
                    continue
                    
            time.sleep(0.4) # Safe execution for public APIs
        except Exception as e:
            st.error(f"Error executing velocity scalper on {ex_name.upper()}: {e}")
            
    return list(scanned_coins.values())

# --- User Interface Generation ---
if st.button("⚡ Scan for High Velocity 5%-10% Scalps", type="primary"):
    with st.spinner("Analyzing current orderbooks and structural momentum velocity..."):
        scalp_gems = get_scalp_setups()
        
    if scalp_gems:
        st.success(f"Boom! 🔥 {len(scalp_gems)} High Probability Scalping Setups Filtered!")
        
        for gem in scalp_gems:
            with st.container():
                # Premium Output Container
                col1, col2, col3, col4, col5 = st.columns([1.5, 1.5, 1.5, 1.5, 2])
                
                col1.markdown(f"### **{gem['Coin']}** ({gem['Exchange']})")
                col2.metric("Current Price", gem['Price'])
                col3.metric("Volume Expansion", gem['Volume Expansion'], delta="Momentum Push")
                col4.metric("Pump from Base", gem['Pump from Base'])
                
                # Custom CSS for the TradingView Button
                tv_btn = f"<a href='{gem['TV_Link']}' target='_blank'><button style='width:100%; padding:12px; background-color:#2962FF; color:white; border:none; border-radius:6px; cursor:pointer; font-weight:bold; font-size:14px;'>📊 Open TradingView Chart</button></a>"
                col5.markdown(tv_btn, unsafe_allow_html=True)
                st.markdown("---")
    else:
        st.warning("Currently no active spot pairs are showing instant high-volume breakout velocity. Wait for a volatility injection.")