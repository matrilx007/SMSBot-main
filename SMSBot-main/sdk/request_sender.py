import requests
import random
import json
import logging
import re
import time
from datetime import datetime
from typing import Optional, List, Dict, Any
from models import NetworkRequest, ProxyPool, db
from sqlalchemy.exc import SQLAlchemyError

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class RequestSenderException(Exception):
    """请求发送器异常类"""
    pass

_PLACEHOLDER_RE = re.compile(r"\{\{(txt|ts|tsms|rand(\d+))\}\}")

def replace_placeholder_in_text(text: str, replacement: Optional[str]) -> str:
    if not text:
        return text

    txt_value = replacement or ""
    ts_sec = str(int(time.time()))
    ts_ms = str(int(time.time() * 1000))

    def _repl(m: re.Match) -> str:
        token = m.group(1)
        if token == "txt":
            return txt_value
        if token == "ts":
            return ts_sec
        if token == "tsms":
            return ts_ms
        n = int(m.group(2))
        if n <= 0 or n > 32:
            return m.group(0)
        return str(random.randint(0, 10**n - 1)).zfill(n)

    return _PLACEHOLDER_RE.sub(_repl, text)


def parse_raw_data(raw_data: str) -> Dict[str, Any]:
    """
    解析raw数据，支持HTTP请求格式

    Args:
        raw_data: 原始HTTP请求数据

    Returns:
        解析后的请求信息字典
    """
    try:
        lines = raw_data.strip().split('\n')
        if not lines:
            raise RequestSenderException("Raw data is empty")

        # 解析请求行 (GET/POST /path HTTP/1.1)
        request_line = lines[0].strip()
        method, path, _ = request_line.split(' ', 2)

        # 解析headers
        headers = {}
        body = ""
        body_start_index = 0

        for i, line in enumerate(lines[1:], 1):
            if line.strip() == "":
                # 空行表示headers结束，后面是body
                body_start_index = i + 1
                break
            if ':' in line:
                key, value = line.split(':', 1)
                headers[key.strip()] = value.strip()

        # 提取body
        if body_start_index < len(lines):
            body = '\n'.join(lines[body_start_index:]).strip()

        # 提取host和构建完整URL
        host = headers.get('Host', 'localhost')
        scheme = 'https' if headers.get('X-Forwarded-Proto') == 'https' else 'http'
        url = f"{scheme}://{host}{path}"

        return {
            'method': method.upper(),
            'url': url,
            'headers': headers,
            'data': body if body else None
        }

    except Exception as e:
        logger.error(f"Failed to parse raw data: {e}")
        raise RequestSenderException(f"Invalid raw data format: {e}")

def get_available_proxies() -> List[ProxyPool]:
    """
    获取所有启用且可用的代理池，包括之前标记为不可用但启用的代理

    Returns:
        代理池列表，按成功率排序，只返回启用的代理
    """
    try:
        # 只获取启用的代理池
        proxies = ProxyPool.query.filter(
            ProxyPool.enabled == True
        ).order_by(
            ProxyPool.success_count.desc(),
            ProxyPool.response_time.asc()
        ).all()

        enabled_count = len(proxies)
        active_count = len([p for p in proxies if p.is_active])

        logger.info(f"Found {enabled_count} enabled proxies, {active_count} are active")
        return proxies
    except Exception as e:
        logger.error(f"Failed to get proxy pools: {e}")
        return []

def update_proxy_status(proxy: ProxyPool, success: bool, response_time: Optional[float] = None) -> None:
    """
    更新代理状态

    Args:
        proxy: 代理池对象
        success: 是否成功
        response_time: 响应时间（秒）
    """
    try:
        if success:
            proxy.success_count += 1
            proxy.is_active = True
            if response_time:
                # 计算平均响应时间
                if proxy.response_time:
                    proxy.response_time = (proxy.response_time + response_time) / 2
                else:
                    proxy.response_time = response_time
            logger.info(f"Proxy {proxy.name} marked as successful")
        else:
            proxy.failure_count += 1
            # 如果连续失败3次以上，暂时标记为不活跃
            if proxy.failure_count >= 3 and proxy.success_rate < 30:
                proxy.is_active = False
            logger.info(f"Proxy {proxy.name} marked as failed")

        proxy.last_used = datetime.utcnow()
        proxy.updated_at = datetime.utcnow()
        db.session.commit()

    except Exception as e:
        logger.error(f"Failed to update proxy status for {proxy.name}: {e}")
        db.session.rollback()

def send_http_request_with_proxy(request_info: Dict[str, Any], proxy: Optional[ProxyPool] = None) -> Dict[str, Any]:
    """
    通过指定代理发送HTTP请求

    Args:
        request_info: 包含method, url, headers, data的请求信息
        proxy: 代理池对象，None则不使用代理

    Returns:
        响应信息字典
    """
    method = request_info['method']
    url = request_info['url']
    headers = request_info.get('headers', {})
    data = request_info.get('data')
    timeout = 30

    # 构建请求参数
    request_kwargs = {
        'headers': headers,
        'timeout': timeout
    }

    # 设置代理
    if proxy:
        proxies = {
            'http': proxy.proxy_url,
            'https': proxy.proxy_url
        }
        request_kwargs['proxies'] = proxies
        logger.info(f"Using proxy: {proxy.name} ({proxy.proxy_url})")
    else:
        logger.info("Sending request without proxy")

    start_time = time.time()

    try:
        # 发送请求
        if method == 'GET':
            response = requests.get(url, **request_kwargs)
        elif method == 'POST':
            if data:
                # 尝试解析JSON数据
                try:
                    json_data = json.loads(data)
                    response = requests.post(url, json=json_data, **request_kwargs)
                except json.JSONDecodeError:
                    # 如果不是JSON，作为表单数据发送
                    response = requests.post(url, data=data, **request_kwargs)
            else:
                response = requests.post(url, **request_kwargs)
        elif method == 'PUT':
            if data:
                try:
                    json_data = json.loads(data)
                    response = requests.put(url, json=json_data, **request_kwargs)
                except json.JSONDecodeError:
                    response = requests.put(url, data=data, **request_kwargs)
            else:
                response = requests.put(url, **request_kwargs)
        elif method == 'DELETE':
            response = requests.delete(url, **request_kwargs)
        else:
            raise RequestSenderException(f"Unsupported HTTP method: {method}")

        response_time = time.time() - start_time
        success = 200 <= response.status_code < 300

        # 更新代理状态
        if proxy:
            update_proxy_status(proxy, success, response_time)

        # 构建响应信息
        result = {
            'status_code': response.status_code,
            'headers': dict(response.headers),
            'content': response.text,
            'success': success,
            'url': url,
            'method': method,
            'proxy_used': proxy.name if proxy else None,
            'response_time': response_time
        }

        logger.info(f"Request sent successfully: {method} {url} -> {response.status_code} (proxy: {proxy.name if proxy else 'none'})")
        return result

    except requests.exceptions.ProxyError as e:
        error_msg = f"Proxy error with {proxy.name if proxy else 'none'}: {method} {url} - {str(e)}"
        logger.error(error_msg)
        if proxy:
            update_proxy_status(proxy, False)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'proxy_error',
            'url': url,
            'method': method,
            'proxy_used': proxy.name if proxy else None
        }
    except requests.exceptions.Timeout as e:
        error_msg = f"Request timeout with {proxy.name if proxy else 'none'}: {method} {url}"
        logger.error(error_msg)
        if proxy:
            update_proxy_status(proxy, False)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'timeout',
            'url': url,
            'method': method,
            'proxy_used': proxy.name if proxy else None
        }
    except requests.exceptions.ConnectionError as e:
        error_msg = f"Connection error with {proxy.name if proxy else 'none'}: {method} {url} - {str(e)}"
        logger.error(error_msg)
        if proxy:
            update_proxy_status(proxy, False)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'connection',
            'url': url,
            'method': method,
            'proxy_used': proxy.name if proxy else None
        }
    except Exception as e:
        error_msg = f"Request failed with {proxy.name if proxy else 'none'}: {method} {url} - {str(e)}"
        logger.error(error_msg)
        if proxy:
            update_proxy_status(proxy, False)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'unknown',
            'url': url,
            'method': method,
            'proxy_used': proxy.name if proxy else None
        }

def send_http_request(request_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    发送HTTP请求，自动尝试代理池

    Args:
        request_info: 包含method, url, headers, data的请求信息

    Returns:
        响应信息字典
    """
    # 获取所有可用代理
    proxies = get_available_proxies()

    # 先尝试使用代理池
    for proxy in proxies:
        logger.info(f"Trying proxy: {proxy.name} (active: {proxy.is_active})")
        result = send_http_request_with_proxy(request_info, proxy)
        if result['success']:
            logger.info(f"Request successful using proxy: {proxy.name}")
            return result
        else:
            logger.warning(f"Request failed using proxy: {proxy.name}, error: {result.get('error', 'Unknown')}")

    # 如果所有代理都失败，尝试不使用代理
    logger.info("All proxies failed, trying direct connection")
    result = send_http_request_with_proxy(request_info, None)

    if result['success']:
        logger.info("Request successful using direct connection")
    else:
        logger.error("Request failed even with direct connection")

    return result

def send_request_by_id(request_id: int, placeholder_text: str = "") -> Dict[str, Any]:
    """
    函数1：传入请求的id和占位符文本，从数据库获取请求raw数据，替换占位符后发送数据包并保存响应

    Args:
        request_id: 网络请求的数据库ID
        placeholder_text: 用于替换 {{txt}} 占位符的文本

    Returns:
        包含发送结果的字典
    """
    try:
        # 从数据库获取请求数据
        network_request = NetworkRequest.query.filter_by(id=request_id).first()

        if not network_request:
            error_msg = f"Network request with ID {request_id} not found"
            logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'error_type': 'not_found'
            }

        # 获取原始请求数据并替换占位符
        raw_raw = network_request.raw_data or ""
        has_any_placeholder = bool(re.search(r"\{\{(txt|ts|rand\d+)\}\}", raw_raw))
        has_txt_placeholder = "{{txt}}" in raw_raw

        # 获取原始请求数据并替换占位符（txt/ts/randN）
        raw_data_with_replacement = replace_placeholder_in_text(raw_raw, placeholder_text)

        if has_any_placeholder:
            logger.info(
                f"Replaced placeholders in request {request_id} "
                f"(txt={'yes' if has_txt_placeholder else 'no'}, ts={'yes' if '{{ts}}' in raw_raw else 'no'}, rand={'yes' if 'rand' in raw_raw else 'no'})"
            )

        # 解析替换后的raw数据
        try:
            request_info = parse_raw_data(raw_data_with_replacement)
        except RequestSenderException as e:
            # 对于解析错误，更新is_alive状态
            try:
                network_request.is_alive = False
                db.session.commit()
                logger.info(f"is_alive set to False for parse error in request {request_id}")
            except Exception as db_error:
                logger.error(f"Failed to update is_alive for request {request_id}: {db_error}")

            return {
                'success': False,
                'error': str(e),
                'error_type': 'parse_error',
                'request_id': request_id,
                'request_name': network_request.name,
                'placeholder_replaced': False,
                'placeholder_text': placeholder_text
            }

        # 发送请求
        result = send_http_request(request_info)
        result.update({
            'request_id': request_id,
            'request_name': network_request.name,
            'placeholder_replaced': has_any_placeholder,
            'placeholder_text': placeholder_text if has_txt_placeholder else None
        })

        # 保存响应到数据库并更新is_alive状态
        try:
            response_data = json.dumps(result, ensure_ascii=False, indent=2)
            network_request.last_response = response_data

            # 根据请求结果更新is_alive状态
            network_request.is_alive = result.get('success', False)

            db.session.commit()
            logger.info(f"Response saved and is_alive updated to {network_request.is_alive} for request {request_id}")
        except Exception as e:
            logger.error(f"Failed to save response for request {request_id}: {e}")
            # 不影响主要功能，只记录错误

        return result

    except SQLAlchemyError as e:
        error_msg = f"Database error when fetching request {request_id}: {str(e)}"
        logger.error(error_msg)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'database'
        }
    except Exception as e:
        error_msg = f"Unexpected error when sending request {request_id}: {str(e)}"
        logger.error(error_msg)
        return {
            'success': False,
            'error': error_msg,
            'error_type': 'unknown'
        }

def send_random_requests(count: int) -> List[Dict[str, Any]]:
    """
    函数2：输入一个数字，从数据库随机获取对应数量的raw数据，发送数据包并保存响应

    Args:
        count: 需要发送的请求数量

    Returns:
        包含所有发送结果的列表
    """
    results = []

    if count <= 0:
        logger.warning("Request count must be greater than 0")
        return [{
            'success': False,
            'error': 'Request count must be greater than 0',
            'error_type': 'invalid_input'
        }]

    try:
        # 从数据库获取所有请求
        all_requests = NetworkRequest.query.all()

        if not all_requests:
            error_msg = "No network requests found in database"
            logger.error(error_msg)
            return [{
                'success': False,
                'error': error_msg,
                'error_type': 'no_data'
            }]

        # 如果请求数量大于可用请求数，调整为可用请求数
        available_count = len(all_requests)
        if count > available_count:
            logger.warning(f"Requested count ({count}) exceeds available requests ({available_count}). Using {available_count} requests.")
            count = available_count

        # 随机选择请求
        selected_requests = random.sample(all_requests, count)

        logger.info(f"Sending {count} random requests...")

        # 发送每个请求
        for i, network_request in enumerate(selected_requests, 1):
            logger.info(f"Sending request {i}/{count}: {network_request.name} (ID: {network_request.id})")

            try:
                # 解析raw数据
                request_info = parse_raw_data(network_request.raw_data)

                # 发送请求
                result = send_http_request(request_info)
                result.update({
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': count
                })

                # 保存响应到数据库并更新is_alive状态
                try:
                    response_data = json.dumps(result, ensure_ascii=False, indent=2)
                    network_request.last_response = response_data

                    # 根据请求结果更新is_alive状态
                    network_request.is_alive = result.get('success', False)

                    db.session.commit()
                    logger.info(f"Response saved and is_alive updated to {network_request.is_alive} for request {network_request.id}")
                except Exception as save_error:
                    logger.error(f"Failed to save response for request {network_request.id}: {save_error}")
                    # 不影响主要功能，只记录错误

                results.append(result)

            except RequestSenderException as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'parse_error',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': count
                }
                # 对于解析错误，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Failed to process request {network_request.id}: {e}")

            except Exception as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'unknown',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': count
                }
                # 对于其他异常，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Unexpected error processing request {network_request.id}: {e}")

        # 统计结果
        successful_requests = sum(1 for r in results if r.get('success', False))
        failed_requests = len(results) - successful_requests

        logger.info(f"Batch completed: {successful_requests} successful, {failed_requests} failed out of {len(results)} total")

        return results

    except SQLAlchemyError as e:
        error_msg = f"Database error when fetching random requests: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'database'
        }]
    except Exception as e:
        error_msg = f"Unexpected error when sending random requests: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'unknown'
        }]

def send_all_requests() -> List[Dict[str, Any]]:
    """
    函数3：发送所有活跃的网络请求

    Returns:
        包含所有发送结果的列表
    """
    results = []

    try:
        # 从数据库获取所有请求
        all_requests = NetworkRequest.query.all()

        if not all_requests:
            error_msg = "No network requests found in database"
            logger.error(error_msg)
            return [{
                'success': False,
                'error': error_msg,
                'error_type': 'no_data'
            }]

        total_count = len(all_requests)
        logger.info(f"Sending all {total_count} requests...")

        # 发送每个请求
        for i, network_request in enumerate(all_requests, 1):
            logger.info(f"Sending request {i}/{total_count}: {network_request.name} (ID: {network_request.id})")

            try:
                # 解析raw数据
                request_info = parse_raw_data(network_request.raw_data)

                # 发送请求
                result = send_http_request(request_info)
                result.update({
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count
                })

                # 保存响应到数据库并更新is_alive状态
                try:
                    response_data = json.dumps(result, ensure_ascii=False, indent=2)
                    network_request.last_response = response_data

                    # 根据请求结果更新is_alive状态
                    network_request.is_alive = result.get('success', False)

                    db.session.commit()
                    logger.info(f"Response saved and is_alive updated to {network_request.is_alive} for request {network_request.id}")
                except Exception as save_error:
                    logger.error(f"Failed to save response for request {network_request.id}: {save_error}")
                    # 不影响主要功能，只记录错误

                results.append(result)

            except RequestSenderException as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'parse_error',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count
                }
                # 对于解析错误，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Failed to process request {network_request.id}: {e}")

            except Exception as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'unknown',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count
                }
                # 对于其他异常，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Unexpected error processing request {network_request.id}: {e}")

        # 统计结果
        successful_requests = sum(1 for r in results if r.get('success', False))
        failed_requests = len(results) - successful_requests

        logger.info(f"All requests completed: {successful_requests} successful, {failed_requests} failed out of {len(results)} total")

        return results

    except SQLAlchemyError as e:
        error_msg = f"Database error when fetching all requests: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'database'
        }]
    except Exception as e:
        error_msg = f"Unexpected error when sending all requests: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'unknown'
        }]

def send_all_requests_with_placeholder(placeholder_text: str = "") -> List[Dict[str, Any]]:
    """
    发送所有网络请求并替换占位符

    Args:
        placeholder_text: 用于替换 {{txt}} 占位符的文本

    Returns:
        包含所有发送结果的列表
    """
    results = []

    try:
        # 从数据库获取所有请求
        all_requests = NetworkRequest.query.all()

        if not all_requests:
            error_msg = "No network requests found in database"
            logger.error(error_msg)
            return [{
                'success': False,
                'error': error_msg,
                'error_type': 'no_data'
            }]

        total_count = len(all_requests)
        logger.info(f"Sending all {total_count} requests with placeholder replacement...")
        if placeholder_text:
            logger.info(f"Replacing {{{{txt}}}} with: '{placeholder_text}'")

        # 发送每个请求
        for i, network_request in enumerate(all_requests, 1):
            logger.info(f"Sending request {i}/{total_count}: {network_request.name} (ID: {network_request.id})")

            try:
                # 获取原始请求数据并替换占位符
                raw_raw = network_request.raw_data or ""
                has_any_placeholder = bool(re.search(r"\{\{(txt|ts|rand\d+)\}\}", raw_raw))
                has_txt_placeholder = "{{txt}}" in raw_raw

                # 获取原始请求数据并替换占位符（txt/ts/randN）
                raw_data_with_replacement = replace_placeholder_in_text(raw_raw, placeholder_text)

                if has_any_placeholder:
                    logger.info(
                        f"(txt={'yes' if has_txt_placeholder else 'no'}, ts={'yes' if '{{ts}}' in raw_raw else 'no'}, rand={'yes' if 'rand' in raw_raw else 'no'})"
                    )


                # 解析替换后的raw数据
                request_info = parse_raw_data(raw_data_with_replacement)

                # 发送请求
                result = send_http_request(request_info)
                result.update({
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count,
                    'placeholder_replaced': has_any_placeholder,
                    'placeholder_text': placeholder_text if has_txt_placeholder else None
                })

                # 保存响应到数据库并更新is_alive状态
                try:
                    response_data = json.dumps(result, ensure_ascii=False, indent=2)
                    network_request.last_response = response_data

                    # 根据请求结果更新is_alive状态
                    network_request.is_alive = result.get('success', False)

                    db.session.commit()
                    logger.info(f"Response saved and is_alive updated to {network_request.is_alive} for request {network_request.id}")
                except Exception as save_error:
                    logger.error(f"Failed to save response for request {network_request.id}: {save_error}")
                    # 不影响主要功能，只记录错误

                results.append(result)

            except RequestSenderException as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'parse_error',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count,
                    'placeholder_replaced': False,
                    'placeholder_text': placeholder_text
                }
                # 对于解析错误，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Failed to process request {network_request.id}: {e}")

            except Exception as e:
                error_result = {
                    'success': False,
                    'error': str(e),
                    'error_type': 'unknown',
                    'request_id': network_request.id,
                    'request_name': network_request.name,
                    'batch_index': i,
                    'batch_total': total_count,
                    'placeholder_replaced': False,
                    'placeholder_text': placeholder_text
                }
                # 对于其他异常，也要更新is_alive状态
                try:
                    network_request.is_alive = False
                    db.session.commit()
                    logger.info(f"is_alive set to False for failed request {network_request.id}")
                except Exception as db_error:
                    logger.error(f"Failed to update is_alive for request {network_request.id}: {db_error}")

                results.append(error_result)
                logger.error(f"Unexpected error processing request {network_request.id}: {e}")

        # 统计结果
        successful_requests = sum(1 for r in results if r.get('success', False))
        failed_requests = len(results) - successful_requests
        replaced_requests = sum(1 for r in results if r.get('placeholder_replaced', False))

        logger.info(f"All requests completed with placeholder replacement: {successful_requests} successful, {failed_requests} failed out of {len(results)} total")
        if placeholder_text:
            logger.info(f"Placeholder replaced in {replaced_requests} requests")

        return results

    except SQLAlchemyError as e:
        error_msg = f"Database error when fetching all requests: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'database'
        }]
    except Exception as e:
        error_msg = f"Unexpected error when sending all requests with placeholder: {str(e)}"
        logger.error(error_msg)
        return [{
            'success': False,
            'error': error_msg,
            'error_type': 'unknown'
        }]