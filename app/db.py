import ipaddress
import socket

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app import config


def resolve_ipv4_hostaddr(host: str | None, port: int = 5432) -> str | None:
    """Dynamically resolve a hostname to an IPv4 address for IPv4-only cloud networks."""
    if not host:
        return None
    try:
        ipaddress.ip_address(host)
        return None  # already an IP literal
    except ValueError:
        pass
    try:
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
        return infos[0][4][0] if infos else None
    except OSError:
        return None


_engine_kwargs = {"pool_pre_ping": True}
if not config.DATABASE_URL.startswith("sqlite:"):
    _engine_kwargs["pool_recycle"] = 300
    _engine_kwargs["connect_args"] = {"connect_timeout": 10}

engine = create_engine(config.DATABASE_URL, **_engine_kwargs)

if not config.DATABASE_URL.startswith("sqlite:"):
    @event.listens_for(engine, "do_connect")
    def _prefer_ipv4(dialect, conn_rec, cargs, cparams):
        host = cparams.get("host")
        if host and not cparams.get("hostaddr"):
            ipv4 = resolve_ipv4_hostaddr(host, int(cparams.get("port") or 5432))
            if ipv4:
                cparams["hostaddr"] = ipv4


SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
