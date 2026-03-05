from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .models import NetworkRequest, TGBot, User, ChatRecord, ProxyPool, RedeemCard, Script