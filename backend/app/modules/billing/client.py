"""Instantiated Stripe client — never use the deprecated global `stripe.api_key = ...` pattern."""

from __future__ import annotations

import stripe

from app.core.config import settings

client = stripe.StripeClient(settings.STRIPE_SECRET_KEY)
