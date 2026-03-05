from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, ChatRecord
from .auth import token_required

chat_records_bp = Blueprint('chat_records', __name__)

@chat_records_bp.route('/chat-records', methods=['GET'])
@token_required
def get_chat_records(current_user):
    user_id = request.args.get('user_id', type=int)
    bot_id = request.args.get('bot_id', type=int)

    query = ChatRecord.query
    if user_id:
        query = query.filter_by(user_id=user_id)
    if bot_id:
        query = query.filter_by(bot_id=bot_id)

    records = query.order_by(ChatRecord.created_at.desc()).all()
    return jsonify([record.to_dict() for record in records])

@chat_records_bp.route('/chat-records', methods=['POST'])
@token_required
def create_chat_record(current_user):
    data = request.get_json()
    new_record = ChatRecord(
        user_id=data['user_id'],
        bot_id=data['bot_id'],
        message_id=data.get('message_id'),
        message_type=data['message_type'],
        content=data['content'],
        is_from_user=data['is_from_user']
    )
    db.session.add(new_record)
    db.session.commit()
    return jsonify(new_record.to_dict()), 201

@chat_records_bp.route('/chat-records/<int:record_id>', methods=['GET'])
@token_required
def get_chat_record(current_user, record_id):
    record = ChatRecord.query.get_or_404(record_id)
    return jsonify(record.to_dict())

@chat_records_bp.route('/chat-records/<int:record_id>', methods=['PUT'])
@token_required
def update_chat_record(current_user, record_id):
    record = ChatRecord.query.get_or_404(record_id)
    data = request.get_json()

    record.message_type = data.get('message_type', record.message_type)
    record.content = data.get('content', record.content)
    record.is_from_user = data.get('is_from_user', record.is_from_user)

    db.session.commit()
    return jsonify(record.to_dict())

@chat_records_bp.route('/chat-records/<int:record_id>', methods=['DELETE'])
@token_required
def delete_chat_record(current_user, record_id):
    record = ChatRecord.query.get_or_404(record_id)
    db.session.delete(record)
    db.session.commit()
    return jsonify({'message': 'Chat record deleted successfully'})