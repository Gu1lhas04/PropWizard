from datetime import datetime, timedelta, timezone

import pytest
import stripe

import models
from routers.payments import _handle_subscription_active, _handle_subscription_cancelled


def _subscription(customer, status="active", period_end=None):
    period_end = period_end or int((datetime.now(timezone.utc) + timedelta(days=30)).timestamp())
    return {
        "id": "sub_123", "customer": customer, "status": status,
        "items": {"data": [{"current_period_end": period_end}]},
    }


@pytest.fixture
def customer(db, make_user):
    user = make_user()
    user.stripe_customer_id = "cus_123"
    db.commit()
    return user


def test_subscricao_ativa_da_premium(db, customer):
    _handle_subscription_active(_subscription("cus_123"), db)
    db.refresh(customer)
    assert customer.subscription_tier == "premium"
    assert customer.stripe_subscription_id == "sub_123"
    assert customer.subscription_expires_at is not None


def test_subscricao_por_pagar_fica_free(db, customer):
    _handle_subscription_active(_subscription("cus_123", status="past_due"), db)
    db.refresh(customer)
    assert customer.subscription_tier == "free"


def test_cancelamento(db, customer):
    _handle_subscription_active(_subscription("cus_123"), db)
    _handle_subscription_cancelled(_subscription("cus_123"), db)
    db.refresh(customer)
    assert customer.subscription_tier == "free"
    assert customer.subscription_expires_at is None


def test_cliente_desconhecido_ignorado(db):
    _handle_subscription_active(_subscription("cus_nao_existe"), db)  # não rebenta


def test_webhook_assinatura_invalida(client):
    r = client.post("/payments/webhook", content=b"{}", headers={"stripe-signature": "t=1,v1=xpto"})
    assert r.status_code == 400


def test_webhook_valido(client, db, customer, monkeypatch):
    event = {"type": "customer.subscription.created", "data": {"object": _subscription("cus_123")}}
    monkeypatch.setattr(stripe.Webhook, "construct_event", lambda payload, sig, secret: event)
    r = client.post("/payments/webhook", content=b"{}", headers={"stripe-signature": "ok"})
    assert r.status_code == 200
    db.refresh(customer)
    assert customer.subscription_tier == "premium"


def test_checkout_sem_chave_stripe_da_503(client, make_user, login, monkeypatch):
    """Com a chave de exemplo do .env.example: erro claro em vez de 500."""
    monkeypatch.setattr(stripe, "api_key", "sk_test_...")
    r = login(make_user()).post("/payments/checkout", json={"plan": "monthly"})
    assert r.status_code == 503
    assert "STRIPE_SECRET_KEY" in r.json()["detail"]


def test_checkout_erro_do_stripe_da_502(client, make_user, login, monkeypatch):
    import routers.payments as payments

    monkeypatch.setattr(stripe, "api_key", "sk_test_chave_valida_123")
    monkeypatch.setitem(payments.PRICE_IDS, "monthly", "price_123")

    def boom(**kw):
        raise stripe.error.AuthenticationError("Invalid API Key")

    monkeypatch.setattr(stripe.Customer, "create", boom)
    r = login(make_user()).post("/payments/checkout", json={"plan": "monthly"})
    assert r.status_code == 502
