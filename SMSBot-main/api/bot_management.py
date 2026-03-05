from flask import Blueprint, request, jsonify, current_app
from sdk import start_bot, get_running_bots, stop_bot, stop_all_bots
from .auth import token_required

bot_management_bp = Blueprint('bot_management', __name__)

@bot_management_bp.route('/bots/start', methods=['POST'])
@token_required
def start_telegram_bot(current_user):
    """
    API1: 启动TG Bot
    """
    try:
        data = request.get_json()

        if not data or 'bot_id' not in data:
            return jsonify({
                'success': False,
                'error': 'bot_id is required',
                'error_type': 'missing_parameter'
            }), 400

        bot_id = data['bot_id']

        if not isinstance(bot_id, int) or bot_id <= 0:
            return jsonify({
                'success': False,
                'error': 'bot_id must be a positive integer',
                'error_type': 'invalid_parameter'
            }), 400

        # 调用SDK启动bot
        result = start_bot(bot_id, current_app._get_current_object())

        if result['success']:
            return jsonify(result), 200
        else:
            status_code = 404 if result.get('error_type') == 'not_found' else 400
            return jsonify(result), status_code

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}',
            'error_type': 'server_error'
        }), 500

@bot_management_bp.route('/bots/running', methods=['GET'])
@token_required
def get_running_telegram_bots(current_user):
    """
    API2: 获取已经启动的bot列表
    """
    try:
        # 调用SDK获取运行中的bot列表
        result = get_running_bots()

        if result['success']:
            return jsonify(result), 200
        else:
            return jsonify(result), 500

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}',
            'error_type': 'server_error'
        }), 500

@bot_management_bp.route('/bots/stop', methods=['POST'])
@token_required
def stop_telegram_bot(current_user):
    """
    API3: 停止bot
    """
    try:
        data = request.get_json()

        if not data or 'bot_id' not in data:
            return jsonify({
                'success': False,
                'error': 'bot_id is required',
                'error_type': 'missing_parameter'
            }), 400

        bot_id = data['bot_id']

        if not isinstance(bot_id, int) or bot_id <= 0:
            return jsonify({
                'success': False,
                'error': 'bot_id must be a positive integer',
                'error_type': 'invalid_parameter'
            }), 400

        # 调用SDK停止bot
        result = stop_bot(bot_id)

        if result['success']:
            return jsonify(result), 200
        else:
            status_code = 404 if result.get('error_type') == 'not_running' else 400
            return jsonify(result), status_code

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}',
            'error_type': 'server_error'
        }), 500

@bot_management_bp.route('/bots/stop-all', methods=['POST'])
@token_required
def stop_all_telegram_bots(current_user):
    """
    额外功能: 停止所有bot
    """
    try:
        # 调用SDK停止所有bot
        result = stop_all_bots()

        return jsonify(result), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}',
            'error_type': 'server_error'
        }), 500

@bot_management_bp.route('/bots/status/<int:bot_id>', methods=['GET'])
@token_required
def get_bot_status(current_user, bot_id):
    """
    额外功能: 获取特定bot的状态
    """
    try:
        # 获取运行中的bot列表
        result = get_running_bots()

        if not result['success']:
            return jsonify(result), 500

        # 查找特定bot
        bot_status = None
        for bot in result['running_bots']:
            if bot['bot_id'] == bot_id:
                bot_status = bot
                break

        if bot_status:
            return jsonify({
                'success': True,
                'bot_status': bot_status
            }), 200
        else:
            return jsonify({
                'success': False,
                'error': f'Bot {bot_id} is not running',
                'error_type': 'not_running'
            }), 404

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}',
            'error_type': 'server_error'
        }), 500