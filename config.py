from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv(Path("/Users/sauravpandey/claude-projects/AI_Trading/.env"))

BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
BINANCE_API_SECRET: str = os.getenv("BINANCE_API_SECRET", "")

SYMBOL: str = "SOLUSDT"
INTERVAL: str = "15m"
KLINE_LIMIT: int = 512
PRED_LEN: int = 60

STARTING_BALANCE: float = 1000.0
MARGIN_PCT: float = 0.25
LEVERAGE: int = 10
SL_PCT: float = 0.03
TP_PCT: float = 0.06
FEE_RATE: float = 0.0005
MIN_BALANCE: float = 10.0

KRONOS_MODEL: str = "NeoQuasar/Kronos-mini"
KRONOS_TOKENIZER: str = "NeoQuasar/Kronos-Tokenizer-2k"

TRADES_CSV: Path = Path("trades.csv")
PORTFOLIO_CSV: Path = Path("portfolio.csv")

WS_URL: str = "wss://fstream.binance.com/stream?streams=solusdt@kline_15m/solusdt@aggTrade"
REST_KLINES_URL: str = "https://fapi.binance.com/fapi/v1/klines"
