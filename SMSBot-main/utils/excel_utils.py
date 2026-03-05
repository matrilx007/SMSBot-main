from flask import Flask, Response, jsonify
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import io
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class ExcelTemplateGenerator:
    """Excel模板生成器"""

    @staticmethod
    def create_network_request_template() -> bytes:
        """创建网络请求批量导入模板"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "网络请求模板"

        # 设置表头
        headers = ["名称", "请求数据"]
        ws.append(headers)

        # 设置表头样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # 添加示例数据
        example_data = [
            ["示例API请求", "POST /api/example HTTP/1.1\nHost: example.com\nContent-Type: application/json\n\n{\"phone\": \"{{txt}}\", \"message\": \"Hello\"}"],
            ["查询用户信息", "GET /api/user/{{txt}} HTTP/1.1\nHost: api.example.com\nAuthorization: Bearer token123"]
        ]

        for row_data in example_data:
            ws.append(row_data)

        # 调整列宽
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 80

        # 设置文本换行
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                if cell.column == 2:  # 请求数据列
                    cell.alignment = Alignment(wrap_text=True, vertical="top")

        # 添加说明
        ws.append([])
        ws.append(["说明："])
        ws.append(["1. 名称：网络请求的名称，必填"])
        ws.append(["2. 请求数据：完整的HTTP请求数据，支持{{txt}}占位符"])
        ws.append(["3. {{txt}}占位符会在实际请求时被替换为实际数据"])
        ws.append(["4. 请求数据应包含完整的HTTP头部和请求体"])

        # 保存到内存
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()

    @staticmethod
    def create_proxy_pool_template() -> bytes:
        """创建代理池批量导入模板"""
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "代理池模板"

        # 设置表头
        headers = ["名称", "类型", "主机", "端口", "用户名", "密码", "是否启用"]
        ws.append(headers)

        # 设置表头样式
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        for col_num, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # 添加示例数据
        example_data = [
            ["代理1", "HTTP", "192.168.1.100", 8080, "user1", "pass1", "TRUE"],
            ["代理2", "HTTPS", "192.168.1.101", 8443, "user2", "pass2", "TRUE"],
            ["代理3", "SOCKS4", "192.168.1.102", 1080, "", "", "FALSE"],
            ["代理4", "SOCKS5", "192.168.1.103", 1080, "user3", "pass3", "TRUE"]
        ]

        for row_data in example_data:
            ws.append(row_data)

        # 调整列宽
        column_widths = [15, 10, 20, 8, 15, 15, 12]
        for i, width in enumerate(column_widths, 1):
            ws.column_dimensions[chr(64 + i)].width = width

        # 添加说明
        ws.append([])
        ws.append(["说明："])
        ws.append(["1. 名称：代理的名称，必填"])
        ws.append(["2. 类型：HTTP/HTTPS/SOCKS4/SOCKS5，必填"])
        ws.append(["3. 主机：代理服务器地址，必填"])
        ws.append(["4. 端口：代理服务器端口，必填，数字"])
        ws.append(["5. 用户名：可选，SOCKS4不支持认证"])
        ws.append(["6. 密码：可选"])
        ws.append(["7. 是否启用：TRUE/FALSE，默认TRUE"])

        # 保存到内存
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()

class ExcelParser:
    """Excel文件解析器"""

    @staticmethod
    def parse_network_requests(file_content: bytes) -> Tuple[List[Dict], List[str]]:
        """解析网络请求Excel文件"""
        errors = []
        requests = []

        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_content))
            ws = wb.active

            # 跳过表头
            for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                if not row or all(cell is None or str(cell).strip() == '' for cell in row):
                    continue

                try:
                    name = str(row[0]).strip() if row[0] else ""
                    raw_data = str(row[1]).strip() if row[1] else ""

                    if not name:
                        errors.append(f"第{row_num}行：名称不能为空")
                        continue

                    if not raw_data:
                        errors.append(f"第{row_num}行：请求数据不能为空")
                        continue

                    requests.append({
                        'name': name,
                        'raw_data': raw_data,
                        'is_alive': True
                    })

                except Exception as e:
                    errors.append(f"第{row_num}行解析错误：{str(e)}")

        except Exception as e:
            errors.append(f"文件解析错误：{str(e)}")

        return requests, errors

    @staticmethod
    def parse_proxy_pools(file_content: bytes) -> Tuple[List[Dict], List[str]]:
        """解析代理池Excel文件"""
        errors = []
        proxies = []

        try:
            wb = openpyxl.load_workbook(io.BytesIO(file_content))
            ws = wb.active

            # 跳过表头
            for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
                if not row or all(cell is None or str(cell).strip() == '' for cell in row):
                    continue

                try:
                    name = str(row[0]).strip() if row[0] else ""
                    proxy_type = str(row[1]).strip().upper() if row[1] else ""
                    host = str(row[2]).strip() if row[2] else ""
                    port = row[3]
                    username = str(row[4]).strip() if row[4] else ""
                    password = str(row[5]).strip() if row[5] else ""
                    enabled = str(row[6]).strip().upper() if len(row) > 6 and row[6] else "TRUE"

                    # 验证必填字段
                    if not name:
                        errors.append(f"第{row_num}行：名称不能为空")
                        continue

                    if proxy_type not in ['HTTP', 'HTTPS', 'SOCKS4', 'SOCKS5']:
                        errors.append(f"第{row_num}行：类型必须是HTTP/HTTPS/SOCKS4/SOCKS5之一")
                        continue

                    if not host:
                        errors.append(f"第{row_num}行：主机不能为空")
                        continue

                    # 验证端口
                    try:
                        port = int(port) if port else 0
                        if port <= 0 or port > 65535:
                            errors.append(f"第{row_num}行：端口必须是1-65535之间的数字")
                            continue
                    except (ValueError, TypeError):
                        errors.append(f"第{row_num}行：端口必须是有效的数字")
                        continue

                    # 验证启用状态
                    enabled = enabled in ['TRUE', '1', 'YES', 'Y']

                    proxies.append({
                        'name': name,
                        'type': proxy_type,
                        'host': host,
                        'port': port,
                        'username': username if username else None,
                        'password': password if password else None,
                        'enabled': enabled
                    })

                except Exception as e:
                    errors.append(f"第{row_num}行解析错误：{str(e)}")

        except Exception as e:
            errors.append(f"文件解析错误：{str(e)}")

        return proxies, errors

def create_excel_response(data: bytes, filename: str) -> Response:
    """创建Excel文件下载响应"""
    response = Response(data, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    return response