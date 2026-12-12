from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.exceptions.custom_exceptions import ConflictException, UnauthorizedException
from app.models.user import User
from app.schemas.auth import UserLogin, UserRegister


def register_user(payload: UserRegister, db: Session) -> User:
    existing_user = db.query(User).filter(User.email == payload.email).first()
    if existing_user:
        raise ConflictException("Email is already registered")

    new_user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        # Always enforce USER role server-side; never trust client-supplied role.
        role="USER",
    )

    db.add(new_user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ConflictException("Email is already registered") from exc

    db.refresh(new_user)
    return new_user


def login_user(payload: UserLogin, db: Session) -> dict:
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedException("Invalid email or password")

    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": user.role}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user,
    }
