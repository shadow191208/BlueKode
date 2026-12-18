"""Payment provider interface and offline FakeProvider for demo subscriptions."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.config import get_settings


@dataclass(frozen=True)
class ChargeResult:
    provider: str
    provider_ref: str
    status: str


@dataclass(frozen=True)
class ConfirmResult:
    ok: bool
    status: str
    message: str


class PaymentProvider(ABC):
    """Abstract gateway interface (swap with VNPay / MoMo / Stripe in production)."""

    name: str = "base"

    @abstractmethod
    def create_charge(
        self,
        *,
        amount_vnd: int,
        plan_code: str,
        buyer_id: int,
        provider_ref: str | None = None,
    ) -> ChargeResult:
        """Initiate a pending payment record without collecting card numbers."""

    @abstractmethod
    def confirm(self, provider_ref: str) -> ConfirmResult:
        """Confirm a previously created charge."""


class FakeProvider(PaymentProvider):
    """Simulated local payment provider (fails when FAKE_PAYMENT_FAIL=1)."""

    name: str = "fake"

    def __init__(self, *, force_fail: bool | None = None) -> None:
        self._force_fail = force_fail

    def _should_fail(self) -> bool:
        if self._force_fail is not None:
            return self._force_fail
        return get_settings().fake_payment_fail

    def create_charge(
        self,
        *,
        amount_vnd: int,
        plan_code: str,
        buyer_id: int,
        provider_ref: str | None = None,
    ) -> ChargeResult:
        ref = provider_ref or f"fake-{buyer_id}-{plan_code}-{uuid.uuid4().hex[:12]}"
        return ChargeResult(provider=self.name, provider_ref=ref, status="pending")

    def confirm(self, provider_ref: str) -> ConfirmResult:
        if self._should_fail():
            return ConfirmResult(
                ok=False,
                status="failed",
                message="Thanh toán giả lập thất bại (FAKE_PAYMENT_FAIL=1). Gói chưa được kích hoạt.",
            )
        return ConfirmResult(
            ok=True,
            status="paid",
            message="Thanh toán giả lập thành công.",
        )


def get_payment_provider() -> PaymentProvider:
    return FakeProvider()
