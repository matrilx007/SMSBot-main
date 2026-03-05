from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, ProxyPool
from sqlalchemy.exc import SQLAlchemyError
from .auth import token_required
from utils.excel_utils import ExcelTemplateGenerator, ExcelParser, create_excel_response
import logging

proxy_pools_bp = Blueprint('proxy_pools', __name__)

@proxy_pools_bp.route('/proxy-pools', methods=['GET'])
@token_required
def get_proxy_pools(current_user):
    """获取所有代理池"""
    try:
        is_active = request.args.get('is_active')
        enabled = request.args.get('enabled')
        proxy_type = request.args.get('proxy_type')

        query = ProxyPool.query

        if is_active is not None:
            is_active_bool = is_active.lower() == 'true'
            query = query.filter(ProxyPool.is_active == is_active_bool)

        if enabled is not None:
            enabled_bool = enabled.lower() == 'true'
            query = query.filter(ProxyPool.enabled == enabled_bool)

        if proxy_type:
            query = query.filter(ProxyPool.proxy_type == proxy_type)

        proxies = query.order_by(ProxyPool.created_at.desc()).all()
        return jsonify([proxy.to_dict() for proxy in proxies])

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/<int:proxy_id>', methods=['GET'])
@token_required
def get_proxy_pool(current_user, proxy_id):
    """获取单个代理池"""
    try:
        proxy = ProxyPool.query.get_or_404(proxy_id)
        return jsonify(proxy.to_dict())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools', methods=['POST'])
@token_required
def create_proxy_pool(current_user):
    """创建新的代理池"""
    try:
        data = request.get_json()

        # 验证必需字段
        required_fields = ['name', 'proxy_type', 'host', 'port']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400

        # 验证代理类型
        valid_types = ['http', 'https', 'socks4', 'socks5']
        if data['proxy_type'] not in valid_types:
            return jsonify({'error': f'Invalid proxy_type. Must be one of: {valid_types}'}), 400

        # 验证端口范围
        if not (1 <= data['port'] <= 65535):
            return jsonify({'error': 'Port must be between 1 and 65535'}), 400

        new_proxy = ProxyPool(
            name=data['name'],
            proxy_type=data['proxy_type'],
            host=data['host'],
            port=data['port'],
            username=data.get('username'),
            password=data.get('password'),
            enabled=data.get('enabled', True),
            is_active=data.get('is_active', True)
        )

        db.session.add(new_proxy)
        db.session.commit()
        return jsonify(new_proxy.to_dict()), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/<int:proxy_id>', methods=['PUT'])
@token_required
def update_proxy_pool(current_user, proxy_id):
    """更新代理池"""
    try:
        proxy = ProxyPool.query.get_or_404(proxy_id)
        data = request.get_json()

        # 验证代理类型（如果提供）
        if 'proxy_type' in data:
            valid_types = ['http', 'https', 'socks4', 'socks5']
            if data['proxy_type'] not in valid_types:
                return jsonify({'error': f'Invalid proxy_type. Must be one of: {valid_types}'}), 400

        # 验证端口范围（如果提供）
        if 'port' in data:
            if not (1 <= data['port'] <= 65535):
                return jsonify({'error': 'Port must be between 1 and 65535'}), 400

        # 更新字段
        updatable_fields = ['name', 'proxy_type', 'host', 'port', 'username', 'password', 'enabled', 'is_active']
        for field in updatable_fields:
            if field in data:
                setattr(proxy, field, data[field])

        proxy.updated_at = datetime.utcnow()
        db.session.commit()
        return jsonify(proxy.to_dict())

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/<int:proxy_id>', methods=['DELETE'])
@token_required
def delete_proxy_pool(current_user, proxy_id):
    """删除代理池"""
    try:
        proxy = ProxyPool.query.get_or_404(proxy_id)
        db.session.delete(proxy)
        db.session.commit()
        return jsonify({'message': 'Proxy pool deleted successfully'})

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/<int:proxy_id>/enable', methods=['POST'])
@token_required
def enable_proxy_pool(current_user, proxy_id):
    """启用代理池"""
    try:
        proxy = ProxyPool.query.get_or_404(proxy_id)
        proxy.enabled = True
        proxy.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Proxy pool "{proxy.name}" enabled successfully',
            'proxy': proxy.to_dict()
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/<int:proxy_id>/disable', methods=['POST'])
@token_required
def disable_proxy_pool(current_user, proxy_id):
    """禁用代理池"""
    try:
        proxy = ProxyPool.query.get_or_404(proxy_id)
        proxy.enabled = False
        proxy.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Proxy pool "{proxy.name}" disabled successfully',
            'proxy': proxy.to_dict()
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/bulk-enable', methods=['POST'])
@token_required
def bulk_enable_proxy_pools(current_user):
    """批量启用代理池"""
    try:
        data = request.get_json() or {}
        proxy_ids = data.get('proxy_ids', [])

        if not proxy_ids:
            return jsonify({'error': 'No proxy IDs provided'}), 400

        # 验证proxy_ids是数组
        if not isinstance(proxy_ids, list):
            return jsonify({'error': 'proxy_ids must be an array'}), 400

        updated_proxies = []
        for proxy_id in proxy_ids:
            proxy = ProxyPool.query.get(proxy_id)
            if proxy:
                proxy.enabled = True
                proxy.updated_at = datetime.utcnow()
                updated_proxies.append(proxy)

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Successfully enabled {len(updated_proxies)} proxy pools',
            'updated_count': len(updated_proxies),
            'updated_proxies': [p.to_dict() for p in updated_proxies]
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/bulk-disable', methods=['POST'])
@token_required
def bulk_disable_proxy_pools(current_user):
    """批量禁用代理池"""
    try:
        data = request.get_json() or {}
        proxy_ids = data.get('proxy_ids', [])

        if not proxy_ids:
            return jsonify({'error': 'No proxy IDs provided'}), 400

        # 验证proxy_ids是数组
        if not isinstance(proxy_ids, list):
            return jsonify({'error': 'proxy_ids must be an array'}), 400

        updated_proxies = []
        for proxy_id in proxy_ids:
            proxy = ProxyPool.query.get(proxy_id)
            if proxy:
                proxy.enabled = False
                proxy.updated_at = datetime.utcnow()
                updated_proxies.append(proxy)

        db.session.commit()

        return jsonify({
            'success': True,
            'message': f'Successfully disabled {len(updated_proxies)} proxy pools',
            'updated_count': len(updated_proxies),
            'updated_proxies': [p.to_dict() for p in updated_proxies]
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        return jsonify({'error': f'Database error: {str(e)}'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@proxy_pools_bp.route('/proxy-pools/template', methods=['GET'])
@token_required
def download_proxy_pool_template(current_user):
    """下载代理池批量导入模板"""
    try:
        template_data = ExcelTemplateGenerator.create_proxy_pool_template()
        return create_excel_response(template_data, "proxy_pool_template.xlsx")
    except Exception as e:
        logging.error(f"Failed to generate proxy pool template: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Failed to generate template: {str(e)}',
            'error_type': 'server_error'
        }), 500

@proxy_pools_bp.route('/proxy-pools/batch-import', methods=['POST'])
@token_required
def batch_import_proxy_pools(current_user):
    """批量导入代理池"""
    try:
        # 检查文件是否存在
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'error': 'No file provided',
                'error_type': 'validation_error'
            }), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({
                'success': False,
                'error': 'No file selected',
                'error_type': 'validation_error'
            }), 400

        # 检查文件格式
        if not file.filename.lower().endswith(('.xlsx', '.xls')):
            return jsonify({
                'success': False,
                'error': 'Only Excel files (.xlsx, .xls) are supported',
                'error_type': 'validation_error'
            }), 400

        # 解析文件
        file_content = file.read()
        proxies_data, parse_errors = ExcelParser.parse_proxy_pools(file_content)

        if parse_errors and not proxies_data:
            return jsonify({
                'success': False,
                'error': 'File parsing failed',
                'error_type': 'parsing_error',
                'parse_errors': parse_errors
            }), 400

        # 导入到数据库
        imported_count = 0
        import_errors = []

        try:
            for proxy_data in proxies_data:
                try:
                    # 检查是否存在同名代理
                    existing_proxy = ProxyPool.query.filter_by(name=proxy_data['name']).first()
                    if existing_proxy:
                        import_errors.append(f"代理 '{proxy_data['name']}' 已存在，跳过")
                        continue

                    # 检查是否存在相同的host:port组合
                    existing_host_port = ProxyPool.query.filter_by(
                        host=proxy_data['host'],
                        port=proxy_data['port']
                    ).first()
                    if existing_host_port:
                        import_errors.append(f"代理 {proxy_data['host']}:{proxy_data['port']} 已存在，跳过")
                        continue

                    # 创建新代理
                    new_proxy = ProxyPool(
                        name=proxy_data['name'],
                        proxy_type=proxy_data['type'],
                        host=proxy_data['host'],
                        port=proxy_data['port'],
                        username=proxy_data.get('username'),
                        password=proxy_data.get('password'),
                        enabled=proxy_data['enabled'],
                        is_active=True
                    )
                    db.session.add(new_proxy)
                    imported_count += 1

                except Exception as e:
                    import_errors.append(f"导入代理 '{proxy_data.get('name', 'Unknown')}' 失败: {str(e)}")

            db.session.commit()

            return jsonify({
                'success': True,
                'message': f'Successfully imported {imported_count} proxy pools',
                'imported_count': imported_count,
                'total_proxies': len(proxies_data),
                'parse_errors': parse_errors if parse_errors else [],
                'import_errors': import_errors if import_errors else []
            })

        except Exception as e:
            db.session.rollback()
            return jsonify({
                'success': False,
                'error': f'Database import failed: {str(e)}',
                'error_type': 'database_error',
                'imported_count': 0,
                'parse_errors': parse_errors if parse_errors else [],
                'import_errors': import_errors
            }), 500

    except Exception as e:
        logging.error(f"Proxy batch import error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Import failed: {str(e)}',
            'error_type': 'server_error'
        }), 500