from flask import Flask, jsonify
from flask_cors import CORS
import os

app = Flask(__name__)
CORS(app)

# 数据库配置
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:root@localhost/smsbot'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['JSON_AS_ASCII'] = False

# 初始化数据库
from models import db
db.init_app(app)

# 注册API蓝图
from api import register_api_blueprints
register_api_blueprints(app)

# 导入认证装饰器
from api.auth import token_required

# 初始化数据库
@app.route('/api/init-db', methods=['POST'])
@token_required
def init_database(current_user):
    try:
        db.create_all()
        return jsonify({'message': 'Database initialized successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)