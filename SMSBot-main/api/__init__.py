from flask import Blueprint

from .auth import auth_bp
from .network_requests import network_requests_bp
from .bots import bots_bp
from .users import users_bp
from .chat_records import chat_records_bp
from .bot_management import bot_management_bp
from .proxy_pools import proxy_pools_bp
from .redeem_cards import redeem_cards_bp
from .scripts import scripts_bp

def register_api_blueprints(app):
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(network_requests_bp, url_prefix='/api')
    app.register_blueprint(bots_bp, url_prefix='/api')
    app.register_blueprint(users_bp, url_prefix='/api')
    app.register_blueprint(chat_records_bp, url_prefix='/api')
    app.register_blueprint(bot_management_bp, url_prefix='/api')
    app.register_blueprint(proxy_pools_bp, url_prefix='/api')
    app.register_blueprint(redeem_cards_bp, url_prefix='/api')
    app.register_blueprint(scripts_bp, url_prefix='/api')