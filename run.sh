#!/bin/bash
# Kronos SOL Paper Trader — startup script
set -e

echo "Starting Kronos SOL Paper Trader..."
echo "Balance: \$1000 | Leverage: 10x | Margin: 25% | SL: 3% | TP: 6%"
echo "Trades logged to: trades.csv"
echo "Portfolio logged to: portfolio.csv"
echo "Press Ctrl+C to stop."
echo ""

python main.py
