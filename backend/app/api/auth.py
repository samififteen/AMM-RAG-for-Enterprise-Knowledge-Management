"""
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
POST /api/auth/logout
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token
from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import Token, UserLogin, UserRead, UserRegister
from app.services.auth_service import (
    EmailAlreadyRegisteredError,
    authenticate_user,
    register_user,
)

router = APIRouter()


def _issue_token(user: User) -> Token:
    access_token = create_access_token(
        subject=str(user.id),
        extra_claims={"role": user.role.name},
    )
    return Token(access_token=access_token, user=UserRead.model_validate(user))


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> Token:
    try:
        user = register_user(db, payload)
    except EmailAlreadyRegisteredError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    return _issue_token(user)


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)) -> Token:
    # OAuth2PasswordRequestForm uses `username`; the frontend sends the
    # user's email in that field, matching the OAuth2-password-flow shape
    # FastAPI's interactive docs (and any standard OAuth2 client) expect.
    user = authenticate_user(db, email=form_data.username, password=form_data.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _issue_token(user)


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)) -> dict:
    # JWTs are stateless and self-expiring (JWT_EXPIRE_MINUTES) — there is
    # no server-side session to destroy. This endpoint exists for API
    # completeness and so the frontend has a single place to call; the
    # client is responsible for discarding the token. A real revocation
    # list (e.g. token jti stored in Redis until expiry) is a documented
    # limitation until Phase 17 introduces Redis for the task queue.
    return {"message": "Logged out. Discard the access token client-side."}
