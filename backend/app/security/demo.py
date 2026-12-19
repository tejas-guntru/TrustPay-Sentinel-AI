"""Opt-in development lab. Only generated demo accounts can sign in."""
import os
import secrets
from datetime import timedelta
from uuid import UUID, uuid4
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field, ConfigDict, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database.models import User, AuditLog
from app.database.base import utcnow
from app.database.session import transaction, make_engine
from app.core.config import Settings

router = APIRouter(prefix="/api/lab")
hasher = PasswordHasher()
dummy = hasher.hash(secrets.token_urlsafe())
bearer = HTTPBearer(auto_error=False)


def keys(settings):
    pair = [bytes.fromhex(os.environ.get(name,"")) for name in ("LAB_SIGN","LAB_SEAL")]
    if settings.environment!="development" or settings.database_echo or not settings.recipient_hmac_key or \
            len(settings.recipient_hmac_key.get_secret_value())<32 or pair[0]==pair[1] or any(
                len(k)!=32 or len(set(k))<12 for k in pair):
        raise RuntimeError("Configure separate random development keys")
    return pair


class Body(BaseModel):
    model_config=ConfigDict(extra="forbid")


class Login(Body):
    name: str = Field(pattern="^[a-z0-9_]{1,32}$")
    password: SecretStr = Field(max_length=128)


def database(request: Request):
    with Session(request.app.state.engine, expire_on_commit=False) as db:
        db.info.update(state=request.app.state,rid=UUID(request.state.request_id))
        yield db
        db.commit()


def log(db,action,target=None,outcome="success"):
    actor=db.info.get("actor")
    if not actor:
        actor=db.scalar(select(User.id).filter_by(external_auth_id="lab-system"))
        if not actor:
            return
    db.add(AuditLog(actor_user_id=actor,action=action,request_id=db.info["rid"],
        entity_type="demo",entity_id=target or actor or db.info["rid"],
        sanitized_metadata={"outcome":outcome,"synthetic":True}))


def deny(db,status=403):
    db.rollback()
    log(db,"access_denied",outcome="denied")
    db.commit()
    raise HTTPException(status)


@router.post("/login")
def login(body:Login,db=Depends(database)):
    user=db.scalar(select(User).filter_by(external_auth_id="lab-"+body.name))
    db.info["actor"]=user.id if user else None
    try:
        ok=hasher.verify(user.password_hash if user and user.password_hash else dummy,body.password.get_secret_value())
    except VerificationError:
        ok=False
    if not ok or not user or not user.is_active:
        log(db,"login",outcome="failure")
        db.commit()
        raise HTTPException(401)
    user.session_key=secrets.token_hex(24)
    token=jwt.encode(dict(sub=str(user.id),jti=user.session_key,exp=utcnow()+timedelta(minutes=30)),
                     db.info["state"].sign,algorithm="HS256")
    log(db,"login")
    db.commit()
    return dict(token=token,role=user.role)


def authenticated(credentials=Depends(bearer),db=Depends(database)):
    try:
        claims=jwt.decode(credentials.credentials if credentials else "",db.info["state"].sign,
                          algorithms=["HS256"],options={"require":["sub","exp","jti"]})
        u=db.get(User,UUID(claims["sub"]))
    except (jwt.InvalidTokenError,ValueError):
        deny(db,401)
    if not u or not u.is_active or not u.session_key or u.session_key!=claims["jti"]:
        deny(db,401)
    db.info.update(actor=u.id,user=u)
    return db


def require(db,role):
    if db.info["user"].role!=role:
        deny(db)


@router.get("/me")
def me(db=Depends(authenticated)):
    u=db.info["user"]
    return dict(role=u.role,name=u.display_name,id=u.id)


@router.post("/logout")
def logout(db=Depends(authenticated)):
    db.info["user"].session_key=None
    log(db,"logout")
    db.commit()
    return {"logged_out":True}


def seed(settings):
    keys(settings)
    accounts={}
    with transaction(make_engine(settings)) as db:
        if not db.scalar(select(User).filter_by(external_auth_id="lab-system")):
            db.add(User(external_auth_id="lab-system",is_active=False))
        for name,role in (("alice","user"),("bob","user"),("analyst","analyst"),("admin","admin")):
            if db.scalar(select(User).filter_by(external_auth_id="lab-"+name)):
                continue
            accounts[name]=secrets.token_urlsafe(12)
            db.add(User(external_auth_id="lab-"+name,display_name=name,role=role,
                        password_hash=hasher.hash(accounts[name])))
    return accounts


if __name__=="__main__":
    import sys
    if not sys.stdout.isatty():
        raise SystemExit("Use interactive terminal for disposable passwords")
    for name,password in seed(Settings()).items():
        print(name,password)
