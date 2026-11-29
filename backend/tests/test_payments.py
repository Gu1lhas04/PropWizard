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
