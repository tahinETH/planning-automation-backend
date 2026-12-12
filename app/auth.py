from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import logging
from typing import Any, Literal

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import settings
from .database import app_user_area_roles, app_user_role
from .production_area import production_area


bearer = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)
TEST_ISSUER = "selsa-planlama-test"
TEST_AUDIENCE = "selsa-planlama-frontend"
CLERK_JWT_LEEWAY_SECONDS = 5
AppRole = Literal["admin", "planner", "viewer"]
LegacyAppRole = Literal["admin", "operator", "planner", "viewer", "user"]


@dataclass(frozen=True)
class CurrentUser:
    id: str
    name: str
    email: str
    role: AppRole
    area_roles: dict[str, str] = field(default_factory=dict)

    @property
    def read_only(self) -> bool:
        return self.role not in ("admin", "planner")

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def can_publish_plan(self) -> bool:
        return not self.read_only


def _normalize_role(value: Any) -> AppRole | None:
    if not isinstance(value, str):
        return None
    normalized = value.strip().lower()
    if normalized == "admin":
        return "admin"
    if normalized in ("operator", "planner"):
        return "planner"
    if normalized in ("viewer", "user"):
        return "viewer"
    return None


def resolve_role(user_id: str, claimed_role: Any, db_role: Any) -> AppRole:
    claimed = _normalize_role(claimed_role)
    if claimed == "admin" or user_id in settings.clerk_admin_user_ids:
        return "admin"
    raw_stored = db_role() if callable(db_role) else db_role
    stored = _normalize_role(raw_stored)
    if stored == "admin":
        return "admin"
    if claimed == "planner" or stored == "planner":
        return "planner"
    return "viewer"


def effective_area_roles(base: AppRole, assignments: dict[str, str]) -> dict[str, AppRole]:
    """Only a global administrator may write both plans. Old operators default to Piston."""
    roles: dict[str, AppRole] = {"torna": "viewer", "cubuk-filtre": "viewer"}
    if base == "admin":
        return {area: "admin" for area in roles}
    # A legacy area admin must never become an account administrator.
    assigned = [area for area in roles if assignments.get(area) in ("operator", "planner", "admin")]
    if len(assigned) == 1:
        roles[assigned[0]] = "planner"
    elif base == "planner" and assignments.get("torna") not in ("readonly", "viewer"):
        roles["torna"] = "planner"
    return roles


def create_test_session(password: str, role: LegacyAppRole = "admin") -> str:
    """Issue a local token only for automated tests."""
    if not settings.auth_test_mode or password != settings.admin_password:
        raise HTTPException(status_code=401, detail="Şifre yanlış")
    now = datetime.now(timezone.utc)
    full_name = (
        "Test Yöneticisi"
        if role == "admin"
        else "Test Planlamacısı"
        if role in ("operator", "planner")
        else "Test Kullanıcısı"
    )
    return jwt.encode(
        {
            "sub": f"test-{role}",
            "fullName": full_name,
            "primaryEmail": f"{role}@example.com",
            "metadata": {"role": role},
            "iat": now,
            "exp": now + timedelta(hours=1),
            "iss": TEST_ISSUER,
            "aud": TEST_AUDIENCE,
        },
        settings.session_secret,
        algorithm="HS256",
    )


@lru_cache(maxsize=1)
def _jwks_client() -> PyJWKClient:
    return PyJWKClient(f"{settings.clerk_issuer}/.well-known/jwks.json", cache_keys=True)


def _decode_clerk_token(token: str) -> dict[str, Any]:
    if not settings.clerk_issuer:
        raise HTTPException(status_code=503, detail="Clerk kimlik doğrulaması yapılandırılmamış")
    try:
        key: Any = settings.clerk_jwt_key or _jwks_client().get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=settings.clerk_issuer,
            leeway=CLERK_JWT_LEEWAY_SECONDS,
            options={"verify_aud": False, "require": ["exp", "iat", "iss", "sub"]},
        )
    except (jwt.PyJWTError, ValueError) as exc:
        logger.warning("Clerk session token rejected (%s): %s", type(exc).__name__, exc)
        raise HTTPException(status_code=401, detail="Oturum geçersiz veya süresi dolmuş") from exc
    authorized_party = claims.get("azp")
    if authorized_party and authorized_party not in settings.clerk_authorized_parties:
        logger.warning(
            "Clerk session token authorized party rejected: %s (allowed: %s)",
            authorized_party,
            ", ".join(settings.clerk_authorized_parties),
        )
        raise HTTPException(status_code=401, detail="Oturum bu uygulama için oluşturulmamış")
    if claims.get("sts") == "pending":
        raise HTTPException(status_code=403, detail="Hesap kurulumu henüz tamamlanmamış")
    return claims


def _decode_token(token: str) -> dict[str, Any]:
    if settings.auth_test_mode:
        try:
            return jwt.decode(
                token,
                settings.session_secret,
                algorithms=["HS256"],
                issuer=TEST_ISSUER,
                audience=TEST_AUDIENCE,
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=401, detail="Oturum geçersiz veya süresi dolmuş") from exc
    return _decode_clerk_token(token)


def _claim_text(claims: dict[str, Any], key: str) -> str:
    value = claims.get(key)
    return value.strip() if isinstance(value, str) else ""


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Oturum gerekli")
    claims = _decode_token(credentials.credentials)
    user_id = _claim_text(claims, "sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Oturum geçersiz")
    metadata_candidates = (claims.get("metadata"), claims.get("public_metadata"), claims.get("publicMetadata"))
    claimed_role = next((metadata.get("role") for metadata in metadata_candidates if isinstance(metadata, dict) and metadata.get("role")), None)
    email = _claim_text(claims, "primaryEmail") or _claim_text(claims, "email")
    base_role = resolve_role(user_id, claimed_role, lambda: app_user_role(email))
    area_roles = effective_area_roles(base_role, {} if base_role == "admin" else app_user_area_roles(email))
    name = _claim_text(claims, "fullName") or _claim_text(claims, "name") or email or "Selsa Kullanıcısı"
    return CurrentUser(id=user_id, name=name, email=email, role=area_roles[production_area.get()], area_roles=area_roles)


def require_area_writer(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if user.read_only:
        raise HTTPException(
            status_code=403,
            detail="Bu üretim alanında yalnızca salt okunur yetkiniz var. Değişiklik yapılamaz.",
        )
    return user


def require_admin(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Bu işlem yalnızca yöneticiler tarafından yapılabilir")
    return user
