"""O nba_api traz os cabeçalhos certos para o stats.nba.com. Um módulo nosso
substituía-os por um conjunto antigo ao ser importado, e a partir daí todos os
pedidos do worker ao stats.nba.com ficavam pendurados (timeout)."""
import importlib
import pkgutil

from nba_api.library.http import NBAHTTP
from nba_api.stats.library.http import NBAStatsHTTP


def test_nenhum_modulo_altera_os_cabecalhos_do_nba_api():
    before_stats = dict(NBAStatsHTTP.headers or {})
    before_base = dict(NBAHTTP.headers or {}) if NBAHTTP.headers else {}

    import clients
    import services
    for pkg in (services, clients):
        for mod in pkgutil.iter_modules(pkg.__path__):
            importlib.import_module(f"{pkg.__name__}.{mod.name}")
    import worker  # noqa: F401

    assert dict(NBAStatsHTTP.headers or {}) == before_stats
    assert (dict(NBAHTTP.headers or {}) if NBAHTTP.headers else {}) == before_base
