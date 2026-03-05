from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, TGBot
from .auth import token_required

bots_bp = Blueprint('bots', __name__)

@bots_bp.route('/bots', methods=['GET'])
@token_required
def get_bots(current_user):
    bots = TGBot.query.all()
    return jsonify([bot.to_dict() for bot in bots])

@bots_bp.route('/bots', methods=['POST'])
@token_required
def create_bot(current_user):
    data = request.get_json()
    new_bot = TGBot(
        name=data['name'],
        token=data['token'],
        username=data.get('username'),
        description=data.get('description'),
        is_active=data.get('is_active', True)
    )
    db.session.add(new_bot)
    db.session.commit()
    return jsonify(new_bot.to_dict()), 201

@bots_bp.route('/bots/<int:bot_id>', methods=['GET'])
@token_required
def get_bot(current_user, bot_id):
    bot = TGBot.query.get_or_404(bot_id)
    return jsonify(bot.to_dict())

@bots_bp.route('/bots/<int:bot_id>', methods=['PUT'])
@token_required
def update_bot(current_user, bot_id):
    bot = TGBot.query.get_or_404(bot_id)
    data = request.get_json()

    bot.name = data.get('name', bot.name)
    bot.token = data.get('token', bot.token)
    bot.username = data.get('username', bot.username)
    bot.description = data.get('description', bot.description)
    bot.is_active = data.get('is_active', bot.is_active)
    bot.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(bot.to_dict())

@bots_bp.route('/bots/<int:bot_id>', methods=['DELETE'])
@token_required
def delete_bot(current_user, bot_id):
    bot = TGBot.query.get_or_404(bot_id)
    db.session.delete(bot)
    db.session.commit()
    return jsonify({'message': 'Bot deleted successfully'})