# PEAD Trading Bot

A Python trading bot implementing Post-Earnings Announcement Drift (PEAD) strategy with support for both Interactive Brokers (IBKR) and BitGet exchanges.

## Overview

PEAD is a well-documented market anomaly where stocks continue to drift in the direction of an earnings surprise for several weeks following the announcement. This bot automates the detection and trading of these opportunities.

## Features

- **Dual Exchange Support**: Connect to IBKR (stocks/ETFs) or BitGet (crypto)
- **SUE Calculation**: Standardized Unexpected Earnings scoring
- **Risk Management**: Stop-loss, take-profit, and time-based exits
- **Asynchronous Architecture**: Non-blocking API calls using asyncio
- **Configurable Parameters**: Adjustable drift windows, thresholds, and position sizing

## Strategy Logic

1. **Signal Generation**: Calculate SUE (Standardized Unexpected Earnings) score
   - SUE = (Actual EPS - Estimated EPS) / Standard Deviation
   
2. **Entry Criteria**: 
   - |SUE| > threshold (default: 2.0)
   - Positive surprise → Long position
   - Negative surprise → Short position

3. **Exit Conditions**:
   - Stop loss hit (default: 5%)
   - Take profit hit (default: 10%)
   - Drift window expired (default: 30 days)

## Installation

```bash
pip install -r requirements.txt
```

### For IBKR Trading:
```bash
pip install ib_insync
```

**Note**: Requires TWS (Trader Workstation) or IB Gateway running locally.

### For BitGet Trading:
```bash
pip install aiohttp
```

## Configuration

### IBKR Configuration

```python
config = {
    'host': '127.0.0.1',
    'port': 7497,  # 7496 for live, 7497 for paper
    'client_id': 1,
    'paper_trading': True,
    'lookback_days': 60,
    'drift_window': 30,
    'sue_threshold': 2.0,
    'position_size_pct': 0.02
}
```

### BitGet Configuration

```python
config = {
    'api_key': 'YOUR_API_KEY',
    'api_secret': 'YOUR_API_SECRET',
    'passphrase': 'YOUR_PASSPHRASE',
    'sandbox': True,  # Use testnet
    'lookback_days': 60,
    'drift_window': 30,
    'sue_threshold': 2.0,
    'position_size_pct': 0.02
}
```

## Usage

### Basic Example

```python
import asyncio
from pead_trading_bot import PEADTradingBot, Exchange

async def main():
    config = {
        'host': '127.0.0.1',
        'port': 7497,
        'client_id': 1,
        'paper_trading': True
    }
    
    bot = PEADTradingBot(Exchange.IBKR, config)
    
    # Add earnings event manually (in production, integrate with data feed)
    bot.add_earnings_event(
        symbol='AAPL',
        actual_eps=1.52,
        estimated_eps=1.43
    )
    
    await bot.start()

asyncio.run(main())
```

### Running the Bot

**For IBKR:**
```python
python -c "from pead_trading_bot import main_ibkr; import asyncio; asyncio.run(main_ibkr())"
```

**For BitGet:**
```python
python -c "from pead_trading_bot import main_bitget; import asyncio; asyncio.run(main_bitget())"
```

## Architecture

```
┌─────────────────┐
│  PEADTradingBot │
├─────────────────┤
│  PEADStrategy   │──► Signal Generation
│  - SUE Calc     │
│  - Risk Mgmt    │
└────────┬────────┘
         │
         ├──► BaseExchangeConnector (Abstract)
         │
         ├──► IBKRConnector
         │    └── ib_insync
         │
         └──► BitGetConnector
              └── aiohttp + REST API
```

## Key Components

### `EarningsEvent`
Represents an earnings announcement with actual vs estimated metrics.

### `Signal`
Trading signal with entry price, stop loss, take profit, and strength score.

### `Position`
Tracks open positions with P&L calculations.

### `PEADStrategy`
Core strategy logic including SUE calculation and signal generation.

### Exchange Connectors
- `IBKRConnector`: Async wrapper around ib_insync
- `BitGetConnector`: Async HTTP client with signature authentication

## Production Considerations

### Data Integration
Replace manual `add_earnings_event()` calls with:
- Refinitiv/I/B/E/S data feed
- Bloomberg API
- Financial Modeling Prep API
- Alpha Vantage earnings calendar

### Risk Management Enhancements
- Portfolio-level position limits
- Correlation checks
- Volatility-adjusted sizing
- Maximum drawdown controls

### Monitoring & Logging
- Add Prometheus/Grafana metrics
- Implement alerting (Slack, email, SMS)
- Trade journal persistence

### Execution Improvements
- Smart order routing
- Slippage modeling
- Market impact estimation
- TWAP/VWAP execution algorithms

## Testing

```bash
pytest tests/ -v
```

## Disclaimer

This bot is for educational purposes only. Trading involves substantial risk. Always test strategies in paper trading before deploying real capital. Past performance does not guarantee future results.

## License

MIT License
