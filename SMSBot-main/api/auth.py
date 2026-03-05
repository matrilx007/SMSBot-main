from flask import Blueprint, request, jsonify, current_app
import jwt
from datetime import datetime, timedelta
from functools import wraps

auth_bp = Blueprint('auth', __name__)

# 硬编码的用户凭据
ADMIN_USER = {
    'username': 'caixukun',
    'password': 'caixukunbieganmao'
}

# JWT密钥，生产环境中应该使用环境变量
JWT_SECRET_KEY = 'smsbot-jwt-secret-key-change-in-production'
JWT_ALGORITHM = 'HS256'

def generate_token(username):
    """生成JWT token"""
    payload = {
        'username': username,
        'exp': datetime.utcnow() + timedelta(hours=24),  # 24小时过期
        'iat': datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

def verify_token(token):
    """验证JWT token"""
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload['username']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def token_required(f):
    """装饰器：要求API携带有效的JWT token"""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        auth_header = request.headers.get('Authorization')

        if auth_header:
            try:
                # Bearer <token> 格式
                token = auth_header.split(" ")[1]
            except IndexError:
                return jsonify({
                    'success': False,
                    'error': 'Invalid authorization header format',
                    'error_type': 'invalid_token'
                }), 401

        if not token:
            return jsonify({
                'success': False,
                'error': 'Token is missing',
                'error_type': 'missing_token'
            }), 401

        username = verify_token(token)
        if username is None:
            return jsonify({
                'success': False,
                'error': 'Token is invalid or expired',
                'error_type': 'invalid_token'
            }), 401

        # 将用户名传递给视图函数
        return f(current_user=username, *args, **kwargs)

    return decorated

@auth_bp.route('/login', methods=['POST'])
def login():
    """用户登录接口"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'Request must contain JSON data',
                'error_type': 'missing_data'
            }), 400

        username = data.get('username')
        password = data.get('password')

        if not username or not password:
            return jsonify({
                'success': False,
                'error': 'Username and password are required',
                'error_type': 'missing_parameter'
            }), 400

        # 验证用户凭据
        if username == ADMIN_USER['username'] and password == ADMIN_USER['password']:
            token = generate_token(username)
            return jsonify({
                'success': True,
                'message': 'Login successful',
                'token': token,
                'expires_in': 24 * 3600,  # 24小时，单位：秒
                'user': {
                    'username': username
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Invalid username or password',
                'error_type': 'invalid_credentials'
            }), 401

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e),
            'error_type': 'server_error'
        }), 500

@auth_bp.route('/verify', methods=['GET'])
@token_required
def verify(current_user):
    """验证token是否有效"""
    return jsonify({
        'success': True,
        'message': 'Token is valid',
        'user': {
            'username': current_user
        }
    })

@auth_bp.route('/logout', methods=['POST'])
@token_required
def logout(current_user):
    """用户登出接口（实际上JWT无法真正登出，只能等待过期）"""
    return jsonify({
        'success': True,
        'message': 'Logout successful. Token will expire after 24 hours.',
        'user': {
            'username': current_user
        }
    })