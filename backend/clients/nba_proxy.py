"""Proxy opcional para o stats.nba.com.

O stats.nba.com bloqueia IPs de datacenters (AWS, GCP, Render, Railway...).
Se o worker correr na cloud, define NBA_PROXY_URL com um proxy residencial
(ex: http://user:pass@host:porta). Em casa não é preciso.
"""
import os


def stats_proxy() -> str | None:
    return os.getenv("NBA_PROXY_URL", "").strip() or None


def nba_api_kwargs() -> dict:
    """Argumentos extra para os endpoints do nba_api (stats.nba.com)."""
    proxy = stats_proxy()
    return {"proxy": proxy} if proxy else {}


def requests_proxies() -> dict | None:
    """Formato `proxies` do requests / curl_cffi."""
    proxy = stats_proxy()
    return {"http": proxy, "https": proxy} if proxy else None
