from flask import Blueprint, request, jsonify
from models import db, Script
from sqlalchemy.exc import SQLAlchemyError
from .auth import token_required
import logging

logger = logging.getLogger(__name__)

scripts_bp = Blueprint('scripts', __name__)

@scripts_bp.route('/scripts', methods=['GET'])
@token_required
def get_scripts(current_user):
    """获取所有脚本"""
    try:
        # 查询参数
        enabled = request.args.get('enabled')
        is_available = request.args.get('is_available')
        page = int(request.args.get('page', 1))
        per_page = min(int(request.args.get('per_page', 20)), 100)

        query = Script.query

        # 过滤条件
        if enabled is not None:
            enabled_bool = enabled.lower() == 'true'
            query = query.filter(Script.enabled == enabled_bool)

        if is_available is not None:
            is_available_bool = is_available.lower() == 'true'
            query = query.filter(Script.is_available == is_available_bool)

        # 分页
        paginated = query.order_by(Script.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )

        scripts = [script.to_dict() for script in paginated.items]

        return jsonify({
            'success': True,
            'scripts': scripts,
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
        logger.error(f"获取脚本列表失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts/<int:script_id>', methods=['GET'])
@token_required
def get_script(current_user, script_id):
    """获取单个脚本详情"""
    try:
        script = Script.query.get(script_id)
        if not script:
            return jsonify({
                'success': False,
                'error': 'script_not_found',
                'message': '脚本未找到'
            }), 404

        return jsonify({
            'success': True,
            'script': script.to_dict()
        })

    except Exception as e:
        logger.error(f"获取脚本详情失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts', methods=['POST'])
@token_required
def create_script(current_user):
    """创建新脚本"""
    try:
        data = request.get_json()

        # 验证必需字段
        if not data:
            return jsonify({
                'success': False,
                'error': 'invalid_data',
                'message': '请求数据无效'
            }), 400

        name = data.get('name', '').strip()
        content = data.get('content', '').strip()

        if not name:
            return jsonify({
                'success': False,
                'error': 'missing_name',
                'message': '脚本名称不能为空'
            }), 400

        if not content:
            return jsonify({
                'success': False,
                'error': 'missing_content',
                'message': '脚本内容不能为空'
            }), 400

        # 检查脚本名称是否已存在
        existing_script = Script.query.filter_by(name=name).first()
        if existing_script:
            return jsonify({
                'success': False,
                'error': 'name_exists',
                'message': '脚本名称已存在'
            }), 400

        # 创建新脚本
        script = Script(
            name=name,
            content=content,
            is_available=data.get('is_available', True),
            enabled=data.get('enabled', True)
        )

        db.session.add(script)
        db.session.commit()

        logger.info(f"创建脚本成功: {script.name}")
        return jsonify({
            'success': True,
            'message': '脚本创建成功',
            'script': script.to_dict()
        }), 201

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"数据库错误: {e}")
        return jsonify({
            'success': False,
            'error': 'database_error',
            'message': '数据库操作失败'
        }), 500

    except Exception as e:
        db.session.rollback()
        logger.error(f"创建脚本失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts/<int:script_id>', methods=['PUT'])
@token_required
def update_script(current_user, script_id):
    """更新脚本"""
    try:
        script = Script.query.get(script_id)
        if not script:
            return jsonify({
                'success': False,
                'error': 'script_not_found',
                'message': '脚本未找到'
            }), 404

        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'invalid_data',
                'message': '请求数据无效'
            }), 400

        # 更新字段
        if 'name' in data:
            name = data['name'].strip()
            if not name:
                return jsonify({
                    'success': False,
                    'error': 'invalid_name',
                    'message': '脚本名称不能为空'
                }), 400

            # 检查名称是否与其他脚本冲突
            existing_script = Script.query.filter(
                Script.name == name,
                Script.id != script_id
            ).first()
            if existing_script:
                return jsonify({
                    'success': False,
                    'error': 'name_exists',
                    'message': '脚本名称已存在'
                }), 400

            script.name = name

        if 'content' in data:
            content = data['content'].strip()
            if not content:
                return jsonify({
                    'success': False,
                    'error': 'invalid_content',
                    'message': '脚本内容不能为空'
                }), 400
            script.content = content

        if 'is_available' in data:
            script.is_available = bool(data['is_available'])

        if 'enabled' in data:
            script.enabled = bool(data['enabled'])

        db.session.commit()

        logger.info(f"更新脚本成功: {script.name}")
        return jsonify({
            'success': True,
            'message': '脚本更新成功',
            'script': script.to_dict()
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"数据库错误: {e}")
        return jsonify({
            'success': False,
            'error': 'database_error',
            'message': '数据库操作失败'
        }), 500

    except Exception as e:
        db.session.rollback()
        logger.error(f"更新脚本失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts/<int:script_id>', methods=['DELETE'])
@token_required
def delete_script(current_user, script_id):
    """删除脚本"""
    try:
        script = Script.query.get(script_id)
        if not script:
            return jsonify({
                'success': False,
                'error': 'script_not_found',
                'message': '脚本未找到'
            }), 404

        script_name = script.name
        db.session.delete(script)
        db.session.commit()

        logger.info(f"删除脚本成功: {script_name}")
        return jsonify({
            'success': True,
            'message': '脚本删除成功'
        })

    except SQLAlchemyError as e:
        db.session.rollback()
        logger.error(f"数据库错误: {e}")
        return jsonify({
            'success': False,
            'error': 'database_error',
            'message': '数据库操作失败'
        }), 500

    except Exception as e:
        db.session.rollback()
        logger.error(f"删除脚本失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts/<int:script_id>/execute', methods=['POST'])
@token_required
def execute_single_script(current_user, script_id):
    """执行单个脚本，需要txt参数"""
    try:
        data = request.get_json() or {}
        txt_param = data.get('txt')

        # 检查是否提供txt参数
        if txt_param is None:
            return jsonify({
                'success': False,
                'error': 'missing_txt_param',
                'message': 'txt参数为必需参数'
            }), 200

        script = Script.query.get(script_id)
        if not script:
            return jsonify({
                'success': False,
                'error': 'script_not_found',
                'message': '脚本未找到'
            }), 404

        if not script.can_execute():
            return jsonify({
                'success': False,
                'error': 'script_not_executable',
                'message': '脚本不可执行（未启用）'
            }), 400

        # 使用SDK执行脚本
        from sdk.script_executor import ScriptExecutor

        executor = ScriptExecutor()
        success, output, error = executor.execute_script(script, txt_param)

        if success:
            return jsonify({
                'success': True,
                'message': '脚本执行成功',
                'output': output,
                'txt_param': txt_param,
                'script': {
                    'id': script.id,
                    'name': script.name,
                    'last_output': script.last_output
                }
            })
        else:
            return jsonify({
                'success': False,
                'error': 'execution_failed',
                'message': '脚本执行失败',
                'error_detail': error,
                'txt_param': txt_param
            }), 400

    except Exception as e:
        logger.error(f"执行脚本失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500

@scripts_bp.route('/scripts/execute-all', methods=['POST'])
@token_required
def execute_all_scripts(current_user):
    """执行所有可用的脚本，需要txt参数"""
    try:
        data = request.get_json() or {}
        txt_param = data.get('txt')

        # 检查是否提供txt参数
        if txt_param is None:
            return jsonify({
                'success': False,
                'error': 'missing_txt_param',
                'message': 'txt参数为必需参数'
            }), 200

        # 查询所有可执行的脚本
        scripts = Script.query.filter_by(
            enabled=True
        ).all()

        if not scripts:
            return jsonify({
                'success': True,
                'message': '没有可执行的脚本',
                'txt_param': txt_param,
                'results': []
            })

        # 使用SDK批量执行脚本
        from sdk.script_executor import ScriptExecutor

        executor = ScriptExecutor()
        results = executor.execute_all_scripts(scripts, txt_param)

        return jsonify({
            'success': True,
            'message': f'批量执行完成，共执行 {len(results)} 个脚本',
            'txt_param': txt_param,
            'results': results
        })

    except Exception as e:
        logger.error(f"批量执行脚本失败: {e}")
        return jsonify({
            'success': False,
            'error': 'internal_error',
            'message': str(e)
        }), 500