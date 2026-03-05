from datetime import datetime
from . import db

class NetworkRequest(db.Model):
    __tablename__ = 'network_requests'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)
    raw_data = db.Column(db.Text, nullable=False)
    last_response = db.Column(db.Text, nullable=True)
    is_alive = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'raw_data': self.raw_data,
            'last_response': self.last_response,
            'is_alive': self.is_alive,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class TGBot(db.Model):
    __tablename__ = 'tg_bots'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)
    token = db.Column(db.String(500), nullable=False)
    username = db.Column(db.String(255), nullable=True)
    description = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'token': self.token,
            'username': self.username,
            'description': self.description,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class ProxyPool(db.Model):
    __tablename__ = 'proxy_pools'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)
    proxy_type = db.Column(db.String(20), nullable=False)  # http, https, socks4, socks5
    host = db.Column(db.String(255), nullable=False)
    port = db.Column(db.Integer, nullable=False)
    username = db.Column(db.String(255), nullable=True)
    password = db.Column(db.String(255), nullable=True)
    enabled = db.Column(db.Boolean, default=True)  # 是否启用该代理池
    is_active = db.Column(db.Boolean, default=True)  # 代理是否可用（动态检测）
    last_used = db.Column(db.DateTime, nullable=True)
    success_count = db.Column(db.Integer, default=0)
    failure_count = db.Column(db.Integer, default=0)
    response_time = db.Column(db.Float, nullable=True)  # 平均响应时间(秒)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'proxy_type': self.proxy_type,
            'host': self.host,
            'port': self.port,
            'username': self.username,
            'password': self.password,
            'enabled': self.enabled,
            'is_active': self.is_active,
            'last_used': self.last_used.isoformat() if self.last_used else None,
            'success_count': self.success_count,
            'failure_count': self.failure_count,
            'response_time': self.response_time,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    @property
    def proxy_url(self):
        """生成代理URL"""
        if self.username and self.password:
            return f"{self.proxy_type}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.proxy_type}://{self.host}:{self.port}"

    @property
    def success_rate(self):
        """计算成功率"""
        total = self.success_count + self.failure_count
        if total == 0:
            return 0.0
        return round((self.success_count / total) * 100, 2)

class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    telegram_id = db.Column(db.BigInteger, unique=True, nullable=False)
    username = db.Column(db.String(255), nullable=True)
    first_name = db.Column(db.String(255), nullable=True)
    last_name = db.Column(db.String(255), nullable=True)
    language_code = db.Column(db.String(10), nullable=True)
    is_bot = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    quota = db.Column(db.Integer, default=0, nullable=False)  # 用户额度，默认为0
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'telegram_id': self.telegram_id,
            'username': self.username,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'language_code': self.language_code,
            'is_bot': self.is_bot,
            'is_active': self.is_active,
            'quota': self.quota,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def has_quota(self):
        """检查用户是否有足够的额度"""
        return self.quota > 0

    def consume_quota(self, amount=1):
        """消费额度，返回是否成功"""
        if self.quota >= amount:
            self.quota -= amount
            self.updated_at = datetime.utcnow()
            return True
        return False

    def add_quota(self, amount):
        """增加额度"""
        self.quota += amount
        self.updated_at = datetime.utcnow()
        return self.quota

class ChatRecord(db.Model):
    __tablename__ = 'chat_records'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    bot_id = db.Column(db.Integer, db.ForeignKey('tg_bots.id'), nullable=False)
    message_id = db.Column(db.BigInteger, nullable=True)
    message_type = db.Column(db.String(50), nullable=False)  # text, photo, voice, etc.
    content = db.Column(db.Text, nullable=False)
    is_from_user = db.Column(db.Boolean, nullable=False)  # True: 用户发送, False: Bot回复
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='chat_records')
    bot = db.relationship('TGBot', backref='chat_records')

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'bot_id': self.bot_id,
            'message_id': self.message_id,
            'message_type': self.message_type,
            'content': self.content,
            'is_from_user': self.is_from_user,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class RedeemCard(db.Model):
    __tablename__ = 'redeem_cards'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    card_code = db.Column(db.String(32), unique=True, nullable=False)  # 卡密内容，32位随机字符串
    quota_amount = db.Column(db.Integer, nullable=False)  # 额度数量
    expires_at = db.Column(db.DateTime, nullable=False)  # 过期时间
    is_used = db.Column(db.Boolean, default=False, nullable=False)  # 是否被使用
    used_by_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # 使用者用户ID
    used_at = db.Column(db.DateTime, nullable=True)  # 使用时间
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 关联关系
    used_by_user = db.relationship('User', backref='redeemed_cards')

    def to_dict(self, include_sensitive=False):
        """
        转换为字典格式
        Args:
            include_sensitive: 是否包含敏感信息（如完整卡密），默认False
        """
        result = {
            'id': self.id,
            'quota_amount': self.quota_amount,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'is_used': self.is_used,
            'used_by_user_id': self.used_by_user_id,
            'used_at': self.used_at.isoformat() if self.used_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

        if include_sensitive:
            result['card_code'] = self.card_code
        else:
            # 只显示卡密的前4位和后4位
            result['card_code_masked'] = f"{self.card_code[:4]}****{self.card_code[-4:]}" if len(self.card_code) >= 8 else "****"

        return result

    def is_valid(self):
        """检查卡密是否有效（未使用且未过期）"""
        from datetime import datetime
        return not self.is_used and self.expires_at > datetime.utcnow()

    def redeem(self, user):
        """兑换卡密"""
        if not self.is_valid():
            return False, "卡密无效或已过期"

        if self.is_used:
            return False, "卡密已被使用"

        # 给用户增加额度
        user.add_quota(self.quota_amount)

        # 标记卡密为已使用
        self.is_used = True
        self.used_by_user_id = user.id
        self.used_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

        return True, f"成功兑换 {self.quota_amount} 额度"

    @staticmethod
    def generate_card_code():
        """生成32位随机卡密"""
        import secrets
        import string

        # 使用大小写字母和数字，排除容易混淆的字符
        alphabet = string.ascii_uppercase + string.digits
        alphabet = alphabet.replace('0', '').replace('O', '').replace('1', '').replace('I', '').replace('L', '')

        return ''.join(secrets.choice(alphabet) for _ in range(32))

class Script(db.Model):
    __tablename__ = 'scripts'

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(255), nullable=False)  # 脚本名称
    content = db.Column(db.Text, nullable=False)  # 脚本内容
    is_available = db.Column(db.Boolean, default=True)  # 是否可用
    enabled = db.Column(db.Boolean, default=True)  # 是否启用
    last_output = db.Column(db.Text, nullable=True)  # 上一次输出的内容
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'content': self.content,
            'is_available': self.is_available,
            'enabled': self.enabled,
            'last_output': self.last_output,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

    def can_execute(self):
        """检查脚本是否可以执行"""
        return self.enabled