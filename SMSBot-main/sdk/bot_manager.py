import asyncio
import threading
import logging
from typing import Dict, List, Optional, Any
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from models import TGBot, User, ChatRecord, RedeemCard, db
from sqlalchemy.exc import SQLAlchemyError
from sdk.request_sender import send_all_requests_with_placeholder
import json
import time

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BotManagerException(Exception):
    """Bot管理器异常类"""
    pass

# 全局变量存储运行中的bot实例
running_bots: Dict[int, Dict[str, Any]] = {}

class TelegramBotManager:
    """Telegram Bot管理器"""

    def __init__(self, flask_app):
        self.app = flask_app
        self.bots = {}
        self.threads = {}

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理/start命令"""
        try:
            user = update.effective_user
            chat = update.effective_chat

            # 记录或更新用户信息
            asyncio.create_task(self._save_user_info(user))

            # 获取用户额度信息
            with self.app.app_context():
                try:
                    user_record = User.query.filter_by(telegram_id=user.id).first()
                    current_quota = user_record.quota if user_record else 0
                except Exception as e:
                    logger.error(f"Error fetching user quota for user {user.id}: {e}")
                    current_quota = 0

            # 记录聊天消息
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type='text',
                content='/start',
                is_from_user=True
            ))

            # 发送欢迎消息
            welcome_msg = (
                f"你好 {user.first_name}！欢迎使用SMS Bot！\n\n"
                f"💰 当前额度：{current_quota}\n\n"
                f"可用命令：\n"
                f"/start - 开始使用\n"
                f"/quota - 查看额度信息\n"
                f"/redeem - 兑换卡密获得额度\n"
                f"/run - 开始爆破\n\n"
            )

            sent_message = await context.bot.send_message(
                chat_id=chat.id,
                text=welcome_msg
            )

            # 记录Bot回复
            await self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=sent_message.message_id,
                message_type='text',
                content=welcome_msg,
                is_from_user=False
            )

            logger.info(f"Bot {bot_id} processed /start command for user {user.id}")

        except Exception as e:
            logger.error(f"Error processing /start command for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，处理您的请求时出现了错误。"
                )
            except:
                pass

    async def send_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int, message_text: str = None) -> None:
        """处理/send命令，支持直接传入message_text进行处理"""
        try:
            user = update.effective_user
            chat = update.effective_chat

            # 记录或更新用户信息
            asyncio.create_task(self._save_user_info(user))

            # 获取命令后的参数
            if message_text is None:
                command_text = update.message.text.strip()
                parts = command_text.split(maxsplit=1)
                message_text = parts[1] if len(parts) > 1 else None

            # 记录聊天消息
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type='text',
                content=update.message.text,
                is_from_user=True
            ))

            # 如果没有提供参数，提示用户输入
            if not message_text:
                prompt_msg = "请提供要处理的文本，例如：/send 18118181111"
                sent_message = await context.bot.send_message(
                    chat_id=chat.id,
                    text=prompt_msg
                )

                # 记录Bot回复
                await self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type='text',
                    content=prompt_msg,
                    is_from_user=False
                )
                return

            # 处理提供的文本
            await self._process_message_text(message_text, user, chat, context, bot_id)

            logger.info(f"Bot {bot_id} processed /send command for user {user.id} with text: {message_text}")

        except Exception as e:
            logger.error(f"Error processing /send command for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，处理您的请求时出现了错误。"
                )
            except:
                pass

    async def quota_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理/quota命令 - 查看用户额度"""
        try:
            user = update.effective_user
            chat = update.effective_chat

            # 记录或更新用户信息
            asyncio.create_task(self._save_user_info(user))

            # 记录聊天消息
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type='text',
                content='/quota',
                is_from_user=True
            ))

            # 获取用户额度信息
            with self.app.app_context():
                try:
                    user_record = User.query.filter_by(telegram_id=user.id).first()
                    if user_record:
                        quota_msg = (
                            f"💰 额度信息\n\n"
                            f"当前额度：{user_record.quota}\n"
                            f"用户ID：{user_record.id}\n"
                            f"Telegram ID：{user_record.telegram_id}\n"
                            f"注册时间：{user_record.created_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                            f"💡 发送11位手机号将消耗1个额度\n"
                            f"如需充值请联系管理员"
                        )
                    else:
                        quota_msg = "❌ 未找到您的用户记录，请先发送 /start 初始化账户"
                except Exception as e:
                    logger.error(f"Error fetching quota for user {user.id}: {e}")
                    quota_msg = "❌ 查询额度时出现错误，请稍后重试"

            sent_message = await context.bot.send_message(
                chat_id=chat.id,
                text=quota_msg
            )

            # 记录Bot回复
            await self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=sent_message.message_id,
                message_type='text',
                content=quota_msg,
                is_from_user=False
            )

            logger.info(f"Bot {bot_id} processed /quota command for user {user.id}")

        except Exception as e:
            logger.error(f"Error processing /quota command for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，查询额度时出现了错误。"
                )
            except:
                pass

    async def redeem_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理/redeem命令 - 兑换卡密"""
        try:
            user = update.effective_user
            chat = update.effective_chat

            # 获取用户输入的卡密
            command_text = update.message.text.strip()
            parts = command_text.split(maxsplit=1)

            # 记录或更新用户信息
            asyncio.create_task(self._save_user_info(user))

            # 记录聊天消息
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type='text',
                content=command_text,
                is_from_user=True
            ))

            # 检查是否提供了卡密
            if len(parts) < 2:
                help_msg = (
                    "💳 兑换卡密使用方法：\n\n"
                    "请使用以下格式兑换卡密：\n"
                    "/redeem 您的卡密\n\n"
                    "示例：\n"
                    "/redeem A2B3C4D5E6F7G8H9K2M3N4P5Q6R7S8T9\n\n"
                    "💡 卡密通常为32位字符组成\n"
                    "如需购买卡密，请联系管理员"
                )
                sent_message = await context.bot.send_message(
                    chat_id=chat.id,
                    text=help_msg
                )

                # 记录Bot回复
                await self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type='text',
                    content=help_msg,
                    is_from_user=False
                )
                return

            card_code = parts[1].strip().upper()

            # 验证卡密格式
            if len(card_code) != 32 or not card_code.isalnum():
                error_msg = (
                    "❌ 卡密格式不正确\n\n"
                    "卡密应为32位字母数字组合\n"
                    "请检查后重新输入"
                )
                sent_message = await context.bot.send_message(
                    chat_id=chat.id,
                    text=error_msg
                )

                await self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type='text',
                    content=error_msg,
                    is_from_user=False
                )
                return

            # 执行兑换逻辑
            with self.app.app_context():
                try:
                    # 查找用户记录
                    user_record = User.query.filter_by(telegram_id=user.id).first()
                    if not user_record:
                        error_msg = "❌ 用户记录不存在，请先发送 /start 初始化账户"
                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=error_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        )
                        return

                    # 查找卡密
                    card = RedeemCard.query.filter_by(card_code=card_code).first()
                    if not card:
                        error_msg = (
                            "❌ 卡密不存在或无效\n\n"
                            "请检查卡密是否输入正确\n"
                            "如有疑问请联系管理员"
                        )
                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=error_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        )
                        return

                    # 检查卡密是否已被使用
                    if card.is_used:
                        used_info = ""
                        if card.used_at:
                            used_info = f"使用时间：{card.used_at.strftime('%Y-%m-%d %H:%M:%S')}"

                        error_msg = f"❌ 此卡密已被使用\n\n{used_info}"
                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=error_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        )
                        return

                    # 检查卡密是否过期
                    if not card.is_valid():
                        expire_time = card.expires_at.strftime('%Y-%m-%d %H:%M:%S')
                        error_msg = f"❌ 此卡密已过期\n\n过期时间：{expire_time}"
                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=error_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        )
                        return

                    # 执行兑换
                    old_quota = user_record.quota
                    success, message = card.redeem(user_record)

                    if success:
                        db.session.commit()

                        success_msg = (
                            "🎉 兑换成功！\n\n"
                            f"💰 获得额度：{card.quota_amount}\n"
                            f"📊 原有额度：{old_quota}\n"
                            f"💳 当前额度：{user_record.quota}\n\n"
                            f"✨ 您现在可以发送手机号使用服务了！"
                        )

                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=success_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=success_msg,
                            is_from_user=False
                        )

                        logger.info(f"User {user.id} successfully redeemed card {card_code[:8]}**** for {card.quota_amount} quota")

                    else:
                        error_msg = f"❌ 兑换失败：{message}"
                        sent_message = await context.bot.send_message(
                            chat_id=chat.id,
                            text=error_msg
                        )

                        await self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        )

                except Exception as db_error:
                    logger.error(f"Database error during redemption for user {user.id}: {db_error}")
                    db.session.rollback()

                    error_msg = "❌ 兑换时出现系统错误，请稍后重试"
                    sent_message = await context.bot.send_message(
                        chat_id=chat.id,
                        text=error_msg
                    )

                    await self._save_chat_record(
                        user_id=user.id,
                        bot_id=bot_id,
                        message_id=sent_message.message_id,
                        message_type='text',
                        content=error_msg,
                        is_from_user=False
                    )

            logger.info(f"Bot {bot_id} processed /redeem command for user {user.id}")

        except Exception as e:
            logger.error(f"Error processing /redeem command for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，处理兑换请求时出现了错误。"
                )
            except:
                pass

    async def run_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理/run命令 - 执行所有脚本"""
        try:
            user = update.effective_user
            chat = update.effective_chat

            # 获取命令后的参数
            command_text = update.message.text.strip()
            parts = command_text.split(maxsplit=1)
            txt_param = parts[1] if len(parts) > 1 else None

            # 记录或更新用户信息
            asyncio.create_task(self._save_user_info(user))

            # 记录聊天消息
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type='text',
                content=command_text,
                is_from_user=True
            ))

            # 如果没有提供参数，提示用户输入
            if not txt_param:
                prompt_msg = "请提供手机号码，例如：/run 18122228888"
                sent_message = await context.bot.send_message(
                    chat_id=chat.id,
                    text=prompt_msg
                )

                # 记录Bot回复
                await self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type='text',
                    content=prompt_msg,
                    is_from_user=False
                )
                return

            # 立即回复开始执行
            start_msg = f"🚀 开始轰炸：{txt_param}"
            sent_message = await context.bot.send_message(
                chat_id=chat.id,
                text=start_msg
            )

            # 记录Bot回复
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=sent_message.message_id,
                message_type='text',
                content=start_msg,
                is_from_user=False
            ))

            # 后台执行脚本
            async def run_scripts():
                try:
                    loop = asyncio.get_running_loop()

                    def execute_scripts_in_ctx():
                        with self.app.app_context():
                            from models import Script
                            from sdk.script_executor import ScriptExecutor

                            # 获取所有可执行的脚本
                            scripts = Script.query.filter_by(enabled=True).all()

                            if not scripts:
                                return {'success': True, 'message': '没有可执行的脚本', 'results': []}

                            # 执行脚本
                            executor = ScriptExecutor()
                            results = executor.execute_all_scripts(scripts, txt_param)

                            return {'success': True, 'results': results}

                    result = await loop.run_in_executor(None, execute_scripts_in_ctx)

                    if result['success']:
                        results = result['results']
                        total_scripts = len(results)
                        successful_scripts = sum(1 for r in results if r['execution']['success'])
                        failed_scripts = total_scripts - successful_scripts

                        # 汇总结果
                        summary_msg = (
                            "✅ 脚本执行完成！\n\n"
                            f"📊 执行统计：\n"
                            f"总计：{total_scripts} 个短信\n"
                            f"手机：{txt_param}\n\n"
                        )

                        # 添加详细结果（限制长度）
                        # if total_scripts <= 5:  # 如果脚本数量不多，显示详细信息
                        #     summary_msg += "📋 详细结果：\n"
                        #     for i, result_item in enumerate(results[:5], 1):
                        #         script_name = result_item['script']['name']
                        #         success = result_item['execution']['success']
                        #         status = "✅" if success else "❌"
                        #         summary_msg += f"{status} {i}. {script_name}\n"
                        # else:
                        #     summary_msg += f"💡 执行了 {total_scripts} 个脚本，请通过Web API查看详细结果"

                        sent_result = await context.bot.send_message(
                            chat_id=chat.id,
                            text=summary_msg[:4000]  # Telegram消息长度限制
                        )

                        # 记录Bot回复
                        asyncio.create_task(self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_result.message_id,
                            message_type='text',
                            content=summary_msg,
                            is_from_user=False
                        ))

                        logger.info(f"Bot {bot_id} executed {total_scripts} scripts for user {user.id}: {successful_scripts} successful, {failed_scripts} failed")

                    else:
                        error_msg = f"执行失败：{result.get('message', '未知错误')}"
                        sent_error = await context.bot.send_message(chat_id=chat.id, text=error_msg)

                        asyncio.create_task(self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_error.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        ))

                except Exception as script_error:
                    error_msg = f"❌ 执行脚本时出现错误：{script_error}"
                    logger.exception(f"Error executing scripts for user {user.id}: {script_error}")
                    try:
                        sent_error = await context.bot.send_message(chat_id=chat.id, text=error_msg)
                        asyncio.create_task(self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_error.message_id,
                            message_type='text',
                            content=error_msg,
                            is_from_user=False
                        ))
                    except Exception:
                        pass

            # 后台执行，不阻塞
            asyncio.create_task(run_scripts())

            logger.info(f"Bot {bot_id} processed /run command for user {user.id} with txt: {txt_param}")

        except Exception as e:
            logger.error(f"Error processing /run command for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，处理脚本执行请求时出现了错误。"
                )
            except:
                pass

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理普通消息，不再直接处理message_text，仅记录和简单回复"""
        try:
            user = update.effective_user
            chat = update.effective_chat
            message_text = (update.message.text or "").strip()

            # 记录或更新用户信息（不阻塞）
            asyncio.create_task(self._save_user_info(user))

            # 记录用户消息（不阻塞）
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=update.message.message_id,
                message_type="text",
                content=message_text,
                is_from_user=True,
            ))

            # 普通消息：简单回复，提示用户使用/send命令
            response_msg = f"您发送的消息是：{message_text}\n\n💡 如需处理文本或启动网络请求，请使用命令：\n/send {message_text}"
            sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)

            # 记录Bot回复（不阻塞）
            asyncio.create_task(self._save_chat_record(
                user_id=user.id,
                bot_id=bot_id,
                message_id=sent_message.message_id,
                message_type="text",
                content=response_msg,
                is_from_user=False,
            ))

            logger.info(f"Bot {bot_id} processed message from user {user.id}: {message_text}")

        except Exception as e:
            logger.error(f"Error processing message for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="抱歉，处理您的消息时出现了错误。"
                )
            except Exception:
                pass

    async def _process_message_text(self, message_text: str, user, chat, context: ContextTypes.DEFAULT_TYPE, bot_id: int) -> None:
        """处理具体的消息文本，包含原来handle_message的核心逻辑"""
        try:
            # 检查是否是11位手机号
            if len(message_text) == 11 and message_text.isdigit():
                placeholder_text = message_text.lower()

                # 检查用户额度
                with self.app.app_context():
                    try:
                        user_record = User.query.filter_by(telegram_id=user.id).first()
                        if not user_record:
                            # 用户不存在，创建新用户（额度默认为0）
                            response_msg = "❌ 您还没有额度，请联系管理员充值额度后再使用。"
                            sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)
                            asyncio.create_task(self._save_chat_record(
                                user_id=user.id,
                                bot_id=bot_id,
                                message_id=sent_message.message_id,
                                message_type="text",
                                content=response_msg,
                                is_from_user=False,
                            ))
                            return

                        if not user_record.has_quota():
                            # 额度不足
                            response_msg = f"❌ 您的额度不足（当前额度：{user_record.quota}），请联系管理员充值后再使用。"
                            sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)
                            asyncio.create_task(self._save_chat_record(
                                user_id=user.id,
                                bot_id=bot_id,
                                message_id=sent_message.message_id,
                                message_type="text",
                                content=response_msg,
                                is_from_user=False,
                            ))
                            return

                        # 先扣除额度
                        if not user_record.consume_quota(1):
                            # 这种情况理论上不会发生，但为了安全起见
                            response_msg = "❌ 额度扣除失败，请稍后重试。"
                            sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)
                            asyncio.create_task(self._save_chat_record(
                                user_id=user.id,
                                bot_id=bot_id,
                                message_id=sent_message.message_id,
                                message_type="text",
                                content=response_msg,
                                is_from_user=False,
                            ))
                            return

                        # 保存额度变更
                        db.session.commit()

                        logger.info(f"User {user.id} quota consumed: {user_record.quota + 1} -> {user_record.quota}")

                    except Exception as quota_error:
                        logger.error(f"Error checking/consuming quota for user {user.id}: {quota_error}")
                        response_msg = "❌ 检查额度时出现错误，请稍后重试。"
                        sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)
                        asyncio.create_task(self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_message.message_id,
                            message_type="text",
                            content=response_msg,
                            is_from_user=False,
                        ))
                        return

                # 先立即回复（避免 handler 超时）
                with self.app.app_context():
                    user_record = User.query.filter_by(telegram_id=user.id).first()
                    remaining_quota = user_record.quota if user_record else 0

                response_msg = f"✅ 额度已扣除！检测到手机号，正在启动所有网络请求...\n\n剩余额度：{remaining_quota}"

                sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)

                # 记录Bot回复（不阻塞）
                asyncio.create_task(self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type="text",
                    content=response_msg,
                    is_from_user=False,
                ))

                # 后台任务：执行请求 + 汇总 + 回报（不要在 handler 里 await 长任务）
                async def run_and_report():
                    try:
                        loop = asyncio.get_running_loop()

                        def run_all_requests_in_ctx():
                            # 关键：线程里 push Flask app_context
                            with self.app.app_context():
                                return send_all_requests_with_placeholder(placeholder_text)

                        results = await loop.run_in_executor(None, run_all_requests_in_ctx)

                        total_requests = len(results) if isinstance(results, list) else 0
                        successful_requests = sum(1 for r in (results or []) if isinstance(r, dict) and r.get("success", False))
                        failed_requests = total_requests - successful_requests
                        replaced_requests = sum(1 for r in (results or []) if isinstance(r, dict) and r.get("placeholder_replaced", False))

                        # 获取当前剩余额度
                        with self.app.app_context():
                            user_record = User.query.filter_by(telegram_id=user.id).first()
                            current_quota = user_record.quota if user_record else 0

                        result_msg = (
                            "🎉 网络请求执行完成！\n\n"
                            f"📊 执行统计：\n"
                            f"总计：{total_requests} 个请求\n"
                            f"✅ 成功：{successful_requests} 个\n"
                            f"❌ 失败：{failed_requests} 个\n\n"
                            f"💰 剩余额度：{current_quota}"
                        )

                        if replaced_requests > 0:
                            result_msg += f"\n\n🔄 已替换占位符：{replaced_requests} 个"

                        sent_result = await context.bot.send_message(chat_id=chat.id, text=result_msg)

                        # 记录Bot回复（不阻塞）
                        asyncio.create_task(self._save_chat_record(
                            user_id=user.id,
                            bot_id=bot_id,
                            message_id=sent_result.message_id,
                            message_type="text",
                            content=result_msg,
                            is_from_user=False,
                        ))

                        logger.info(
                            f"Bot {bot_id} executed all network requests for user {user.id}: "
                            f"{successful_requests}/{total_requests} successful, {replaced_requests} with placeholder replacement"
                        )

                    except Exception as req_error:
                        error_msg = f"执行网络请求时出现错误：{req_error}"
                        logger.exception(f"Error executing network requests for user {user.id}: {req_error}")
                        try:
                            sent_error = await context.bot.send_message(chat_id=chat.id, text=error_msg)
                            asyncio.create_task(self._save_chat_record(
                                user_id=user.id,
                                bot_id=bot_id,
                                message_id=sent_error.message_id,
                                message_type="text",
                                content=error_msg,
                                is_from_user=False,
                            ))
                        except Exception:
                            pass

                # 丢后台，不要 await
                asyncio.create_task(run_and_report())

            else:
                # 普通消息：直接回复
                response_msg = f"您发送的消息是：{message_text}\n\n💡 如需启动网络请求，请发送11位手机号"
                sent_message = await context.bot.send_message(chat_id=chat.id, text=response_msg)

                # 记录Bot回复（不阻塞）
                asyncio.create_task(self._save_chat_record(
                    user_id=user.id,
                    bot_id=bot_id,
                    message_id=sent_message.message_id,
                    message_type="text",
                    content=response_msg,
                    is_from_user=False,
                ))

            logger.info(f"Bot {bot_id} processed text for user {user.id}: {message_text}")

        except Exception as e:
            logger.error(f"Error processing message text for bot {bot_id}: {e}")
            try:
                await context.bot.send_message(
                    chat_id=chat.id,
                    text="抱歉，处理您的文本时出现了错误。"
                )
            except Exception:
                pass


    async def _save_user_info(self, telegram_user) -> None:
        def save_user():
            with self.app.app_context():
                try:
                    user = User.query.filter_by(telegram_id=telegram_user.id).first()
                    if user:
                        user.username = telegram_user.username
                        user.first_name = telegram_user.first_name
                        user.last_name = telegram_user.last_name
                        user.language_code = telegram_user.language_code
                        user.is_bot = telegram_user.is_bot
                    else:
                        user = User(
                            telegram_id=telegram_user.id,
                            username=telegram_user.username,
                            first_name=telegram_user.first_name,
                            last_name=telegram_user.last_name,
                            language_code=telegram_user.language_code,
                            is_bot=telegram_user.is_bot,
                            is_active=True
                        )
                        db.session.add(user)

                    db.session.commit()

                except SQLAlchemyError as e:
                    db.session.rollback()
                    logger.error(f"Database error saving user {telegram_user.id}: {e}")
                except Exception as e:
                    logger.error(f"Error saving user {telegram_user.id}: {e}")

        loop = asyncio.get_event_loop()
        await asyncio.wait_for(loop.run_in_executor(None, save_user), timeout=5)

    async def _save_chat_record(self, user_id: int, bot_id: int, message_id: int,
                            message_type: str, content: str, is_from_user: bool) -> None:
        def save_record():
            with self.app.app_context():
                try:
                    user = User.query.filter_by(telegram_id=user_id).first()
                    if not user:
                        logger.error(f"User with telegram_id {user_id} not found")
                        return

                    record = ChatRecord(
                        user_id=user.id,
                        bot_id=bot_id,
                        message_id=message_id,
                        message_type=message_type,
                        content=content,
                        is_from_user=is_from_user
                    )

                    db.session.add(record)
                    db.session.commit()

                except SQLAlchemyError as e:
                    db.session.rollback()
                    logger.error(f"Database error saving chat record: {e}")
                except Exception as e:
                    logger.error(f"Error saving chat record: {e}")

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, save_record)

def _run_bot_thread(bot_data: dict, bot_manager: TelegramBotManager, flask_app):
    """在单独线程中运行bot（Linux 可用：禁用 signals + 线程内优雅停止）"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    bot_id = bot_data["id"]

    try:
        application = Application.builder().token(bot_data["token"]).build()

        # handlers（保持你原来的）
        application.add_handler(CommandHandler(
            "start",
            lambda update, context: bot_manager.start_command(update, context, bot_id)
        ))
        application.add_handler(CommandHandler(
            "send",
            lambda update, context: bot_manager.send_command(update, context, bot_id)
        ))
        application.add_handler(CommandHandler(
            "quota",
            lambda update, context: bot_manager.quota_command(update, context, bot_id)
        ))
        application.add_handler(CommandHandler(
            "redeem",
            lambda update, context: bot_manager.redeem_command(update, context, bot_id)
        ))
        application.add_handler(CommandHandler(
            "run",
            lambda update, context: bot_manager.run_command(update, context, bot_id)
        ))
        application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            lambda update, context: bot_manager.handle_message(update, context, bot_id)
        ))

        # 存运行信息（关键：把 loop 和 stop_event 存起来）
        running_bots[bot_id]["application"] = application
        running_bots[bot_id]["loop"] = loop
        running_bots[bot_id]["stop_event"] = asyncio.Event()
        running_bots[bot_id]["status"] = "running"

        logger.info(
            f"Starting bot {bot_data['name']} (ID: {bot_id}) with token {bot_data['token'][:10]}..."
        )

        async def runner():
            # 手动生命周期：不要在线程里 run_polling()
            await application.initialize()
            await application.start()

            # ✅ 关键：在线程里禁用 signals，否则 Linux set_wakeup_fd 会炸
            await application.updater.start_polling()

            # 等待 stop 信号
            await running_bots[bot_id]["stop_event"].wait()

            # 优雅收尾（都在同一个 loop 内执行）
            try:
                await application.updater.stop()
            except Exception:
                pass
            try:
                await application.stop()
            except Exception:
                pass
            try:
                await application.shutdown()
            except Exception:
                pass

        loop.run_until_complete(runner())

        # 正常退出
        if bot_id in running_bots:
            running_bots[bot_id]["status"] = "stopped"

    except Exception as e:
        logger.error(f"Error running bot {bot_id}: {e}", exc_info=True)
        if bot_id in running_bots:
            running_bots[bot_id]["status"] = "error"
            running_bots[bot_id]["error"] = str(e)

    finally:
        try:
            loop.close()
        except Exception:
            pass


def start_bot(bot_id: int, flask_app) -> Dict[str, Any]:
    """
    API1: 根据储存的bot数据，启动TG bot

    Args:
        bot_id: Bot的数据库ID

    Returns:
        启动结果字典
    """
    try:
        # 检查bot是否已经在运行
        if bot_id in running_bots:
            return {
                'success': False,
                'error': f'Bot {bot_id} is already running',
                'error_type': 'already_running'
            }

        # 从数据库获取bot信息
        bot = TGBot.query.filter_by(id=bot_id).first()

        if not bot:
            return {
                'success': False,
                'error': f'Bot with ID {bot_id} not found',
                'error_type': 'not_found'
            }

        if not bot.is_active:
            return {
                'success': False,
                'error': f'Bot {bot_id} is not active',
                'error_type': 'inactive'
            }

        if not bot.token:
            return {
                'success': False,
                'error': f'Bot {bot_id} has no token',
                'error_type': 'no_token'
            }

        # 准备bot数据
        bot_data = {
            'id': bot.id,
            'name': bot.name,
            'token': bot.token,
            'username': bot.username
        }

        # 初始化运行状态
        running_bots[bot_id] = {
            'bot_data': bot_data,
            'status': 'starting',
            'start_time': asyncio.get_event_loop().time() if asyncio._get_running_loop() else None,
            'thread': None,
            'application': None
        }

        # 创建bot管理器实例
        bot_manager = TelegramBotManager(flask_app)

        # 在新线程中启动bot
        bot_thread = threading.Thread(
            target=_run_bot_thread,
            args=(bot_data, bot_manager, flask_app),
            daemon=True
        )

        running_bots[bot_id]['thread'] = bot_thread
        bot_thread.start()

        logger.info(f"Bot {bot_id} ({bot.name}) startup initiated")

        return {
            'success': True,
            'message': f'Bot {bot.name} (ID: {bot_id}) started successfully',
            'bot_id': bot_id,
            'bot_name': bot.name,
            'bot_username': bot.username
        }

    except SQLAlchemyError as e:
        logger.error(f"Database error when starting bot {bot_id}: {e}")
        return {
            'success': False,
            'error': f'Database error: {str(e)}',
            'error_type': 'database'
        }
    except Exception as e:
        logger.error(f"Unexpected error when starting bot {bot_id}: {e}")
        # 清理运行状态
        if bot_id in running_bots:
            del running_bots[bot_id]
        return {
            'success': False,
            'error': f'Failed to start bot: {str(e)}',
            'error_type': 'unknown'
        }

def get_running_bots() -> Dict[str, Any]:
    """
    API2: 获取已经启动的bot列表

    Returns:
        运行中的bot列表
    """
    try:
        bot_list = []

        for bot_id, bot_info in running_bots.items():
            bot_status = {
                'bot_id': bot_id,
                'bot_name': bot_info['bot_data']['name'],
                'bot_username': bot_info['bot_data'].get('username'),
                'status': bot_info['status'],
                'start_time': bot_info.get('start_time')
            }

            # 添加错误信息（如果有）
            if 'error' in bot_info:
                bot_status['error'] = bot_info['error']

            # 检查线程状态
            if bot_info.get('thread'):
                bot_status['thread_alive'] = bot_info['thread'].is_alive()

            bot_list.append(bot_status)

        return {
            'success': True,
            'running_bots': bot_list,
            'total_count': len(bot_list)
        }

    except Exception as e:
        logger.error(f"Error getting running bots list: {e}")
        return {
            'success': False,
            'error': f'Failed to get running bots: {str(e)}',
            'error_type': 'unknown'
        }

def stop_bot(bot_id: int) -> Dict[str, Any]:
    try:
        if bot_id not in running_bots:
            return {"success": False, "error": f"Bot {bot_id} is not running", "error_type": "not_running"}

        bot_info = running_bots[bot_id]
        bot_name = bot_info["bot_data"]["name"]

        loop = bot_info.get("loop")
        stop_event = bot_info.get("stop_event")

        # 通知线程内退出
        if loop and stop_event:
            loop.call_soon_threadsafe(running_bots[bot_id]["stop_event"].set)
            bot_info["status"] = "stopping"
        else:
            # 如果 bot 还没启动到存 loop 的阶段
            bot_info["status"] = "stopping"

        # 等待线程结束
        th = bot_info.get("thread")
        if th and th.is_alive():
            th.join(timeout=15)

        # 还活着说明没停干净
        if th and th.is_alive():
            return {
                "success": False,
                "error": f"Bot {bot_id} stop timeout (thread still alive)",
                "error_type": "timeout",
            }

        # 移除
        del running_bots[bot_id]

        logger.info(f"Bot {bot_id} ({bot_name}) stopped successfully")
        return {
            "success": True,
            "message": f"Bot {bot_name} (ID: {bot_id}) stopped successfully",
            "bot_id": bot_id,
            "bot_name": bot_name,
        }

    except Exception as e:
        logger.error(f"Unexpected error when stopping bot {bot_id}: {e}", exc_info=True)
        return {"success": False, "error": f"Failed to stop bot: {str(e)}", "error_type": "unknown"}

def stop_all_bots() -> Dict[str, Any]:
    """
    停止所有运行中的bot

    Returns:
        停止结果字典
    """
    try:
        if not running_bots:
            return {
                'success': True,
                'message': 'No bots are running',
                'stopped_count': 0
            }

        stopped_bots = []
        failed_bots = []

        # 复制键列表，避免在迭代时修改字典
        bot_ids = list(running_bots.keys())

        for bot_id in bot_ids:
            result = stop_bot(bot_id)
            if result['success']:
                stopped_bots.append({
                    'bot_id': bot_id,
                    'bot_name': result.get('bot_name', 'Unknown')
                })
            else:
                failed_bots.append({
                    'bot_id': bot_id,
                    'error': result.get('error', 'Unknown error')
                })

        logger.info(f"Stopped {len(stopped_bots)} bots, failed to stop {len(failed_bots)} bots")

        return {
            'success': True,
            'message': f'Stopped {len(stopped_bots)} bots',
            'stopped_bots': stopped_bots,
            'failed_bots': failed_bots,
            'stopped_count': len(stopped_bots),
            'failed_count': len(failed_bots)
        }

    except Exception as e:
        logger.error(f"Error stopping all bots: {e}")
        return {
            'success': False,
            'error': f'Failed to stop all bots: {str(e)}',
            'error_type': 'unknown'
        }