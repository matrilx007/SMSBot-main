import subprocess
import sys
import traceback
import logging
from datetime import datetime
from models import db
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

class ScriptExecutor:
    """脚本执行器，用于安全地执行Python脚本"""

    def __init__(self):
        self.timeout = 300  # 5分钟超时

    def execute_script(self, script, txt_param=None):
        """
        执行单个脚本

        Args:
            script: Script模型实例
            txt_param: 要替换{{txt}}占位符的参数

        Returns:
            tuple: (success: bool, output: str, error: str)
        """
        try:
            logger.info(f"开始执行脚本: {script.name} (ID: {script.id}), txt参数: {txt_param}")

            # 检查脚本是否可执行
            if not script.can_execute():
                error_msg = "脚本不可执行（未启用）"
                logger.warning(f"脚本执行被拒绝: {script.name} - {error_msg}")
                return False, "", error_msg

            # 替换脚本内容中的{{txt}}占位符
            script_content = script.content
            if txt_param is not None:
                script_content = script_content.replace('{{txt}}', str(txt_param))
                logger.info(f"替换占位符: {{txt}} -> {txt_param}")

            # 执行脚本
            success, output, error = self._run_python_script(script_content)

            # 更新脚本的最后输出
            try:
                script.last_output = output if success else error
                script.updated_at = datetime.utcnow()
                if error:
                    script.is_available = False
                else:
                    script.is_available = True
                db.session.commit()
                logger.info(f"更新脚本输出成功: {script.name}")
            except SQLAlchemyError as e:
                logger.error(f"更新脚本输出失败: {script.name} - {e}")
                db.session.rollback()

            if success:
                logger.info(f"脚本执行成功: {script.name}")
            else:
                logger.error(f"脚本执行失败: {script.name} - {error}")

            return success, output, error

        except Exception as e:
            error_msg = f"执行脚本时发生异常: {str(e)}"
            logger.error(f"脚本执行异常: {script.name} - {error_msg}")
            return False, "", error_msg

    def execute_all_scripts(self, scripts, txt_param=None):
        """
        批量执行多个脚本

        Args:
            scripts: Script模型实例列表
            txt_param: 要替换{{txt}}占位符的参数

        Returns:
            list: 执行结果列表，每个元素包含脚本信息和执行结果
        """
        results = []

        logger.info(f"开始批量执行脚本，共 {len(scripts)} 个脚本, txt参数: {txt_param}")

        for script in scripts:
            try:
                success, output, error = self.execute_script(script, txt_param)

                result = {
                    'script': {
                        'id': script.id,
                        'name': script.name,
                        'enabled': script.enabled,
                        'is_available': script.is_available
                    },
                    'execution': {
                        'success': success,
                        'output': output,
                        'error': error,
                        'txt_param': txt_param,
                        'executed_at': datetime.utcnow().isoformat()
                    }
                }

                results.append(result)

            except Exception as e:
                logger.error(f"批量执行中处理脚本 {script.name} 时发生异常: {e}")

                result = {
                    'script': {
                        'id': script.id,
                        'name': script.name,
                        'enabled': script.enabled,
                        'is_available': script.is_available
                    },
                    'execution': {
                        'success': False,
                        'output': "",
                        'error': f"处理脚本时发生异常: {str(e)}",
                        'txt_param': txt_param,
                        'executed_at': datetime.utcnow().isoformat()
                    }
                }

                results.append(result)

        logger.info(f"批量执行完成，成功: {sum(1 for r in results if r['execution']['success'])} 个，失败: {sum(1 for r in results if not r['execution']['success'])} 个")

        return results

    def _run_python_script(self, script_content):
        try:
            import subprocess
            import tempfile

            # 1️⃣ 写入临时文件
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".py",
                delete=False,
                encoding="utf-8"
            ) as f:
                f.write(script_content)
                script_path = f.name

            # 2️⃣ 运行脚本（不限制）
            proc = subprocess.run(
                [sys.executable, script_path],
                capture_output=True,
                text=True,
                timeout=None  # 👈 不设超时
            )

            success = proc.returncode == 0
            output = proc.stdout
            error = proc.stderr

            return success, output, error

        except Exception as e:
            return False, "", f"{e}\n{traceback.format_exc()}"



    def validate_script(self, script_content):
        """
        验证脚本语法是否正确

        Args:
            script_content: Python脚本内容

        Returns:
            tuple: (is_valid: bool, error_message: str)
        """
        try:
            compile(script_content, '<script>', 'exec')
            return True, ""
        except SyntaxError as e:
            error_msg = f"语法错误 (第 {e.lineno} 行): {e.msg}"
            return False, error_msg
        except Exception as e:
            error_msg = f"编译错误: {str(e)}"
            return False, error_msg