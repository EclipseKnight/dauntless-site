#!/bin/sh
# Start the bot from its checkout/deploy directory with the local venv.
set -eu
cd "$(dirname "$0")"
exec .venv/bin/python bot.py
