from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from models import db, RedeemCard, User
from sqlalchemy.exc import SQLAlchemyError
from .auth import token_required
import logging

logger = logging.getLogger(__name__)

redeem_cards_bp = Blueprint('redeem_cards', __name__)

@redeem_cards_bp.route('/redeem-cards', methods=['GET'])
@token_required
def get_redeem_cards(current_user):
    """获取所有兑换卡"""
    try:
        # 查询参数
        is_used = request.args.get('is_used')
        is_expired = request.args.get('is_expired')
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)  # 限制最大每页数量

        query = RedeemCard.query

        # 过滤条件
        if is_used is not None:
            is_used_bool = is_used.lower() == 'true'
            query = query.filter(RedeemCard.is_used == is_used_bool)

        if is_expired is not None:
            is_expired_bool = is_expired.lower() == 'true'
            now = datetime.utcnow()
            if is_expired_bool:
                query = query.filter(RedeemCard.expires_at <= now)
            else:
                query = query.filter(RedeemCard.expires_at > now)

        # 分页
        paginated = query.order_by(RedeemCard.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

        cards = [card.to_dict() for card in paginated.items]

        return jsonify({
            'success': True,
            'cards': cards,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': paginated.total,
                'pages': paginated.pages,
                'has_prev': paginated.has_prev,
                'has_next': paginated.has_next
            }
        })

    except Exception as e:
        logger.error(f"Error getting redeem cards: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards', methods=['POST'])
@token_required
def create_redeem_cards(current_user):
    """批量生成兑换卡"""
    try:
        data = request.get_json()

        # 验证必需字段
        required_fields = ['quota_amount', 'expires_in_days']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        quota_amount = data['quota_amount']
        expires_in_days = data['expires_in_days']
        count = data.get('count', 1)

        # 验证数据
        if not isinstance(quota_amount, int) or quota_amount <= 0:
            return jsonify({'error': 'quota_amount must be a positive integer'}), 400

        if not isinstance(expires_in_days, int) or expires_in_days <= 0:
            return jsonify({'error': 'expires_in_days must be a positive integer'}), 400

        if not isinstance(count, int) or count <= 0 or count > 100:
            return jsonify({'error': 'count must be between 1 and 100'}), 400

        # 计算过期时间
        expires_at = datetime.utcnow() + timedelta(days=expires_in_days)

        # 批量生成卡密
        created_cards = []
        for _ in range(count):
            # 生成唯一的卡密
            max_attempts = 10
            for attempt in range(max_attempts):
                card_code = RedeemCard.generate_card_code()
                existing_card = RedeemCard.query.filter_by(card_code=card_code).first()
                if not existing_card:
                    break
            else:
                return jsonify({'error': 'Failed to generate unique card code'}), 500

            new_card = RedeemCard(
                card_code=card_code,
                quota_amount=quota_amount,
                expires_at=expires_at
            )
            db.session.add(new_card)
            created_cards.append(new_card)

        db.session.commit()

        # 返回生成的卡密信息（包含完整卡密）
        cards_data = [card.to_dict(include_sensitive=True) for card in created_cards]

        return jsonify({
            'success': True,
            'message': f'Successfully created {count} redeem cards',
            'created_count': len(created_cards),
            'cards': cards_data
        }), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error creating redeem cards: {str(e)}")
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error creating redeem cards: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards/<int:card_id>', methods=['GET'])
@token_required
def get_redeem_card(current_user, card_id):
    """获取单个兑换卡信息"""
    try:
        card = RedeemCard.query.get_or_404(card_id)
        return jsonify({
            'success': True,
            'card': card.to_dict(include_sensitive=True)
        })
    except Exception as e:
        logger.error(f"Error getting redeem card {card_id}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards/<int:card_id>', methods=['DELETE'])
@token_required
def delete_redeem_card(current_user, card_id):
    """删除兑换卡"""
    try:
        card = RedeemCard.query.get_or_404(card_id)

        if card.is_used:
            return jsonify({'error': 'Cannot delete used redeem card'}), 400

        db.session.delete(card)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Redeem card deleted successfully'
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error deleting redeem card {card_id}: {str(e)}")
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error deleting redeem card {card_id}: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards/redeem', methods=['POST'])
@token_required
def redeem_card_by_admin(current_user):
    """管理员代替用户兑换卡密"""
    try:
        data = request.get_json()

        if 'card_code' not in data:
            return jsonify({'error': 'Missing required field: card_code'}), 400

        if 'user_id' not in data:
            return jsonify({'error': 'Missing required field: user_id'}), 400

        card_code = data['card_code'].strip().upper()
        user_id = data['user_id']

        # 查找卡密
        card = RedeemCard.query.filter_by(card_code=card_code).first()
        if not card:
            return jsonify({
                'success': False,
                'error': 'Card code not found',
                'error_type': 'not_found'
            }), 404

        # 查找用户
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                'success': False,
                'error': 'User not found',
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
            'card': card.to_dict(),
            'user': {
                'id': user.id,
                'telegram_id': user.telegram_id,
                'username': user.username,
                'current_quota': user.quota
            }
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error redeeming card: {str(e)}")
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error redeeming card: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards/stats', methods=['GET'])
@token_required
def get_redeem_cards_stats(current_user):
    """获取兑换卡统计信息"""
    try:
        from sqlalchemy import func

        now = datetime.utcnow()

        # 基本统计
        total_cards = RedeemCard.query.count()
        used_cards = RedeemCard.query.filter_by(is_used=True).count()
        expired_cards = RedeemCard.query.filter(RedeemCard.expires_at <= now, RedeemCard.is_used == False).count()
        valid_cards = RedeemCard.query.filter(RedeemCard.expires_at > now, RedeemCard.is_used == False).count()

        # 额度统计
        total_quota_issued = db.session.query(func.sum(RedeemCard.quota_amount)).scalar() or 0
        used_quota = db.session.query(func.sum(RedeemCard.quota_amount)).filter(RedeemCard.is_used == True).scalar() or 0
        remaining_quota = db.session.query(func.sum(RedeemCard.quota_amount)).filter(
            RedeemCard.is_used == False, RedeemCard.expires_at > now
        ).scalar() or 0

        return jsonify({
            'success': True,
            'stats': {
                'total_cards': total_cards,
                'used_cards': used_cards,
                'expired_cards': expired_cards,
                'valid_cards': valid_cards,
                'usage_rate': round((used_cards / total_cards * 100) if total_cards > 0 else 0, 2),
                'quota_stats': {
                    'total_quota_issued': total_quota_issued,
                    'used_quota': used_quota,
                    'remaining_quota': remaining_quota,
                    'expired_quota': total_quota_issued - used_quota - remaining_quota
                }
            }
        })

    except Exception as e:
        logger.error(f"Error getting redeem cards stats: {str(e)}")
        return jsonify({'error': str(e)}), 500

@redeem_cards_bp.route('/redeem-cards/cleanup', methods=['DELETE'])
@token_required
def cleanup_expired_cards(current_user):
    """清理过期的未使用卡密"""
    try:
        now = datetime.utcnow()

        # 查找过期的未使用卡密
        expired_cards = RedeemCard.query.filter(
            RedeemCard.expires_at <= now,
            RedeemCard.is_used == False
        ).all()

        deleted_count = len(expired_cards)

        # 删除过期卡密
        for card in expired_cards:
            db.session.delete(card)

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Successfully cleaned up {deleted_count} expired cards',
            'deleted_count': deleted_count
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"Database error cleaning up expired cards: {str(e)}")
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error cleaning up expired cards: {str(e)}")
        return jsonify({'error': str(e)}), 500