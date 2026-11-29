import pytest

import cache


def test_busca_uma_vez_e_guarda(fake_redis):
    calls = []
    fetch = lambda: calls.append(1) or {"v": 1}
    assert cache.get_or_fetch("k", fetch, 60) == {"v": 1}
    assert cache.get_or_fetch("k", fetch, 60) == {"v": 1}
    assert len(calls) == 1


def test_falha_usa_copia_antiga(fake_redis):
    cache.get_or_fetch("k", lambda: {"v": "antigo"}, 60)
    fake_redis.delete("k")  # expirou

    def falha():
        raise RuntimeError("NBA em baixo")

    assert cache.get_or_fetch("k", falha, 60) == {"v": "antigo"}


def test_falha_sem_copia_propaga_erro(fake_redis):
    def falha():
        raise RuntimeError("NBA em baixo")

    with pytest.raises(RuntimeError):
        cache.get_or_fetch("k", falha, 60)
    assert not fake_redis.exists("lock:k")  # lock libertado


def test_outro_processo_com_lock_nao_chama_fetch(fake_redis):
    fake_redis.set("lock:k", "1")  # outro processo está a buscar
    fake_redis.set("stale:k", '{"v": "antigo"}')
    chamado = []
    valor = cache.get_or_fetch("k", lambda: chamado.append(1) or {"v": 2}, 60, wait_seconds=0.2)
    assert valor == {"v": "antigo"}
    assert chamado == []


def test_lock_ocupado_sem_copia_da_timeout(fake_redis):
    fake_redis.set("lock:k", "1")
    with pytest.raises(cache.CacheTimeout):
        cache.get_or_fetch("k", lambda: {"v": 2}, 60, wait_seconds=0.2)


def test_run_once_per(fake_redis):
    assert cache.run_once_per("x", 60) is True
    assert cache.run_once_per("x", 60) is False
