#!/usr/bin/env bash
cd "$(dirname "$0")"
mkdir -p logs
if pgrep -f "python3 sistem.py" >/dev/null; then
  echo "sistem zaten çalışıyor"
  exit 0
fi
setsid nohup python3 sistem.py >> logs/sistem.out 2>&1 < /dev/null &
echo "başladı (pid $!)"
