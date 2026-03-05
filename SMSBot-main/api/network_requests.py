from flask import Blueprint, request, jsonify
from datetime import datetime
from models import db, NetworkRequest
from sdk.request_sender import send_request_by_id, send_all_requests, get_available_proxies
from sdk.request_sender import send_all_requests_with_placeholder
from .auth import token_required
from utils.excel_utils import ExcelTemplateGenerator, ExcelParser, create_excel_response
import logging

network_requests_bp = Blueprint('network_requests', __name__)

@network_requests_bp.route('/network-requests', methods=['GET'])
@token_required
def get_network_requests(current_user):
    requests = NetworkRequest.query.all()
    return jsonify([req.to_dict() for req in requests])

@network_requests_bp.route('/network-requests', methods=['POST'])
@token_required
def create_network_request(current_user):
    data = request.get_json()
    new_request = NetworkRequest(
        name=data['name'],
        raw_data=data['raw_data'],
        is_alive=data.get('is_alive', True)
    )
    db.session.add(new_request)
    db.session.commit()
    return jsonify(new_request.to_dict()), 201

@network_requests_bp.route('/network-requests/<int:req_id>', methods=['GET'])
@token_required
def get_network_request(current_user, req_id):
    req = NetworkRequest.query.get_or_404(req_id)
    return jsonify(req.to_dict())

@network_requests_bp.route('/network-requests/<int:req_id>', methods=['PUT'])
@token_required
def update_network_request(current_user, req_id):
    req = NetworkRequest.query.get_or_404(req_id)
    data = request.get_json()

    req.name = data.get('name', req.name)
    req.raw_data = data.get('raw_data', req.raw_data)
    req.is_alive = data.get('is_alive', req.is_alive)
    req.updated_at = datetime.utcnow()

    db.session.commit()
    return jsonify(req.to_dict())

@network_requests_bp.route('/network-requests/<int:req_id>', methods=['DELETE'])
@token_required
def delete_network_request(current_user, req_id):
    req = NetworkRequest.query.get_or_404(req_id)
    db.session.delete(req)
    db.session.commit()
    return jsonify({'message': 'Network request deleted successfully'})

@network_requests_bp.route('/network-requests/<int:req_id>/send', methods=['POST'])
@token_required
def send_single_request(current_user, req_id):
    """发送单个网络请求，支持占位符替换"""
    try:
        # 获取请求参数
        data = request.get_json() or {}
        placeholder_text = data.get('placeholder_text', '')

        # 调用更新后的函数
        result = send_request_by_id(req_id, placeholder_text)

        if result.get('success', False):
            return jsonify({
                'success': True,
                'message': f'Request {req_id} sent successfully',
                'result': result
            })
        else:
            return jsonify({
                'success': False,
                'error': result.get('error', 'Unknown error'),
                'error_type': result.get('error_type', 'unknown'),
                'result': result
            })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to send request: {str(e)}',
            'error_type': 'server_error'
        }), 500

@network_requests_bp.route('/network-requests/send-all', methods=['POST'])
@token_required
def send_all_network_requests(current_user):
    """发送所有网络请求，支持占位符替换"""
    try:
        # 获取请求参数
        data = request.get_json() or {}
        placeholder_text = data.get('placeholder_text', '')

        # 调用支持占位符的函数
        results = send_all_requests_with_placeholder(placeholder_text)

        # 统计结果
        total_requests = len(results)
        successful_requests = sum(1 for r in results if r.get('success', False))
        failed_requests = total_requests - successful_requests
        replaced_requests = sum(1 for r in results if r.get('placeholder_replaced', False))

        # 检查是否有任何请求成功
        if successful_requests > 0:
            message = f'Sent {total_requests} requests: {successful_requests} successful, {failed_requests} failed'
            if replaced_requests > 0:
                message += f', {replaced_requests} with placeholder replacement'

            return jsonify({
                'success': True,
                'message': message,
                'summary': {
                    'total': total_requests,
                    'successful': successful_requests,
                    'failed': failed_requests,
                    'placeholder_replaced': replaced_requests
                },
                'placeholder_text': placeholder_text if placeholder_text else None,
                'results': results
            })
        else:
            return jsonify({
                'success': False,
                'message': f'All {total_requests} requests failed',
                'summary': {
                    'total': total_requests,
                    'successful': successful_requests,
                    'failed': failed_requests,
                    'placeholder_replaced': replaced_requests
                },
                'placeholder_text': placeholder_text if placeholder_text else None,
                'results': results
            })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to send requests: {str(e)}',
            'error_type': 'server_error'
        }), 500

@network_requests_bp.route('/network-requests/proxy-status', methods=['GET'])
@token_required
def get_proxy_status(current_user):
    """获取代理池状态"""
    try:
        # 获取所有代理池，不仅仅是启用的
        from models import ProxyPool
        proxies = ProxyPool.query.order_by(ProxyPool.created_at.desc()).all()
        proxy_status = []

        for proxy in proxies:
            proxy_info = {
                'id': proxy.id,
                'name': proxy.name,
                'host': proxy.host,
                'port': proxy.port,
                'proxy_type': proxy.proxy_type,
                'enabled': proxy.enabled,
                'is_active': proxy.is_active,
                'success_count': proxy.success_count,
                'failure_count': proxy.failure_count,
                'success_rate': proxy.success_rate,
                'response_time': proxy.response_time,
                'last_used': proxy.last_used.isoformat() if proxy.last_used else None
            }
            proxy_status.append(proxy_info)

        return jsonify({
            'success': True,
            'total_proxies': len(proxy_status),
            'enabled_proxies': sum(1 for p in proxy_status if p['enabled']),
            'active_proxies': sum(1 for p in proxy_status if p['is_active']),
            'enabled_and_active': sum(1 for p in proxy_status if p['enabled'] and p['is_active']),
            'proxies': proxy_status
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Failed to get proxy status: {str(e)}',
            'error_type': 'server_error'
        }), 500

@network_requests_bp.route('/network-requests/template', methods=['GET'])
@token_required
def download_network_request_template(current_user):
    """下载网络请求批量导入模板"""
    try:
        template_data = ExcelTemplateGenerator.create_network_request_template()
        return create_excel_response(template_data, "network_request_template.xlsx")
    except Exception as e:
        logging.error(f"Failed to generate network request template: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Failed to generate template: {str(e)}',
            'error_type': 'server_error'
        }), 500

@network_requests_bp.route('/network-requests/batch-import', methods=['POST'])
@token_required
def batch_import_network_requests(current_user):
    """批量导入网络请求"""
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
        requests_data, parse_errors = ExcelParser.parse_network_requests(file_content)

        if parse_errors and not requests_data:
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
            for req_data in requests_data:
                try:
                    # 检查是否存在同名请求
                    existing_request = NetworkRequest.query.filter_by(name=req_data['name']).first()
                    if existing_request:
                        import_errors.append(f"请求 '{req_data['name']}' 已存在，跳过")
                        continue

                    # 创建新请求
                    new_request = NetworkRequest(
                        name=req_data['name'],
                        raw_data=req_data['raw_data'],
                        is_alive=req_data['is_alive']
                    )
                    db.session.add(new_request)
                    imported_count += 1

                except Exception as e:
                    import_errors.append(f"导入请求 '{req_data.get('name', 'Unknown')}' 失败: {str(e)}")

            db.session.commit()

            return jsonify({
                'success': True,
                'message': f'Successfully imported {imported_count} network requests',
                'imported_count': imported_count,
                'total_requests': len(requests_data),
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
        logging.error(f"Batch import error: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Import failed: {str(e)}',
            'error_type': 'server_error'
        }), 500