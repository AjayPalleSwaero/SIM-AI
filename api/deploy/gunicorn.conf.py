"""Gunicorn configuration for SIM-AI API."""

bind = "127.0.0.1:8000"
workers = 2
timeout = 120  # LLM calls can take 30-60s
accesslog = "-"
errorlog = "-"
loglevel = "info"
