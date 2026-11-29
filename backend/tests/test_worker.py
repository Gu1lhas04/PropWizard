import pytest

import jobs
import worker

ADMIN = {"X-Admin-Key": "test-admin-key"}


def test_todas_as_tarefas_ficam_agendadas():
    """next_run_time=None no APScheduler 3 deixa a tarefa em pausa — nenhuma pode ficar assim."""
    scheduler = worker.build_scheduler()
    pending = {job.id: job for job, *_ in scheduler._pending_jobs}
    assert set(jobs.JOB_IDS) <= set(pending)
    for job_id, job in pending.items():
        assert getattr(job, "next_run_time", "agendada") is not None, f"{job_id} ficou em pausa"


def test_run_job_regista_sucesso_e_erro(monkeypatch):
    monkeypatch.setitem(worker.JOBS, "grade_bets", (lambda: None, 300, False, 60))
    worker.run_job("grade_bets")
    assert jobs.get_status()["jobs"][1]["last_status"] == "ok"

    def falha():
        raise RuntimeError("rebentou")

    monkeypatch.setitem(worker.JOBS, "grade_bets", (falha, 300, False, 60))
    worker.run_job("grade_bets")
    status = {j["id"]: j for j in jobs.get_status()["jobs"]}["grade_bets"]
    assert status["last_status"] == "error"
    assert "rebentou" in status["error"]


def test_run_job_nao_corre_em_paralelo(monkeypatch, fake_redis):
    calls = []
    monkeypatch.setitem(worker.JOBS, "grade_bets", (lambda: calls.append(1), 300, False, 60))
    fake_redis.set("lock:job:grade_bets", "1")  # outro worker a correr
    worker.run_job("grade_bets")
    assert calls == []


def test_admin_pede_ao_worker(client):
    assert client.post("/admin/refresh-schedule", headers=ADMIN).status_code == 202
    assert jobs.pop_trigger("update_schedule")
    assert jobs.pop_trigger("refresh_gamelogs")
    assert not jobs.pop_trigger("update_schedule")  # consumido
    assert client.post("/admin/jobs/xpto/run", headers=ADMIN).status_code == 404


def test_admin_jobs_mostra_worker(client):
    r = client.get("/admin/jobs", headers=ADMIN).json()
    assert r["worker_alive"] is False
    jobs.record_heartbeat({"grade_bets": "2026-11-29T10:00:00+00:00"})
    r = client.get("/admin/jobs", headers=ADMIN).json()
    assert r["worker_alive"] is True
    assert {j["id"]: j for j in r["jobs"]}["grade_bets"]["next_run"] == "2026-11-29T10:00:00+00:00"


def test_props_refresh_exige_admin(client):
    assert client.post("/props/refresh").status_code == 403


def test_parar_o_worker_liberta_os_locks(monkeypatch, fake_redis):
    """Um restart a meio de uma tarefa não pode deixar o lock preso."""
    seen = {}

    def slow_job():
        seen["lock_during"] = fake_redis.exists("lock:job:grade_bets")
        worker.release_held_locks()   # o que o sinal de paragem faz
        seen["lock_after_stop"] = fake_redis.exists("lock:job:grade_bets")

    monkeypatch.setitem(worker.JOBS, "grade_bets", (slow_job, 300, False, 60))
    worker.run_job("grade_bets")
    assert seen == {"lock_during": 1, "lock_after_stop": 0}
    assert worker._held_locks == set()
