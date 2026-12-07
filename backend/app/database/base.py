"""Shared SQLAlchemy DeclarativeBase for MarketMind AI models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base ORM class inherited by all persistent relational models."""

