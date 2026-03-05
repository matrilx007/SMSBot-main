from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, User, RedeemCard
from .auth import token_required

users_bp = Blueprint('users', __name__)

@users_bp.route('/users', methods=['GET'])
@token_required
def get_users(current_user):
    users = User.query.all()
    return jsonify([user.to_dict() for user in users])

@users_bp.route('/users', methods=['POST'])
@token_required
def create_user(current_user):
    data = request.get_json()
    new_user = User(
        telegram_id=data['telegram_id'],
        username=data.get('username'),
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        language_code=data.get('language_code'),
        is_bot=data.get('is_bot', False),
        is_active=data.get('is_active', True)
    )
    db.session.add(new_user)
    db.session.commit()
    return jsonify(new_user.to_dict()), 201

@users_bp.route('/users/<int:user_id>', methods=['GET'])
@token_required
def get_user(current_user, user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict())

@users_bp.route('/users/<int:user_id>', methods=['PUT'])
@token_required
def update_user(current_user, user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    user.username = data.get('username', user.username)
    user.first_name = data.get('first_name', user.first_name)
    user.last_name = data.get('last_name', user.last_name)
    user.language_code = data.get('language_code', user.language_code)
    user.is_bot = data.get('is_bot', user.is_bot)
    user.is_active = data.get('is_active', user.is_active)
    user.quota = data.get('quota', user.quota)
    user.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(user.to_dict())

@users_bp.route('/users/<int:user_id>', methods=['DELETE'])
@token_required
def delete_user(current_user, user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'User deleted successfully'})

@users_bp.route('/users/<int:user_id>/quota', methods=['GET'])
@token_required
def get_user_quota(current_user, user_id):
    """获取用户额度信息"""
    user = User.query.get_or_404(user_id)
    return jsonify({
        'user_id': user.id,
        'telegram_id': user.telegram_id,
        'username': user.username,
        'first_name': user.first_name,
        'quota': user.quota,
        'created_at': user.created_at.isoformat() if user.created_at else None,
        'updated_at': user.updated_at.isoformat() if user.updated_at else None
    })

@users_bp.route('/users/<int:user_id>/quota', methods=['POST'])
@token_required
def add_user_quota(current_user, user_id):
    """给用户增加额度"""
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    if 'amount' not in data:
        return jsonify({'error': 'Missing required field: amount'}), 400

    amount = data['amount']
    if not isinstance(amount, int) or amount <= 0:
        return jsonify({'error': 'Amount must be a positive integer'}), 400

    old_quota = user.quota
    new_quota = user.add_quota(amount)

    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'Successfully added {amount} quota to user {user.username or user.telegram_id}',
            'user_id': user.id,
            'telegram_id': user.telegram_id,
            'username': user.username,
            'old_quota': old_quota,
            'new_quota': new_quota,
            'added_amount': amount
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update quota: {str(e)}'}), 500

@users_bp.route('/users/<int:user_id>/quota', methods=['PUT'])
@token_required
def set_user_quota(current_user, user_id):
    """设置用户额度"""
    user = User.query.get_or_404(user_id)
    data = request.get_json()

    if 'quota' not in data:
        return jsonify({'error': 'Missing required field: quota'}), 400

    new_quota = data['quota']
    if not isinstance(new_quota, int) or new_quota < 0:
        return jsonify({'error': 'Quota must be a non-negative integer'}), 400

    old_quota = user.quota
    user.quota = new_quota
    user.updated_at = datetime.utcnow()

    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'Successfully set quota for user {user.username or user.telegram_id}',
            'user_id': user.id,
            'telegram_id': user.telegram_id,
            'username': user.username,
            'old_quota': old_quota,
            'new_quota': new_quota
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update quota: {str(e)}'}), 500

@users_bp.route('/users/telegram/<int:telegram_id>/quota', methods=['GET'])
@token_required
def get_user_quota_by_telegram_id(current_user, telegram_id):
    """通过Telegram ID获取用户额度信息"""
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'error': f'User with telegram_id {telegram_id} not found'}), 404

    return jsonify({
        'user_id': user.id,
        'telegram_id': user.telegram_id,
        'username': user.username,
        'first_name': user.first_name,
        'quota': user.quota,
        'created_at': user.created_at.isoformat() if user.created_at else None,
        'updated_at': user.updated_at.isoformat() if user.updated_at else None
    })

@users_bp.route('/users/telegram/<int:telegram_id>/quota', methods=['POST'])
@token_required
def add_user_quota_by_telegram_id(current_user, telegram_id):
    """通过Telegram ID给用户增加额度"""
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        return jsonify({'error': f'User with telegram_id {telegram_id} not found'}), 404

    data = request.get_json()

    if 'amount' not in data:
        return jsonify({'error': 'Missing required field: amount'}), 400

    amount = data['amount']
    if not isinstance(amount, int) or amount <= 0:
        return jsonify({'error': 'Amount must be a positive integer'}), 400

    old_quota = user.quota
    new_quota = user.add_quota(amount)

    try:
        db.session.commit()
        return jsonify({
            'success': True,
            'message': f'Successfully added {amount} quota to user {user.username or user.telegram_id}',
            'user_id': user.id,
            'telegram_id': user.telegram_id,
            'username': user.username,
            'old_quota': old_quota,
            'new_quota': new_quota,
            'added_amount': amount
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to update quota: {str(e)}'}), 500

@users_bp.route('/users/quota/stats', methods=['GET'])
@token_required
def get_quota_stats(current_user):
    """获取额度统计信息"""
    try:
        from sqlalchemy import func

        # 基本统计
        total_users = User.query.count()
        active_users = User.query.filter_by(is_active=True).count()
        total_quota = db.session.query(func.sum(User.quota)).scalar() or 0

        # 额度分布统计
        zero_quota_users = User.query.filter_by(quota=0).count()
        low_quota_users = User.query.filter(User.quota > 0, User.quota <= 10).count()
        medium_quota_users = User.query.filter(User.quota > 10, User.quota <= 100).count()
        high_quota_users = User.query.filter(User.quota > 100).count()

        # 平均额度
        avg_quota = total_quota / total_users if total_users > 0 else 0

        return jsonify({
            'success': True,
            'stats': {
                'total_users': total_users,
                'active_users': active_users,
                'total_quota': total_quota,
                'average_quota': round(avg_quota, 2),
                'quota_distribution': {
                    'zero_quota': zero_quota_users,
                    'low_quota_1_10': low_quota_users,
                    'medium_quota_11_100': medium_quota_users,
                    'high_quota_100_plus': high_quota_users
                }
            }
        })

    except Exception as e:
        return jsonify({'error': f'Failed to get quota stats: {str(e)}'}), 500

@users_bp.route('/users/redeem', methods=['POST'])
@token_required
def redeem_card_by_user(current_user):
    """用户兑换卡密"""
    try:
        data = request.get_json()

        if 'card_code' not in data:
            return jsonify({'error': 'Missing required field: card_code'}), 400

        if 'telegram_id' not in data:
            return jsonify({'error': 'Missing required field: telegram_id'}), 400

        card_code = data['card_code'].strip().upper()
        telegram_id = data['telegram_id']

        # 查找卡密
        card = RedeemCard.query.filter_by(card_code=card_code).first()
        if not card:
            return jsonify({
                'success': False,
                'error': 'Invalid card code',
                'error_type': 'invalid_card'
            }), 400

        # 查找用户
        user = User.query.filter_by(telegram_id=telegram_id).first()
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found, please start the bot first',
                'error_type': 'user_not_found'
            }), 404

        # 兑换卡密
        success, message = card.redeem(user)

        if not success:
            return jsonify({
                'success': False,
                'error': message,
                'error_type': 'redeem_failed'
            }), 400

        db.session.commit()

        return jsonify({
            'success': True,
            'message': message,
            'quota_added': card.quota_amount,
            'new_quota': user.quota,
            'user': {
                'id': user.id,
                'telegram_id': user.telegram_id,
                'username': user.username,
                'current_quota': user.quota
            }
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Redeem failed: {str(e)}',
            'error_type': 'server_error'
        }), 500