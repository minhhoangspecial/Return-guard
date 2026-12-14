"""Standalone store return-policy lookup endpoint."""
from fastapi import APIRouter, Depends, Request

from app.core.errors import AppError, ExternalServiceError, describe_external_error
from app.core.rate_limit import enforce_rate_limit
from app.core.security import require_client_id
from app.schemas.policy import LookupIn
from app.services.policy_service import lookup_policy
from app.utils.text import clean_store_name

router = APIRouter(prefix="/api/policy", tags=["policy"])


@router.post("/lookup")
def lookup_store_policy(
    request: Request,
    body: LookupIn,
    client_id: str = Depends(require_client_id),
):
    """Look up a store's return policy without saving a receipt."""
    enforce_rate_limit(request, client_id, "policy", per_client=30, per_ip=60)
    country = (body.country or "").upper()
    try:
        policy = lookup_policy(body.store, country, [])
    except ExternalServiceError as exc:
        raise ExternalServiceError(f"Could not look up the policy: {exc.message}") from exc
    except AppError:
        raise
    except Exception as exc:
        raise ExternalServiceError(f"Could not look up the policy: {describe_external_error(exc)}") from exc
    return {"store": clean_store_name(body.store), "country": country, "policy": policy}
