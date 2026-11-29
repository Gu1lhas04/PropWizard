import logging
import os
import stripe
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database import get_db
from models import User
from dependencies import get_current_user

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")
import config

FRONTEND_URL = config.FRONTEND_URL

PRICE_IDS = {
    "weekly":  os.getenv("STRIPE_PRICE_ID_WEEKLY"),
    "monthly": os.getenv("STRIPE_PRICE_ID_MONTHLY"),
    "yearly":  os.getenv("STRIPE_PRICE_ID_YEARLY"),
}

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/payments", tags=["Payments"])


def _require_stripe() -> None:
    """Sem chave do Stripe (ou com a de exemplo do .env.example) o checkout não pode funcionar."""
    key = stripe.api_key or ""
    if not key.startswith(("sk_test_", "sk_live_", "rk_")) or key.endswith("..."):
        raise HTTPException(status_code=503, detail="Pagamentos não configurados (STRIPE_SECRET_KEY)")


def _stripe_error(e: Exception) -> HTTPException:
    logger.warning("Erro do Stripe: %s", e)
    return HTTPException(status_code=502, detail="Não foi possível contactar o serviço de pagamentos")


class CheckoutRequest(BaseModel):
    plan: str  # "weekly" | "monthly" | "yearly"


@router.post("/checkout")
def create_checkout(
    body: CheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_stripe()
    price_id = PRICE_IDS.get(body.plan)
    if not price_id:
        raise HTTPException(status_code=400, detail="Plano inválido")

    try:
        # Criar ou reutilizar customer no Stripe
        if not user.stripe_customer_id:
            customer = stripe.Customer.create(email=user.email, metadata={"user_id": user.id})
            user.stripe_customer_id = customer.id
            db.commit()

        session = stripe.checkout.Session.create(
            customer=user.stripe_customer_id,
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            mode="subscription",
            success_url=f"{FRONTEND_URL}/premium/sucesso",
            cancel_url=f"{FRONTEND_URL}/premium",
            metadata={"user_id": str(user.id)},
        )
    except stripe.error.StripeError as e:
        raise _stripe_error(e)
    return {"url": session.url}


@router.post("/portal")
def create_portal(
    user: User = Depends(get_current_user),
):
    if not user.stripe_customer_id:
        raise HTTPException(status_code=400, detail="Sem subscrição activa")

    _require_stripe()
    try:
        session = stripe.billing_portal.Session.create(
            customer=user.stripe_customer_id,
            return_url=f"{FRONTEND_URL}/perfil",
        )
    except stripe.error.StripeError as e:
        raise _stripe_error(e)
    return {"url": session.url}


@router.post("/webhook")
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    payload = await request.body()
    sig = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(payload, sig, WEBHOOK_SECRET)
    except Exception:
        raise HTTPException(status_code=400, detail="Webhook inválido")

    event_type = event["type"]
    data = event["data"]["object"]

    if event_type in ("customer.subscription.created", "customer.subscription.updated"):
        _handle_subscription_active(data, db)

    elif event_type == "customer.subscription.deleted":
        _handle_subscription_cancelled(data, db)

    elif event_type == "invoice.payment_failed":
        # Pagamento falhou — não cancelamos imediatamente, o Stripe vai retry
        pass

    return {"status": "ok"}


def _handle_subscription_active(subscription: dict, db: Session):
    customer_id = subscription["customer"]
    user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
    if not user:
        return

    status = subscription["status"]
    is_active = status in ("active", "trialing")

    user.stripe_subscription_id = subscription["id"]
    user.subscription_tier = "premium" if is_active else "free"

    # Guardar data de expiração — na API 2026+ está em items.data[0]
    period_end = None
    try:
        period_end = subscription["items"]["data"][0]["current_period_end"]
    except Exception:
        pass
    if period_end:
        user.subscription_expires_at = datetime.fromtimestamp(period_end, tz=timezone.utc)

    db.commit()


def _handle_subscription_cancelled(subscription: dict, db: Session):
    customer_id = subscription["customer"]
    user = db.query(User).filter(User.stripe_customer_id == customer_id).first()
    if not user:
        return

    user.subscription_tier = "free"
    user.stripe_subscription_id = None
    user.subscription_expires_at = None
    db.commit()
