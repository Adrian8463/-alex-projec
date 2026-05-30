#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ModBus协议文档解析器
功能：从DOCX文档提取ModBus协议表格，转换为JSON配置文件
"""

import sys
import os

# 添加用户本地包路径（兼容无 pip 安装工具的环境）
user_site_packages = os.path.expanduser("~/.local/lib/python3.8/site-packages")
if user_site_packages not in sys.path:
    sys.path.insert(0, user_site_packages)

import json
import re
import logging
from typing import Dict, List, Tuple, Optional, Any
from collections import defaultdict

HAS_DOCX = False
try:
    import docx
    from docx.text.paragraph import Paragraph
    from docx.table import Table

    HAS_DOCX = True
except ImportError:
    print("⚠️  警告: python-docx 库未安装，无法读取.docx文件")


class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器"""

    COLORS = {
        'DEBUG': '\033[0;36m',  # 青色
        'INFO': '\033[0;37m',  # 白色（默认）
        'SUCCESS': '\033[0;32m',  # 绿色
        'WARNING': '\033[0;33m',  # 黄色
        'ERROR': '\033[0;31m',  # 红色
        'CRITICAL': '\033[1;31m',  # 亮红色
        'RESET': '\033[0m'  # 重置
    }

    def format(self, record):
        # 获取级别颜色
        color = self.COLORS.get(record.levelname, '')
        reset = self.COLORS['RESET']

        # 格式化时间
        record.asctime = self.formatTime(record, '%H:%M:%S')

        # 根据日志级别构建不同格式的消息
        if record.levelname == 'WARNING':
            message = f"{color}⚠️ [{record.asctime}] 警告: {record.getMessage()}{reset}"
        elif record.levelname == 'ERROR':
            message = f"{color}❌ [{record.asctime}] 错误: {record.getMessage()}{reset}"
        elif record.levelname == 'CRITICAL':
            message = f"{color}💥 [{record.asctime}] 严重错误: {record.getMessage()}{reset}"
        elif record.levelname == 'SUCCESS':
            message = f"{color}✅ [{record.asctime}] {record.getMessage()}{reset}"
        elif record.levelname == 'DEBUG':
            message = f"{color}🔍 [{record.asctime}] DEBUG: {record.getMessage()}{reset}"
        else:
            # INFO级别简化输出，不显示时间和级别
            message = record.getMessage()

        return message


# 添加自定义日志级别
logging.SUCCESS = 25
logging.addLevelName(logging.SUCCESS, 'SUCCESS')


def success(self, message, *args, **kws):
    if self.isEnabledFor(logging.SUCCESS):
        self._log(logging.SUCCESS, message, args, **kws)


logging.Logger.success = success


def setup_logger(name: str, log_level: str = "INFO",
                 log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s") -> logging.Logger:
    """
    设置日志记录器
    :param name: 日志记录器名称
    :param log_level: 日志级别
    :param log_format: 日志格式
    :return: 配置好的日志记录器
    """
    logger = logging.getLogger(name)

    # 避免重复添加处理器
    if logger.handlers:
        return logger

    # 设置日志级别
    level = getattr(logging, log_level.upper(), logging.INFO)
    logger.setLevel(level)

    # 创建控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)

    # 创建彩色格式化器
    formatter = ColoredFormatter()
    console_handler.setFormatter(formatter)

    # 添加处理器
    logger.addHandler(console_handler)

    return logger


class ConfigManager:
    """配置管理器 - 集中管理所有可配置参数"""

    _logger = setup_logger("ConfigManager")

    DEFAULT_CONFIG = {
        # ModBus协议配置
        "slave_id": 1,
        "read_function": 3,
        "write_function": 6,
        "interval": 1000,
        "priority": 255,
        "group": 0,

        # 地址解析配置
        "base_addr": 0,
        "max_block_length": 120,

        # 输出配置
        "output_file": "tables_to_json.json",
        "translation_file": "en_to_zh.json",
        "failure_file": "翻译失败字段.json",

        # 校验配置
        "validate_address": True,
        "max_address_range": 120,

        # 设备数量限制配置
        "max_devices": None,  # 最大设备数量，None表示不限制
        # BMS相关
        "max_bms_devices": None,  # 最大BMS设备数量
        "max_sbmu_devices": 1,  # 最大SBMU设备数量
        "max_mbmu_devices": 1,  # 最大MBMU设备数量
        # 其他设备类型
        "max_fire_devices": 1,  # 最大消防设备数量
        "max_hi_devices": 1,  # 最大混合逆变器设备数量
        "max_tms_devices": 1,  # 最大液冷设备数量
        "max_meter_ac_devices": 1,  # 最大交流电表设备数量
        "max_meter_dc_devices": 1,  # 最大直流电表设备数量
        "max_tem_hum_devices": 1,  # 最大温湿度设备数量
        "max_air_devices": 1,  # 最大空调设备数量
        "max_ups_devices": 1,  # 最大UPS设备数量
        "max_pcs_devices": 1,  # 最大PCS设备数量
        "max_io_devices": 1,  # 最大IO设备数量
        "max_leakage_devices": 1,  # 最大漏电检测设备数量
        "max_detector_devices": 1,  # 最大气体探测器设备数量
        "max_dh_devices": 1,  # 最大除湿设备数量
        "max_unit_devices": 1,  # 最大单元设备数量

        # 日志配置
        "log_level": "INFO",
        "log_format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    }

    def __init__(self, config_file: str = None):
        self.config = self.DEFAULT_CONFIG.copy()
        if config_file and os.path.exists(config_file):
            self.load_config(config_file)

    def load_config(self, config_file: str) -> bool:
        """从JSON文件加载配置"""
        try:
            with open(config_file, "r", encoding="utf-8") as f:
                custom_config = json.load(f)
                self.config.update(custom_config)
                self._logger.info(f"成功加载配置文件: {config_file}")
                return True
        except Exception as e:
            self._logger.warning(f"加载配置文件失败: {e}")
            return False

    def get(self, key: str, default=None):
        """获取配置值"""
        return self.config.get(key, default)

    def set(self, key: str, value):
        """设置配置值"""
        self.config[key] = value

    def get_modbus_params(self) -> Dict[str, int]:
        """获取ModBus协议参数"""
        return {
            "SlaveID": self.config["slave_id"],
            "Function": self.config["read_function"],
            "Interval": self.config["interval"],
            "Priority": self.config["priority"],
            "Group": self.config["group"]
        }

    def get_write_modbus_params(self) -> Dict[str, int]:
        """获取写入操作的ModBus协议参数"""
        return {
            "SlaveID": self.config["slave_id"],
            "Function": self.config["write_function"],
            "Priority": self.config["priority"]
        }


class TranslationManager:
    """翻译管理器 - 消除全局变量，封装翻译逻辑"""

    _logger = setup_logger("TranslationManager")

    # 预编译正则表达式
    JSON_KEY_VALUE_PATTERN = re.compile(r'"([^"]+)"\s*:\s*"([^"]*)"')

    # 数据类型枚举（类常量）
    DATA_TYPE_ENUM = {
        "int8": 0,
        "uint8": 1,
        "int16": 2,
        "uint16": 3,
        "int32": 4,
        "uint32": 5,
        "int64": 6,
        "uint64": 7,
        "string": 8,
        "float": 9,
        "double": 10,
        "bool": 11,
        "hex": 12,
        "asciiint8": 13,
        "ascii": 14,
        "hexint8": 15,
        "bit": 11,  # bit类型映射到bool(11)，表示位字段
        "i8": 0,
        "u8": 1,
        "i16": 2,
        "u16": 3,
        "i32": 4,
        "u32": 5,
        "i64": 6,
        "u64": 7,
        "s8": 0,
        "s16": 2,
        "s32": 4,
        "s64": 6
    }

    # 设备类型映射
    DEVICE_TYPE_MAPPING = {
        "FIRE": ["消防", "FIRE"],
        "HI": ["混合逆变器", "Hybrid Inverter"],
        "TMS": ["液冷", "Chiller"],
        "METER_AC": ["交流电表", "ACMeter"],
        "METER_DC": ["直流电表", "DCMeter"],
        "TEM_HUM": ["温湿度", "TemperatureandHumidity"],
        "AIR": ["Air", "空调", "AC Device"],
        "UPS": ["UPS"],
        "PCS": ["PCS"],
        "IO": ["IO"],
        "BMS": ["BMS"],
        "LEKAGE_TEST": ["漏电", "LeakageCurrent"],
        "DETECTOR": ["气体探测器", "detector"],
        "DH": ["除湿", "Dehumidifier"],
        "UNIT": ["单元", "Unit"],
        "SYS": ["系统", "System"],
        "STS": ["升压一体机", "Step-upTransformerSkid"]
    }

    # 需要大小写敏感的关键词
    CASE_SENSITIVE_KEYWORDS = {"IO", "PCS", "BMS"}

    # 必需的表头字段
    CHINESE_REQUIRED = {"R/W", "数据类型", "字节数", "含义", "备注"}
    ENGLISH_REQUIRED = {"R/W", "Data Type", "Data Size", "Description", "Comment"}

    def __init__(self):
        self.zh_to_en: Dict[str, str] = {}  # 中文→英文映射
        self.en_to_zh: Dict[str, str] = {}  # 英文→中文映射
        self.en_to_zh_lower: Dict[str, str] = {}  # 小写英文→中文映射
        self.en_to_zh_list: Dict[str, List[str]] = {}  # 英文→中文列表
        self.translation_failures: Dict[str, str] = {}  # 翻译失败记录

    def load_translation_file(self, file_path: str = "en_to_zh.json") -> bool:
        """加载翻译文件并构建双向映射"""
        pairs, en_to_zh_list_raw = self._load_json_with_duplicate_keys(file_path)

        if not pairs:
            self._logger.warning("未加载到翻译文件，将使用原始字段名")
            return False

        self.zh_to_en, self.en_to_zh, self.en_to_zh_list = self._build_bidirectional_mappings(pairs)
        self.en_to_zh_lower = self._create_case_insensitive_mapping(self.en_to_zh)
        return True

    def _load_json_with_duplicate_keys(self, file_path: str) -> Tuple[List[Tuple[str, str]], Dict[str, List[str]]]:
        """加载可能存在重复键的JSON文件"""
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                content = file.read()

            matches = self.JSON_KEY_VALUE_PATTERN.findall(content)

            if not matches:
                self._logger.warning(f"未能从文件 {file_path} 中提取到任何键值对")
                return [], {}

            pairs = []
            en_to_zh_list = defaultdict(list)

            for en, zh in matches:
                pairs.append((en, zh))
                en_to_zh_list[en].append(zh)

            duplicate_keys = {en: zh_list for en, zh_list in en_to_zh_list.items() if len(zh_list) > 1}
            if duplicate_keys:
                self._logger.warning(f"检测到 {len(duplicate_keys)} 个重复的英文键")

            self._logger.info(f"成功加载 {len(pairs)} 个翻译条目")
            return pairs, dict(en_to_zh_list)

        except FileNotFoundError:
            self._logger.error(f"翻译文件不存在: {file_path}")
            return [], {}
        except Exception as e:
            self._logger.error(f"读取翻译文件失败: {e}")
            return [], {}

    def _build_bidirectional_mappings(self, pairs: List[Tuple[str, str]]) -> Tuple[
        Dict[str, str], Dict[str, str], Dict[str, List[str]]]:
        """构建双向映射"""
        zh_to_en = {}
        en_to_zh = {}
        temp_en_to_zh_list = defaultdict(list)

        for en, zh in pairs:
            if zh not in zh_to_en:
                zh_to_en[zh] = en
            temp_en_to_zh_list[en].append(zh)
            en_to_zh[en] = zh

        return zh_to_en, en_to_zh, dict(temp_en_to_zh_list)

    def _create_case_insensitive_mapping(self, en_to_zh: Dict[str, str]) -> Dict[str, str]:
        """创建忽略大小写的映射"""
        en_to_zh_lower = {}
        conflicts = defaultdict(list)

        for en, zh in en_to_zh.items():
            en_lower = en.lower()
            if en_lower in en_to_zh_lower and en_to_zh_lower[en_lower] != zh:
                conflicts[en_lower].append((en, zh))
            en_to_zh_lower[en_lower] = zh

        if conflicts:
            self._logger.warning(f"发现 {len(conflicts)} 个忽略大小写后的键冲突")

        return en_to_zh_lower

    def translate(self, text: str, target_lang: str = "en") -> Tuple[str, bool]:
        """
        统一翻译接口
        :param text: 待翻译文本
        :param target_lang: 目标语言 "en" 或 "zh"
        :return: (翻译结果, 是否成功)
        """
        if not text or not isinstance(text, str):
            return "", False

        if target_lang == "en":
            # 中文→英文
            if text in self.zh_to_en:
                return self.zh_to_en[text], True
            # 翻译失败时保留原字段，不添加前缀
            return text, False
        else:
            # 英文→中文（忽略大小写）
            text_lower = text.lower()
            if text_lower in self.en_to_zh_lower:
                return self.en_to_zh_lower[text_lower], True
            # 翻译失败时保留原字段，不添加前缀
            return text, False

    def record_failure(self, original: str, translated: str, context: str = "") -> None:
        """统一记录翻译失败"""
        key = f"{context}_{original}" if context else original
        self.translation_failures[key] = translated

    def save_failures(self, file_path: str = "翻译失败字段.json") -> None:
        """保存翻译失败记录"""
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.translation_failures, f, ensure_ascii=False, indent=2)
        self._logger.info(f"翻译失败记录已保存至 {file_path}")

    def get_device_type(self, table_name: str) -> str:
        """根据表格标题匹配设备类型"""
        if not isinstance(table_name, str):
            return "Unknown"

        table_name_clean = table_name.replace(" ", "")

        for device_type, keywords in self.DEVICE_TYPE_MAPPING.items():
            for keyword in keywords:
                keyword_clean = keyword.replace(" ", "")
                if keyword_clean in self.CASE_SENSITIVE_KEYWORDS:
                    if keyword_clean in table_name_clean:
                        return device_type
                else:
                    if keyword_clean.lower() in table_name_clean.lower():
                        return device_type

        return "Unknown"


class AddressParser:
    """地址解析器 - 完善的地址解析与校验"""

    # 预编译正则表达式
    RANGE_PATTERN = re.compile(r'^(\d+)\s*[-~]\s*\d+$')
    DIGIT_PATTERN = re.compile(r'\d+')
    PURE_DIGIT_PATTERN = re.compile(r'^\d+$')
    RANGE_TILDE_PATTERN = re.compile(r'^\d+~(\d+)$')
    RANGE_DASH_PATTERN = re.compile(r'^\d+-(\d+)$')

    def __init__(self, base_addr: int = 0):
        self.base_addr = base_addr

    def parse_address(self, addr_str: str) -> Optional[int]:
        """
        解析地址字符串，支持多种格式
        :param addr_str: 地址字符串（如 "5856", "5856~5864", "5916.5"）
        :return: 解析后的起始地址（整数），失败返回None
        """
        if not addr_str or not isinstance(addr_str, str):
            return None

        addr_str = str(addr_str).strip()

        # 情况1: 小数格式（如 "5916.5"）
        if '.' in addr_str:
            try:
                float_val = float(addr_str)
                return int(float_val)
            except ValueError:
                pass

        # 情况2: 范围格式（如 "5856~5864", "5856-5864", "5856 ~ 5864"）
        range_match = self.RANGE_PATTERN.search(addr_str)
        if range_match:
            return int(range_match.group(1))

        # 情况3: 纯整数
        if addr_str.isdigit():
            return int(addr_str)

        # 情况4: 提取第一个整数（兼容带单位的情况）
        match = self.DIGIT_PATTERN.search(addr_str)
        if match:
            return int(match.group())

        return None

    def parse_address_to_startbit(self, addr_str: str) -> Optional[int]:
        """将地址转换为StartBit"""
        addr = self.parse_address(addr_str)
        if addr is None:
            return None

        addr_str = str(addr_str).strip()

        # 处理小数地址（如 "6.1" 表示第6个寄存器的第1位）
        if '.' in addr_str:
            try:
                # 按小数点分割
                parts = addr_str.split('.')
                if len(parts) == 2:
                    reg_addr = int(parts[0])
                    bit_offset = int(parts[1])
                    # 验证位偏移范围
                    if 0 <= bit_offset < 16:
                        return (reg_addr - self.base_addr) * 16 + bit_offset
                    else:
                        print(f"⚠️ 位偏移 {bit_offset} 超出范围(0-15)，地址: {addr_str}")
            except ValueError:
                pass

        return (addr - self.base_addr) * 16

    def extract_end_address(self, note: str) -> int:
        """从备注中提取结束地址"""
        if not note or not isinstance(note, str):
            return 0

        note = note.strip()

        # 纯数字
        if self.PURE_DIGIT_PATTERN.match(note):
            return int(note)

        # 范围格式 "779~783"
        range_match = self.RANGE_TILDE_PATTERN.search(note)
        if range_match:
            return int(range_match.group(1))

        # 范围格式 "779-783"
        range_match = self.RANGE_DASH_PATTERN.search(note)
        if range_match:
            return int(range_match.group(1))

        # 小数格式 "779.5"
        if '.' in note:
            integer_part = note.split('.')[0]
            if integer_part.isdigit():
                return int(integer_part) + 1

        return 0

    def validate_address_range(self, start_addr: int, end_addr: int, max_length: int = 120) -> Tuple[bool, str]:
        """校验地址范围是否有效"""
        if start_addr is None or end_addr is None:
            return False, "地址解析失败"

        if start_addr > end_addr:
            return False, f"起始地址({start_addr})大于结束地址({end_addr})"

        length = end_addr - start_addr + 1
        if length <= 0:
            return False, "地址范围长度无效"

        if length > max_length:
            return False, f"地址范围过长({length} > {max_length})"

        return True, f"有效范围: {start_addr}-{end_addr} (长度: {length})"


class TableProcessor:
    """表格处理器 - 优化拆分逻辑，避免递归过深"""

    _logger = setup_logger("TableProcessor")

    # 预编译正则表达式
    WHITESPACE_PATTERN = re.compile(r'[\s\xa0]+')
    RANGE_VALUE_PATTERN = re.compile(r'(\d+)\s*[-~]\s*(\d+)')
    HEX_RANGE_VALUE_PATTERN = re.compile(r'0x([0-9A-Fa-f]+)\s*[-~]\s*0x([0-9A-Fa-f]+)')
    ENUM_VALUE_PATTERN = re.compile(r'(\d+)[：:]')
    MULTI_PATTERN = re.compile(r'(?:倍率|Scaling)[：:]\s*([+-]?(?:\d+\.\d*|\.\d+|\d+))', re.MULTILINE)
    OFFSET_PATTERN = re.compile(r'(?:偏移量|Offset)[：:]\s*([+-]?(?:\d+\.\d*|\.\d+|\d+))', re.MULTILINE)
    UNIT_PATTERN = re.compile(r'(?:单位|Unit)[：:]\s*(\S+)')
    DEVICE_RANGE_PATTERN = re.compile(r'设备\s*(\d+)\s*[-~]\s*(\d+)')
    DEVICE_COUNT_PATTERN = re.compile(r'设备\s*(\d+)')
    DEVICE_NAME_PATTERN = re.compile(r'^([A-Za-z]+)_(\d+)')

    def __init__(self, translation_manager: TranslationManager,
                 config_manager: ConfigManager = None):
        self.translation_manager = translation_manager
        self.address_parser = AddressParser()
        self.config_manager = config_manager or ConfigManager()

    @property
    def MAX_BLOCK_LENGTH(self):
        return self.config_manager.get("max_block_length", 120)

    @staticmethod
    def clean_text(text) -> str:
        """清理文本：去除所有空白字符"""
        if not text:
            return ""
        return TableProcessor.WHITESPACE_PATTERN.sub('', str(text).strip())

    def validate_table_header(self, header_cells: List[str]) -> Tuple[bool, Optional[str]]:
        """验证表头并确定语言"""
        if not header_cells:
            return False, None

        # 统一使用 clean_text().lower() 进行比较
        header_set = {self.clean_text(cell).lower() for cell in header_cells}

        # 设备范围定义表格的表头
        device_range_chinese = {"寄存器地址（hex）", "寄存器地址（dec）", "地址数", "说明", "备注"}
        device_range_english = {"register address (hex)", "register address (dec)", "address count", "description",
                                "comment"}
        # 新格式：8单柜.docx 使用的表头
        device_range_new_format = {"hex address ran", "dec address ran", "registers", "device name"}

        # 英文寄存器定义表格的必需字段（已经过 clean_text 处理）
        english_required_clean = {self.clean_text(h).lower() for h in
                                  ["R/W", "Data Type", "Data Size", "Description", "Comment"]}

        if "备注" in header_set:
            required = {self.clean_text(h).lower() for h in self.translation_manager.CHINESE_REQUIRED}
            missing = required - header_set
            if missing:
                self._logger.warning(f"缺少必需列(中文): {missing}")
                return False, None
            return True, "zh"

        elif "comment" in header_set:
            missing = english_required_clean - header_set
            if missing:
                self._logger.warning(f"缺少必需列(英文): {missing}")
                return False, None
            return True, "en"

        elif device_range_chinese.issubset(header_set) or device_range_english.issubset(header_set):

            return True, "zh"

        return False, None

    def extract_tables(self, doc_path: str) -> Dict[str, Dict[str, List[str]]]:
        """从DOCX提取符合条件的表格"""
        if not os.path.exists(doc_path):
            self._logger.error(f"文件不存在: {doc_path}")
            return {}

        doc = docx.Document(doc_path)
        results = {}
        self._logger.info(f"开始提取表格...")
        table_count = 0
        device_range_table_count = 0
        current_heading1 = None
        current_heading2 = ""
        current_heading3 = ""
        heading_counter = defaultdict(int)

        chinese_lower = {self.clean_text(h).lower() for h in self.translation_manager.CHINESE_REQUIRED}
        english_lower = {self.clean_text(h).lower() for h in self.translation_manager.ENGLISH_REQUIRED}

        # 设备范围定义表格的必需表头（清理后的小写形式）
        device_range_chinese_lower = {self.clean_text(h).lower() for h in
                                      ["寄存器地址（Hex）", "寄存器地址（Dec）", "地址数", "说明", "备注"]}
        # 新格式：8单柜.docx 使用的表头
        device_range_english_lower = {self.clean_text(h).lower() for h in
                                      ["Hex Address Range", "Dec Address Range", "Registers", "Device Name"]}
        # UnitInformation 表格使用的表头（第四列是 Description 而不是 Device Name）
        unit_device_range_lower = {self.clean_text(h).lower() for h in
                                   ["Hex Address Range", "Dec Address Range", "Registers", "Description"]}

        def header_matches(header_cells):
            processed = [self.clean_text(cell.text).lower() for cell in header_cells]
            header_set = set(processed)
            return chinese_lower.issubset(header_set) or english_lower.issubset(
                header_set) or device_range_chinese_lower.issubset(header_set) or device_range_english_lower.issubset(
                header_set) or unit_device_range_lower.issubset(header_set)

        def is_device_range_table(header_cells):
            """检查是否为设备范围定义表格"""
            processed = [self.clean_text(cell.text).lower() for cell in header_cells]

            for cell_text in processed:
                # 支持两种格式：旧格式的"地址数"和新格式的"registers"
                if cell_text == '地址数' or cell_text == 'registers':
                    return True
                # 支持 Unit 设备表格格式：包含"Hex Address Range"或"Dec Address Range"
                # clean_text 已移除所有空格，所以匹配清理后的字符串
                if 'hexaddressrange' in cell_text or 'decaddressrange' in cell_text:
                    return True

            return False

        def debug_table_header(header_cells):
            """调试表头"""
            processed = [self.clean_text(cell.text).lower() for cell in header_cells]
            has_registers = 'registers' in processed
            has_address_count = '地址数' in processed
            return processed, has_registers, has_address_count

        def is_rw_column_value(column_text):
            """检查列值是否为有效的R/W值"""
            if not column_text:
                return False
            cleaned = column_text.lower().strip()
            return cleaned in ('ro', 'wo', 'rw', 'r/w', 'r')

        # 标准遍历方式：先遍历段落，再遍历表格
        # 为了保持顺序，使用 doc.element.body 遍历所有元素
        from docx.oxml.text.paragraph import CT_P
        from docx.oxml.table import CT_Tbl

        for child in doc.element.body:
            if isinstance(child, CT_P):
                # 这是一个段落
                paragraph = docx.text.paragraph.Paragraph(child, doc)
                if paragraph.style.name == 'Heading 1':
                    current_heading1 = paragraph.text.strip()
                    current_heading2 = ""  # 遇到新的 Heading 1，重置 Heading 2
                    current_heading3 = ""  # 遇到新的 Heading 1，重置 Heading 3
                elif paragraph.style.name == 'Heading 2':
                    current_heading2 = paragraph.text.strip()
                    current_heading3 = ""  # 遇到新的 Heading 2，重置 Heading 3
                elif paragraph.style.name == 'Heading 3':
                    current_heading3 = paragraph.text.strip()

            elif isinstance(child, CT_Tbl):
                # 这是一个表格
                table = docx.table.Table(child, doc)
                if len(table.rows) == 0:
                    continue

                header_cells = table.rows[0].cells
                processed, has_registers, has_address_count = debug_table_header(header_cells)
                matches = header_matches(header_cells)
                is_dev_range = is_device_range_table(header_cells)

                if matches:
                    table_count += 1
                    if is_dev_range:
                        device_range_table_count += 1
                    self._logger.debug(
                        f"表格 {table_count}: matches={matches}, is_device_range={is_dev_range}, has_registers={has_registers}, has_address_count={has_address_count}, 表头={processed[:4]}...")

                if not matches:
                    continue

                table_dict = {}
                is_dev_range_table = is_dev_range
                last_valid_rw = None  # 用于处理合并单元格的R/W值继承（初始化在表格级别）

                for i, row in enumerate(table.rows):
                    skip_clean_indices = {6}
                    row_cells = [
                        cell.text.strip() if idx in skip_clean_indices else self.clean_text(cell.text)
                        for idx, cell in enumerate(row.cells)
                    ]

                    # 表头行（i == 0）直接存储为 line_1
                    if i == 0:
                        table_dict['line_1'] = row_cells
                        continue

                    if len(row_cells) > 3:
                        if is_dev_range_table:
                            # 设备范围定义表格 - 检查"说明"或"Device Name"或"Description"或"DeviceName"列
                            desc_col_idx = None
                            for idx, cell in enumerate(header_cells):
                                cell_text = self.clean_text(cell.text).lower()
                                # 支持多种格式：有空格的和无空格的
                                if cell_text in ['说明', 'device name', 'description', 'devicename', 'device']:
                                    desc_col_idx = idx
                                    break

                            if desc_col_idx is not None and len(row_cells) > desc_col_idx:
                                desc_value = row_cells[desc_col_idx]
                                # 检查是否有有效的设备名称（非空）
                                if desc_value and desc_value.strip():
                                    if '_device_range_rows' not in table_dict:
                                        table_dict['_device_range_rows'] = []
                                    table_dict['_device_range_rows'].append(row_cells)
                            else:
                                # 如果没有找到描述列，但行数据有效，也添加（处理某些表格格式）
                                if row_cells[0] and row_cells[0].strip():
                                    if '_device_range_rows' not in table_dict:
                                        table_dict['_device_range_rows'] = []
                                    table_dict['_device_range_rows'].append(row_cells)
                        else:
                            # 寄存器定义表格 - 检查"R/W"列
                            rw_col_idx = None
                            for idx, cell in enumerate(header_cells):
                                if self.clean_text(cell.text).lower() in ('rw', 'r/w', 'ro', 'wo'):
                                    rw_col_idx = idx
                                    break

                            if rw_col_idx is not None and len(row_cells) > rw_col_idx:
                                rw_value = row_cells[rw_col_idx]
                                # 如果当前 R/W 值为空但有上一个有效值，使用上一个值（处理合并单元格）
                                if not rw_value and last_valid_rw:
                                    rw_value = last_valid_rw
                                if is_rw_column_value(rw_value):
                                    # 更新 last_valid_rw
                                    last_valid_rw = rw_value
                                    table_dict[f"line_{i + 1}"] = row_cells

                if table_dict:
                    base_key = self.clean_text(current_heading1) if current_heading1 else "无标题"
                    # 如果有 Heading 2，将其添加到表格名称中
                    if current_heading2:
                        base_key = f"{base_key}_{self.clean_text(current_heading2)}"
                    # 如果有 Heading 3（如MBMU/SBMU），将其添加到表格名称中
                    if current_heading3:
                        base_key = f"{base_key}_{self.clean_text(current_heading3)}"
                    heading_counter[base_key] += 1
                    key = f"{base_key}_{heading_counter[base_key]}" if heading_counter[base_key] > 1 else base_key
                    results[key] = table_dict
                    results[key]['_is_device_range_table'] = is_dev_range_table

        self._logger.info(f"=== 表格提取完成 ===")
        self._logger.info(f"总表格数：{table_count}")
        self._logger.info(f"设备范围定义表格数：{device_range_table_count}")
        return results

    def split_tables_iterative(self, tables: Dict[str, Dict[str, List[str]]]) -> Dict[str, Dict[str, List[str]]]:
        """
        迭代方式拆分表格，避免递归过深
        :param tables: 原始表格字典
        :return: 拆分后的表格字典
        """
        result = tables.copy()
        changed = True
        max_iterations = 100  # 防止无限循环

        for _ in range(max_iterations):
            if not changed:
                break
            changed = False

            to_remove = []
            to_add = []

            for table_name, line_dict in result.items():
                if self._needs_split(line_dict):
                    table1, table2 = self._split_table(table_name, line_dict)
                    to_remove.append(table_name)
                    to_add.extend([table1, table2])
                    changed = True

            # 先删除再添加，避免字典迭代时修改
            for name in to_remove:
                del result[name]
            for name, data in to_add:
                result[name] = data

        return result

    def _calculate_total_registers(self, data_rows: List[List[str]]) -> int:
        """计算表格占用的总寄存器数量"""
        total = 0
        for row in data_rows:
            addr_str = self.clean_text(row[1])
            # 解析地址范围或单个地址
            if '~' in addr_str or '-' in addr_str:
                # 范围格式：提取起始和结束地址
                match = self.RANGE_VALUE_PATTERN.search(addr_str)
                if match:
                    start = int(match.group(1))
                    end = int(match.group(2))
                    total += end - start + 1
                else:
                    total += 1
            elif '.' in addr_str:
                # 小数地址：取整数部分+1
                try:
                    float_val = float(addr_str)
                    reg_addr = int(float_val)
                    total += 1
                except ValueError:
                    total += 1
            else:
                # 单个地址
                total += 1
        return total

    def _needs_split(self, line_dict: Dict[str, List[str]]) -> bool:
        """判断表格是否需要拆分"""
        # 跳过设备范围定义表格（没有 line_1）
        if '_is_device_range_table' in line_dict or 'line_1' not in line_dict:
            return False

        data_rows = [row for key, row in line_dict.items() if
                     key != 'line_1' and key != '_device_range_rows' and key != '_is_device_range_table' and isinstance(
                         row, list) and len(row) > 2 and row[2]]
        if len(data_rows) <= 1:
            return False

        total_registers = self._calculate_total_registers(data_rows)
        return total_registers > self.MAX_BLOCK_LENGTH

    def _split_table(self, table_name: str, line_dict: Dict[str, List[str]]) -> Tuple[
        Tuple[str, Dict], Tuple[str, Dict]]:
        """将表格拆分为两个，确保拆分后的表格地址范围连续"""
        header_line = line_dict['line_1']
        data_keys = [key for key in line_dict.keys() if key.startswith('line_')]
        data_rows = [(key, line_dict[key]) for key in data_keys]

        # 累加寄存器数量，找到合适的拆分点
        current_count = 0
        split_index = len(data_rows) // 2  # 默认中间点

        for i, (key, row) in enumerate(data_rows):
            addr_str = self.clean_text(row[1])
            # 计算当前行占用的寄存器数量
            if '~' in addr_str or '-' in addr_str:
                match = self.RANGE_VALUE_PATTERN.search(addr_str)
                if match:
                    start = int(match.group(1))
                    end = int(match.group(2))
                    row_count = end - start + 1
                else:
                    row_count = 1
            else:
                row_count = 1

            current_count += row_count

            # 当累计达到 MAX_BLOCK_LENGTH 时拆分
            if current_count >= self.MAX_BLOCK_LENGTH and i > 0:
                split_index = i
                break

        part1_keys = ['line_1'] + [data_rows[j][0] for j in range(split_index)]
        part2_keys = ['line_1'] + [data_rows[j][0] for j in range(split_index, len(data_rows))]

        def create_new_dict(keys):
            return {key: line_dict[key] for key in keys}

        return (f"{table_name}-1", create_new_dict(part1_keys)), \
            (f"{table_name}-2", create_new_dict(part2_keys))

    def _safe_extract_int(self, text, default=0) -> int:
        """安全提取整数"""
        if not text or str(text).strip() == '':
            return default
        match = re.search(r'\d+', str(text))
        return int(match.group()) if match else default

    def extract_value_map(self, s: str) -> List[int]:
        """从描述中提取数值映射"""
        if not isinstance(s, str):
            return []

        # 范围类型
        range_match = self.RANGE_VALUE_PATTERN.search(s)
        if range_match:
            return [int(range_match.group(1)), int(range_match.group(2))]

        # 枚举类型
        enum_matches = self.ENUM_VALUE_PATTERN.findall(s)
        if enum_matches:
            seen = set()
            result = []
            for num in enum_matches:
                val = int(num)
                if val not in seen:
                    seen.add(val)
                    result.append(val)
            return result

        return []

    def parse_note(self, note: str) -> Dict[str, Any]:
        """解析备注字段"""
        result = {}

        if not note or not isinstance(note, str):
            return result

        # 解析倍率
        multi_match = self.MULTI_PATTERN.search(note)
        if multi_match:
            try:
                result["Multi"] = float(multi_match.group(1))
            except ValueError:
                pass

        # 解析偏移量
        offset_match = self.OFFSET_PATTERN.search(note)
        if offset_match:
            try:
                result["Offset"] = int(offset_match.group(1))
            except ValueError:
                pass

        # 解析单位
        unit_match = self.UNIT_PATTERN.search(note)
        if unit_match:
            result["Unit"] = unit_match.group(1)

        return result

    def detect_device_count(self, table_dict: Dict[str, List[str]]) -> int:
        """
        检测表格中定义的设备数量
        :param table_dict: 表格数据字典
        :return: 设备数量，如果无法确定则返回 1
        """
        data_rows = [row for key, row in table_dict.items() if key != 'line_1']

        for row in data_rows:
            if len(row) < 5:
                continue

            desc_col = row[3] if len(row) > 3 else ""

            # 检查是否包含设备范围定义，如 "设备1 ~ 设备24"
            match = self.DEVICE_RANGE_PATTERN.search(desc_col)
            if match:
                device_count = int(match.group(2))
                self._logger.info(f"检测到设备范围定义: 1-{device_count}")
                return device_count

            # 检查是否包含单个设备编号
            match = self.DEVICE_COUNT_PATTERN.search(desc_col)
            if match:
                device_num = int(match.group(1))
                if device_num > 1:
                    self._logger.info(f"检测到设备编号: {device_num}")
                    return device_num

        # 如果没有找到设备范围定义，检查是否有多个地址范围行（如 Unit 设备）
        # 每行包含一个设备的地址范围
        addr_range_count = 0
        for row in data_rows:
            if len(row) >= 2:
                # 检查第二列是否包含地址范围（十进制或十六进制）
                addr_col = row[1]
                if self.RANGE_VALUE_PATTERN.search(addr_col) or self.HEX_RANGE_VALUE_PATTERN.search(addr_col):
                    addr_range_count += 1

        if addr_range_count > 1:
            self._logger.info(f"检测到 {addr_range_count} 个地址范围行")
            return addr_range_count

        return 1

    def expand_multi_device_table(self, table_dict: Dict[str, List[str]], device_count: int) -> List[
        Dict[str, List[str]]]:
        """
        将多设备表格展开为多个单设备表格
        :param table_dict: 原始多设备表格
        :param device_count: 设备数量
        :return: 展开后的单设备表格列表
        """
        if device_count <= 1:
            return [table_dict]

        data_rows = [row for key, row in table_dict.items() if key != 'line_1']

        # 查找设备地址范围定义行
        device_range_rows = []
        for row in data_rows:
            if len(row) < 4:
                continue
            desc_col = row[3] if len(row) > 3 else ""
            # 支持中文"设备"和英文"Unit"两种格式
            if '设备' in desc_col or 'unit' in desc_col.lower():
                device_range_rows.append(row)

        if not device_range_rows:
            self._logger.warning(f"未找到设备地址范围定义，无法展开多设备表格")
            return [table_dict]

        # 创建每个设备的表格
        expanded_tables = []

        for device_idx in range(device_count):
            if device_idx < len(device_range_rows):
                device_row = device_range_rows[device_idx]
                addr_str = device_row[1] if len(device_row) > 1 else ""

                # 解析设备地址范围
                range_match = self.RANGE_VALUE_PATTERN.search(addr_str)
                if range_match:
                    start_addr = int(range_match.group(1))
                    end_addr = int(range_match.group(2))
                else:
                    # 单个地址
                    start_addr = self._safe_extract_int(addr_str)
                    end_addr = start_addr

                device_table = {
                    'line_1': table_dict['line_1'].copy(),
                    '_device_info': {
                        'device_index': device_idx + 1,
                        'start_addr': start_addr,
                        'end_addr': end_addr
                    }
                }

                # 复制所有数据行
                for key, row in table_dict.items():
                    if key != 'line_1':
                        device_table[key] = row.copy()

                expanded_tables.append(device_table)
            else:
                # 超出定义范围，使用计算出的地址
                first_device_row = device_range_rows[0]
                addr_str = first_device_row[1] if len(first_device_row) > 1 else ""
                range_match = self.RANGE_VALUE_PATTERN.search(addr_str)
                if range_match:
                    base_start = int(range_match.group(1))
                    addr_increment = int(range_match.group(2)) - int(range_match.group(1)) + 1
                    start_addr = base_start + device_idx * addr_increment
                    end_addr = start_addr + addr_increment - 1
                else:
                    base_start = self._safe_extract_int(addr_str)
                    addr_increment = 1
                    start_addr = base_start + device_idx * addr_increment
                    end_addr = start_addr

                device_table = {
                    'line_1': table_dict['line_1'].copy(),
                    '_device_info': {
                        'device_index': device_idx + 1,
                        'start_addr': start_addr,
                        'end_addr': end_addr
                    }
                }

                for key, row in table_dict.items():
                    if key != 'line_1':
                        device_table[key] = row.copy()

                expanded_tables.append(device_table)

        return expanded_tables


class ModBusParser:
    """主解析器"""

    _logger = setup_logger("ModBusParser")

    def __init__(self, config_file: str = None):
        self.config_manager = ConfigManager(config_file)
        self.translation_manager = TranslationManager()
        self.table_processor = TableProcessor(self.translation_manager, self.config_manager)
        self.address_parser = AddressParser()

    def _get_device_limit(self, device_type: str, table_name: str = "") -> Optional[int]:
        """
        根据设备类型获取对应的设备数量限制
        :param device_type: 设备类型（如 BMS, FIRE, HI 等）
        :param table_name: 表格名称（用于额外判断 SBMU/MBMU）
        :return: 设备数量限制，如果没有限制则返回 None
        """
        table_name_upper = table_name.upper() if table_name else ""

        # 优先检查 SBMU/MBMU（它们的 device_type 是 BMS）
        if device_type == "BMS":
            if "SBMU" in table_name_upper:
                return self.config_manager.get("max_sbmu_devices")
            elif "MBMU" in table_name_upper:
                return self.config_manager.get("max_mbmu_devices")
            else:
                return self.config_manager.get("max_bms_devices")

        # 其他设备类型
        limit_mapping = {
            "FIRE": "max_fire_devices",
            "HI": "max_hi_devices",
            "TMS": "max_tms_devices",
            "METER_AC": "max_meter_ac_devices",
            "METER_DC": "max_meter_dc_devices",
            "TEM_HUM": "max_tem_hum_devices",
            "AIR": "max_air_devices",
            "UPS": "max_ups_devices",
            "PCS": "max_pcs_devices",
            "IO": "max_io_devices",
            "LEKAGE_TEST": "max_leakage_devices",
            "DETECTOR": "max_detector_devices",
            "DH": "max_dh_devices",
            "UNIT": "max_unit_devices"
        }

        config_key = limit_mapping.get(device_type)
        if config_key:
            return self.config_manager.get(config_key)

        return None

    def parse(self, docx_file: str, output_file: str = None) -> bool:
        """
        解析DOCX并输出JSON
        :param docx_file: DOCX文件路径
        :param output_file: 输出JSON文件路径（可选，默认为配置文件中的值）
        :return: 是否成功
        """
        # 检查python-docx是否安装
        if not HAS_DOCX:
            self._logger.error("python-docx库未安装，无法继续执行")
            return False

        # 检查文件是否存在
        if not os.path.exists(docx_file):
            self._logger.error(f"文件不存在: {docx_file}")
            print(f"\n📋 使用说明:")
            print(f"   请确保:")
            print(f"   1. 已安装 python-docx: pip install python-docx")
            print(f"   2. 将目标文档（如 通用协议-含远程下发峰谷电.docx）放在工作目录")
            print(f"   3. 运行程序时提供正确的文件路径\n")
            return False

        # 使用配置或默认值
        output_file = output_file or self.config_manager.get("output_file", "tables_to_json.json")

        # 1. 加载翻译文件
        translation_file = self.config_manager.get("translation_file", "en_to_zh.json")
        self.translation_manager.load_translation_file(translation_file)

        # 2. 提取表格
        self._logger.info(f"正在读取文件: {docx_file}")
        all_tables = self.table_processor.extract_tables(docx_file)

        if not all_tables:
            self._logger.error("未找到符合条件的表格")
            return False

        self._logger.info(f"提取到 {len(all_tables)} 个表格")

        # 3. 处理长地址块（迭代方式）
        checked_tables = self.table_processor.split_tables_iterative(all_tables)
        self._logger.info(f"处理后共 {len(checked_tables)} 个表格")

        # 4. 转换为JSON
        final_json = self._convert_to_json(checked_tables, docx_file)

        # 5. 对ReadDatas和WriteDatas按设备类型和编号排序
        final_json["ReadDatas"] = self._sort_blocks_by_device(final_json["ReadDatas"])
        final_json["WriteDatas"] = self._sort_blocks_by_device(final_json["WriteDatas"])

        # 6. 保存结果
        self._save_json(final_json, output_file)

        # 6. 保存翻译失败记录
        failure_file = self.config_manager.get("failure_file", "翻译失败字段.json")
        self.translation_manager.save_failures(failure_file)

        return True

    def _convert_to_json(self, tables: Dict[str, Dict[str, List[str]]], docx_file: str) -> Dict[str, Any]:
        """将表格转换为JSON"""
        self._logger.info(f"开始转换为JSON...")
        for table_name, line_dict in tables.items():
            is_dev_range = line_dict.get('_is_device_range_table', False)
            dev_rows = line_dict.get('_device_range_rows', [])
            has_line1 = 'line_1' in line_dict
            self._logger.debug(
                f"表格 '{table_name}': is_device_range={is_dev_range}, device_range_rows={len(dev_rows)}")
        """将表格转换为JSON"""
        final_json = {
            "comment": os.path.basename(docx_file),
            "ReadDatas": [],
            "WriteDatas": []
        }

        # 分类表格：设备范围定义表 vs 寄存器定义表
        device_range_tables = {}  # {table_key: device_range_rows}
        register_tables = {}  # {table_key: line_dict}

        for table_name, line_dict in tables.items():
            self._logger.debug(
                f"表格 '{table_name}': is_device_range={line_dict.get('_is_device_range_table', False)}, device_range_rows={len(line_dict.get('_device_range_rows', []))}")
            is_dev_range_table = line_dict.get('_is_device_range_table', False)
            device_range_rows = line_dict.get('_device_range_rows', [])

            if is_dev_range_table and device_range_rows:
                # 设备范围定义表格 - 直接存储
                device_range_tables[table_name] = device_range_rows
                continue

            # 寄存器定义表格 - 需要验证表头
            header_cells = line_dict.get('line_1', [])
            is_valid, table_lang = self.table_processor.validate_table_header(header_cells)

            if not is_valid:
                continue

            data_rows = [row for key, row in line_dict.items() if
                         key != 'line_1' and key != '_device_range_rows' and key != '_is_device_range_table' and row[2]]
            if data_rows:
                register_tables[table_name] = {
                    'data_rows': data_rows,
                    'table_lang': table_lang
                }
                self._logger.info(f"添加寄存器表格：{table_name}, data_rows 数量={len(data_rows)}")
            else:
                self._logger.warning(f"跳过表格 {table_name}: 没有有效的 data_rows (row[2] 为空)")

        # 建立设备范围表与寄存器定义表的关联
        # 通过 heading 名称匹配 - 使用第一个下划线之前的部分作为主 heading（Heading 1）
        table_keys_by_heading = defaultdict(list)
        for table_name in list(device_range_tables.keys()) + list(register_tables.keys()):
            # 使用第一个下划线之前的部分作为主 heading
            heading = table_name.split('_')[0] if '_' in table_name else table_name
            table_keys_by_heading[heading].append(table_name)

        # 处理每个寄存器定义表
        for table_name, register_info in register_tables.items():
            data_rows = register_info['data_rows']
            table_lang = register_info['table_lang']

            # 查找对应的设备范围定义 - 使用多层匹配策略
            device_range_rows = None

            # 策略1: 尝试使用完整前缀匹配（去掉最后的数字后缀）
            base_name = table_name
            while base_name and base_name[-1].isdigit():
                base_name = base_name[:-1]
            if base_name.endswith('_'):
                base_name = base_name[:-1]

            # 尝试匹配设备范围表格（将 RegisterDefinition 替换为 AddressAllocationTables 或 DeviceAddressRange）
            range_table_name_candidates = []
            if 'RegisterDefinition' in base_name:
                # 判断是否为MBMU/SBMU寄存器定义表格
                is_mbmu_table = 'MBMURegisterDefinition' in base_name
                is_sbmu_table = 'SBMURegisterDefinition' in base_name

                # 优先查找设备范围表格
                if is_mbmu_table or is_sbmu_table:
                    # 8单柜文档结构：优先使用MultipleBMSSystems表格（包含5个BMS系统）
                    has_multiple_bms = any('MultipleBMSSystems' in key for key in device_range_tables.keys())

                    if has_multiple_bms:
                        # 8单柜文档：使用MultipleBMSSystems表格进行展开
                        multiple_bms_candidate = base_name.replace('RegisterDefinition_MBMURegisterDefinition',
                                                                   'MultipleBMSSystems_AddressAllocationTables')
                        multiple_bms_candidate = multiple_bms_candidate.replace(
                            'RegisterDefinition_SBMURegisterDefinition', 'MultipleBMSSystems_AddressAllocationTables')
                        range_table_name_candidates.insert(0, multiple_bms_candidate)  # 优先匹配
                        self._logger.info(f"表格 '{table_name}' 使用8单柜文档结构，优先匹配MultipleBMSSystems表格")
                    else:
                        # 10单柜文档结构：查找包含MBMU/SBMU设备名称的设备范围表格
                        target_device_type = 'MBMU' if is_mbmu_table else 'SBMU'
                        found_specific_table = False

                        for range_table_name, range_rows in device_range_tables.items():
                            if range_rows and any(
                                    row and row[-1] and target_device_type in row[-1].upper() for row in range_rows):
                                # 找到了包含目标设备类型的表格
                                device_range_rows = range_rows
                                self._logger.info(
                                    f"表格 '{table_name}' 找到包含{target_device_type}设备的范围表: {range_table_name}")
                                found_specific_table = True
                                break

                        if found_specific_table:
                            # 已经找到了合适的设备范围表格，跳过其他匹配策略
                            pass
                else:
                    # 普通寄存器定义表格
                    # 英文文档
                    range_table_name_candidates.append(
                        base_name.replace('RegisterDefinition', 'AddressAllocationTables'))
                    range_table_name_candidates.append(
                        base_name.replace('RegisterDefinition', 'DeviceAddressRangeandQuantity'))
                    # 中文文档
                    range_table_name_candidates.append(base_name.replace('_寄存器定义', '_设备数量与地址范围定义'))

            # 策略2: 使用第一个下划线之前的部分作为主 heading
            heading = table_name.split('_')[0] if '_' in table_name else table_name
            related_keys = table_keys_by_heading.get(heading, [])

            # 先尝试精确匹配候选名称
            for candidate in range_table_name_candidates:
                if candidate in device_range_tables:
                    device_range_rows = device_range_tables[candidate]
                    self._logger.info(f"表格 '{table_name}' 找到精确匹配的设备范围表: {candidate}")
                    break

            # 如果没有找到精确匹配，遍历相关表格
            if device_range_rows is None:
                for key in related_keys:
                    if key in device_range_tables:
                        # 优先选择包含 AddressAllocationTables 或 DeviceAddressRange 的表格
                        if 'AddressAllocationTables' in key or 'DeviceAddressRange' in key or '设备数量与地址范围' in key:
                            device_range_rows = device_range_tables[key]
                            self._logger.info(f"表格 '{table_name}' 找到相关设备范围表: {key}")
                            break

            # 如果还是没有找到，取第一个匹配的设备范围表
            if device_range_rows is None and related_keys:
                for key in related_keys:
                    if key in device_range_tables:
                        device_range_rows = device_range_tables[key]
                        self._logger.info(f"表格 '{table_name}' 使用默认设备范围表：{key}")
                        break

            if device_range_rows and len(device_range_rows) > 1:
                # 根据表格名称和文档结构决定如何处理设备范围
                table_name_upper = table_name.upper() if table_name else ""
                filtered_device_range_rows = []

                # 检查当前设备范围表格中是否包含MBMU/SBMU设备名称
                has_mbumu_device = any(row and row[-1] and 'MBMU' in row[-1].upper() for row in device_range_rows)
                has_sbmu_device = any(row and row[-1] and 'SBMU' in row[-1].upper() for row in device_range_rows)

                # 检查设备范围表格名称是否包含MultipleBMSSystems（8单柜文档特征）
                range_table_name = ""
                for key, rows in device_range_tables.items():
                    if rows is device_range_rows:
                        range_table_name = key
                        break
                is_multiple_bms = 'MultipleBMSSystems' in range_table_name

                # 检查是否为10单柜文档结构：有多个AddressAllocationTables表格（_2, _3等）但没有MultipleBMSSystems
                has_multiple_range_tables = any(
                    'AddressAllocationTables_' in key for key in device_range_tables.keys()) and not any(
                    'MultipleBMSSystems' in key for key in device_range_tables.keys())

                if 'SBMUREGISTERDEFINITION' in table_name_upper:
                    if has_sbmu_device and not has_multiple_range_tables:
                        # 设备范围表格已经包含SBMU设备（如SingleBMSSystems），且不是10单柜结构
                        filtered_device_range_rows = [row for row in device_range_rows if
                                                      row and row[-1] and 'SBMU' in row[-1].upper()]
                        self._logger.info(
                            f"SBMU 表格：直接使用设备范围表格中的 {len(filtered_device_range_rows)} 个SBMU设备")
                    elif is_multiple_bms:
                        # 8单柜文档结构：设备范围表格是MultipleBMSSystems（只有BMS1~5），需要展开
                        # 每个BMS系统有8个SBMU，所以生成 5 × 8 = 40 个设备
                        bms_count = len(device_range_rows)
                        expanded_rows = []

                        for bms_idx in range(bms_count):
                            bms_row = device_range_rows[bms_idx]
                            bms_num = bms_idx + 1

                            # 为每个BMS系统生成8个SBMU
                            for sbmu_idx in range(8):
                                sbmu_num = sbmu_idx + 1
                                # 复制BMS行作为基础
                                new_row = bms_row.copy()
                                # 修改设备名称
                                new_row[-1] = f"BMS{bms_num}-SBMU{sbmu_num}"
                                expanded_rows.append(new_row)

                        filtered_device_range_rows = expanded_rows
                        self._logger.info(
                            f"SBMU 表格：展开 {bms_count} 个BMS系统 × 8个SBMU = {len(expanded_rows)} 个设备")
                    elif has_multiple_range_tables and has_sbmu_device:
                        # 10单柜文档结构：有多个AddressAllocationTables表格
                        # 需要从所有包含SBMU的设备范围表格中收集设备
                        expanded_rows = []
                        bms_system_num = 0
                        sbmu_rows_list = []

                        for range_key, range_rows in device_range_tables.items():
                            if 'AddressAllocationTables' in range_key and range_rows:
                                sbmu_rows = [row for row in range_rows if row and row[-1] and 'SBMU' in row[-1].upper()]
                                if sbmu_rows:
                                    bms_system_num += 1
                                    expanded_rows.extend(sbmu_rows)
                                    sbmu_rows_list.append(sbmu_rows)

                        # 检查AddressAllocationTables中的BMS系统总数
                        total_bms_count = 0
                        for range_key, range_rows in device_range_tables.items():
                            if range_key == 'DetailedDefinitionofBMSMessage_AddressAllocationTables' and range_rows:
                                total_bms_count = len(range_rows)
                                break

                        # 如果现有设备数量不足，复制补充
                        if sbmu_rows_list and total_bms_count > bms_system_num:
                            template_sbmu_rows = sbmu_rows_list[-1]  # 使用最后一个作为模板
                            for bms_idx in range(bms_system_num, total_bms_count):
                                bms_num = bms_idx + 1
                                for sbmu_row in template_sbmu_rows:
                                    new_row = sbmu_row.copy()
                                    # 修改设备名称，替换BMS编号
                                    old_name = new_row[-1]
                                    new_name = re.sub(r'BMS\d+-SBMU', f'BMS{bms_num}-SBMU', old_name)
                                    new_row[-1] = new_name
                                    expanded_rows.append(new_row)
                            self._logger.info(f"SBMU 表格：补充 {total_bms_count - bms_system_num} 个BMS系统的设备")

                        filtered_device_range_rows = expanded_rows
                        self._logger.info(
                            f"SBMU 表格：从 {total_bms_count} 个BMS系统收集到 {len(expanded_rows)} 个SBMU设备")
                    else:
                        # 其他文档结构：直接使用设备范围表格
                        filtered_device_range_rows = device_range_rows
                elif 'MBMUREGISTERDEFINITION' in table_name_upper:
                    if has_mbumu_device and not has_multiple_range_tables:
                        # 设备范围表格已经包含MBMU设备，且不是10单柜结构
                        filtered_device_range_rows = [row for row in device_range_rows if
                                                      row and row[-1] and 'MBMU' in row[-1].upper()]
                        self._logger.info(
                            f"MBMU 表格：直接使用设备范围表格中的 {len(filtered_device_range_rows)} 个MBMU设备")
                    elif has_multiple_range_tables and has_mbumu_device:
                        # 10单柜文档结构：从所有包含MBMU的设备范围表格中收集设备
                        expanded_rows = []
                        bms_system_num = 0
                        mbmu_rows_list = []

                        for range_key, range_rows in device_range_tables.items():
                            if 'AddressAllocationTables' in range_key and range_rows:
                                mbmu_rows = [row for row in range_rows if row and row[-1] and 'MBMU' in row[-1].upper()]
                                if mbmu_rows:
                                    bms_system_num += 1
                                    expanded_rows.extend(mbmu_rows)
                                    mbmu_rows_list.append(mbmu_rows)

                        # 检查AddressAllocationTables中的BMS系统总数
                        total_bms_count = 0
                        for range_key, range_rows in device_range_tables.items():
                            if range_key == 'DetailedDefinitionofBMSMessage_AddressAllocationTables' and range_rows:
                                total_bms_count = len(range_rows)
                                break

                        # 如果现有设备数量不足，复制补充
                        if mbmu_rows_list and total_bms_count > bms_system_num:
                            template_mbmu_rows = mbmu_rows_list[-1]  # 使用最后一个作为模板
                            for bms_idx in range(bms_system_num, total_bms_count):
                                bms_num = bms_idx + 1
                                for mbmu_row in template_mbmu_rows:
                                    new_row = mbmu_row.copy()
                                    # 修改设备名称，替换BMS编号
                                    old_name = new_row[-1]
                                    new_name = re.sub(r'BMS\d+-MBMU', f'BMS{bms_num}-MBMU', old_name)
                                    new_row[-1] = new_name
                                    expanded_rows.append(new_row)
                            self._logger.info(f"MBMU 表格：补充 {total_bms_count - bms_system_num} 个BMS系统的设备")

                        filtered_device_range_rows = expanded_rows
                        self._logger.info(
                            f"MBMU 表格：从 {total_bms_count} 个BMS系统收集到 {len(expanded_rows)} 个MBMU设备")
                    else:
                        # 设备范围表格是MultipleBMSSystems（只有BMS1~5），每个BMS有1个MBMU
                        filtered_device_range_rows = device_range_rows
                else:
                    # 其他表格：不过滤
                    filtered_device_range_rows = device_range_rows

                # 多设备表格：为每个设备生成ReadBlock
                device_count = len(filtered_device_range_rows)
                self._logger.info(f"表格 '{table_name}' 检测到 {device_count} 个设备，开始展开...")
                self._logger.debug(f"设备范围行数据前2行：{filtered_device_range_rows[:2]}")

                # 应用设备数量限制
                # 获取当前表格的设备类型
                device_type = self.translation_manager.get_device_type(table_name)

                # 根据设备类型获取对应的限制配置
                effective_limit = self._get_device_limit(device_type, table_name)

                # 如果没有找到特定设备类型的限制，使用全局限制
                if effective_limit is None:
                    effective_limit = self.config_manager.get("max_devices")

                # 如果有限制，截断设备列表
                if effective_limit is not None and effective_limit > 0 and device_count > effective_limit:
                    original_count = device_count
                    filtered_device_range_rows = filtered_device_range_rows[:effective_limit]
                    device_count = len(filtered_device_range_rows)
                    self._logger.info(
                        f"应用设备数量限制：{table_name} 从 {original_count} 个设备限制为 {device_count} 个")

                for device_idx, device_row in enumerate(filtered_device_range_rows):
                    # 解析设备地址范围（支持多个地址范围列）
                    addr_ranges = []

                    # 根据表格列数决定如何解析地址范围
                    # 6列表格：列1和列3都是地址范围（如BMS）
                    # 3列表格：只有列1是地址范围（如UPS、IO、PCS）
                    if len(device_row) >= 6:
                        # 6列表格：检查列 1（索引 1）和列 3（索引 3）的地址范围
                        for col_idx in [1, 3]:
                            if len(device_row) > col_idx:
                                addr_str = device_row[col_idx]
                                self._logger.debug(f"设备 {device_idx + 1} 列{col_idx} 地址: {repr(addr_str)}")
                                range_match = self.table_processor.RANGE_VALUE_PATTERN.search(addr_str)
                                if range_match:
                                    start_addr = int(range_match.group(1))
                                    end_addr = int(range_match.group(2))
                                    addr_ranges.append((start_addr, end_addr))
                    elif len(device_row) >= 3:
                        # 3列表格：只检查列 1（索引 1）的地址范围
                        col_idx = 1
                        addr_str = device_row[col_idx]
                        self._logger.debug(f"设备 {device_idx + 1} 列{col_idx} 地址: {repr(addr_str)}")
                        range_match = self.table_processor.RANGE_VALUE_PATTERN.search(addr_str)
                        if range_match:
                            start_addr = int(range_match.group(1))
                            end_addr = int(range_match.group(2))
                            addr_ranges.append((start_addr, end_addr))

                    # 如果没有找到范围，尝试直接提取整数
                    if not addr_ranges:
                        addr_str = device_row[1] if len(device_row) > 1 else ""
                        start_addr = self.table_processor._safe_extract_int(addr_str)
                        if start_addr is not None:
                            addr_ranges.append((start_addr, start_addr))

                    # 从设备范围表格中提取设备名称（最后一列）
                    device_name = device_row[-1] if device_row else ""
                    self._logger.debug(f"设备 {device_idx + 1} 名称：{device_name}")

                    # 确定设备编号
                    # 使用设备索引作为全局编号，这样可以正确处理不同数量的SBMU
                    device_id = device_idx + 1  # 使用索引 + 1作为全局编号

                    # 根据设备名称和表格名称判断：SBMU 使用 BMS_ONE 前缀，MBMU 保持 BMS 前缀
                    device_type = self.translation_manager.get_device_type(table_name)
                    device_label = f"_{device_id}"

                    # 检查设备名称或表格名称是否包含 SBMU
                    device_name_upper = device_name.upper() if device_name else ""
                    table_name_upper = table_name.upper() if table_name else ""
                    if device_type.startswith("BMS") and ("SBMU" in device_name_upper or "SBMU" in table_name_upper):
                        device_type = "BMS_ONE"
                    # MBMU表格保持BMS前缀

                    # 为每个地址范围创建 ReadBlocks
                    for start_addr, end_addr in addr_ranges:
                        self._logger.debug(
                            f"创建 {device_type}{device_label} 地址范围 {start_addr}-{end_addr} 的 ReadBlocks")
                        read_blocks = self._create_read_blocks(
                            device_type + device_label,
                            start_addr,
                            end_addr,
                            data_rows,
                            table_lang,
                            table_name + device_label
                        )
                        final_json["ReadDatas"].extend(read_blocks)

                    # 创建当前设备的 WriteBlock
                    write_blocks = self._create_write_blocks(
                        device_type + device_label,
                        data_rows,
                        table_lang,
                        table_name + device_label,
                        start_addr,  # 传入设备起始地址
                        end_addr  # 传入设备结束地址
                    )
                    final_json["WriteDatas"].extend(write_blocks)
            else:
                # 单设备表格：按原有逻辑处理
                if not data_rows:
                    continue

                # 定义表格名称大写形式（后续会用到）
                table_name_upper = table_name.upper() if table_name else ""

                # 检查设备数量限制（单设备表格只生成1个设备，如果限制为0则跳过）
                device_type = self.translation_manager.get_device_type(table_name)
                effective_limit = self._get_device_limit(device_type, table_name)

                # 如果没有找到特定设备类型的限制，使用全局限制
                if effective_limit is None:
                    effective_limit = self.config_manager.get("max_devices")

                # 如果限制为0，则跳过该表格（处理None的情况）
                if effective_limit is not None and effective_limit == 0:
                    self._logger.info(f"跳过单设备表格 {table_name}：设备数量限制为0")
                    continue

                # 提取地址范围
                start_addr = self.table_processor._safe_extract_int(data_rows[0][1])
                end_addr = self.address_parser.extract_end_address(self.table_processor.clean_text(data_rows[-1][1]))
                device_type = self.translation_manager.get_device_type(table_name)

                # 根据表格名称判断：SBMU表格使用BMS_ONE前缀，MBMU表格保持BMS前缀
                if device_type.startswith("BMS") and "SBMU" in table_name_upper:
                    # SBMU表格使用BMS_ONE前缀
                    device_type = "BMS_ONE"
                # MBMU表格保持BMS前缀

                # 单设备表格默认使用设备编号1
                device_type_with_id = f"{device_type}_1"

                # 创建ReadData块
                read_blocks = self._create_read_blocks(device_type_with_id, start_addr, end_addr, data_rows, table_lang,
                                                       table_name)
                final_json["ReadDatas"].extend(read_blocks)

                # 创建WriteData块
                write_blocks = self._create_write_blocks(device_type_with_id, data_rows, table_lang, table_name,
                                                         start_addr,
                                                         end_addr)
                final_json["WriteDatas"].extend(write_blocks)

        return final_json

    def _create_read_blocks(self, device_type: str, start_addr: int, end_addr: int,
                            data_rows: List[List[str]], table_lang: str,
                            table_name: str = "") -> List[Dict[str, Any]]:
        """创建读取数据块（支持多个块）"""
        modbus_params = self.config_manager.get_modbus_params()

        # 计算设备地址范围大小
        device_range_size = end_addr - start_addr + 1

        # 先筛选出属于当前设备地址范围且为RO的寄存器，并计算每个数据项的长度
        ro_rows = []
        device_range_size = end_addr - start_addr + 1

        # 计算寄存器定义表格的地址范围（用于计算偏移量）
        # 包括所有寄存器，不仅仅是RO寄存器
        reg_def_addrs = []
        for row in data_rows:
            hex_addr_str = row[0]
            dec_addr_str = row[1]

            # 优先使用十六进制地址
            if hex_addr_str:
                if '.' in hex_addr_str:
                    addr_value = int(hex_addr_str.split('.')[0], 16)
                    reg_def_addrs.append(addr_value)
                else:
                    # 检查是否为十六进制地址范围
                    hex_range_match = self.table_processor.HEX_RANGE_VALUE_PATTERN.search(hex_addr_str)
                    if hex_range_match:
                        start = int(hex_range_match.group(1), 16)
                        end = int(hex_range_match.group(2), 16)
                        # 添加范围内的所有地址
                        for addr in range(start, end + 1):
                            reg_def_addrs.append(addr)
                    else:
                        addr_value = int(hex_addr_str, 16) if hex_addr_str else None
                        if addr_value is not None:
                            reg_def_addrs.append(addr_value)

        # 计算寄存器定义表格的起始地址和偏移量
        reg_def_base_addr = min(reg_def_addrs) if reg_def_addrs else None
        reg_def_end_addr = max(reg_def_addrs) if reg_def_addrs else None
        reg_def_size = reg_def_end_addr - reg_def_base_addr + 1 if reg_def_base_addr is not None else 0

        # 计算偏移量（直接使用寄存器定义的最小地址作为基准）
        offset = None
        if reg_def_base_addr is not None:
            offset = start_addr - reg_def_base_addr
            self._logger.debug(
                f"偏移量: {offset} (设备起始: {start_addr}, 寄存器定义起始: {reg_def_base_addr})")

        for row in data_rows:
            if row[2] != 'RO':
                continue
            # 解析寄存器地址
            addr_str = row[1]
            # 提取整数部分（处理位地址如 "6.0"）
            if '.' in addr_str:
                addr_value = int(addr_str.split('.')[0])
            else:
                addr_value = self.table_processor._safe_extract_int(addr_str)

            if addr_value is not None:
                abs_reg_addr = None

                # 判断地址类型：如果地址值 >= 起始地址，说明是绝对地址
                if addr_value >= start_addr:
                    # 绝对地址模式
                    if start_addr <= addr_value <= end_addr:
                        abs_reg_addr = addr_value
                else:
                    # 相对地址模式
                    # 检查相对地址是否在第一个范围内（0到device_range_size-1）
                    if 0 <= addr_value < device_range_size:
                        abs_reg_addr = start_addr + addr_value
                    # 检查相对地址是否在第二个范围内（device_range_size到device_range_size*2-1）
                    elif device_range_size <= addr_value < device_range_size * 2:
                        abs_reg_addr = start_addr + (addr_value - device_range_size)

                # 使用偏移量映射（适用于所有设备类型）
                if abs_reg_addr is None and offset is not None:
                    # 检查地址是否在寄存器定义表格的地址范围内
                    if reg_def_base_addr <= addr_value <= reg_def_end_addr:
                        # 计算相对于寄存器定义起始地址的偏移
                        offset_in_reg_def = addr_value - reg_def_base_addr
                        # 映射到设备地址范围
                        abs_reg_addr = start_addr + offset_in_reg_def

                if abs_reg_addr is not None:
                    # 计算数据项占用的寄存器数量
                    data_size = self.table_processor._safe_extract_int(row[4])
                    if data_size is None:
                        data_size = 2  # 默认2字节（1个寄存器）
                    # 计算寄存器数量（每个寄存器16位=2字节）
                    reg_count = (data_size + 1) // 2  # 向上取整
                    ro_rows.append((abs_reg_addr, reg_count, row))

        # 如果没有符合条件的寄存器，返回空列表
        if not ro_rows:
            return []

        # 按绝对寄存器地址排序
        ro_rows.sort(key=lambda x: x[0])

        # 创建地址块
        max_length = self.table_processor.MAX_BLOCK_LENGTH
        blocks = []
        i = 0

        while i < len(ro_rows):
            abs_reg_addr, reg_count, row = ro_rows[i]

            # 如果当前数据项需要的寄存器数量超过最大块长度，拆分为多个块
            if reg_count > max_length:
                # 大数据项：拆分为多个不超过max_length的块
                remaining_reg_count = reg_count
                current_addr = abs_reg_addr

                # 解析备注中的子范围信息（如"0x20A0 ~ 0x20AF：1#电芯电压~16#电芯电压数据"）
                note = row[6] if len(row) > 6 else ""
                sub_ranges = self._parse_sub_ranges_from_note(note)

                block_index = 0
                while remaining_reg_count > 0:
                    # 计算当前块的长度（不超过max_length）
                    block_length = min(remaining_reg_count, max_length)
                    block_start_addr = current_addr
                    block_end_addr = current_addr + block_length - 1

                    # 根据备注信息生成块名称
                    block_comment = self._generate_block_comment(device_type, row[5], block_start_addr, block_end_addr,
                                                                 sub_ranges, block_index)

                    read_block = {
                        "Comment": block_comment,
                        "Interval": modbus_params["Interval"],
                        "Group": modbus_params["Group"],
                        "Priority": modbus_params["Priority"],
                        "SlaveID": modbus_params["SlaveID"],
                        "Function": modbus_params["Function"],
                        "Address": block_start_addr,
                        "Length": block_length,
                        "Parser": []
                    }

                    # 设置 base_addr 为当前块的起始地址
                    self.address_parser.base_addr = block_start_addr

                    # 为每个块创建对应的parser项
                    parser_item = self._create_parser_item_for_split_block(device_type, row, table_lang, table_name,
                                                                           abs_reg_addr, block_start_addr, block_length,
                                                                           sub_ranges, block_index)
                    if parser_item:
                        read_block["Parser"].append(parser_item)

                    blocks.append(read_block)

                    # 更新剩余寄存器数量和当前地址
                    remaining_reg_count -= block_length
                    current_addr += block_length
                    block_index += 1

                i += 1
                continue

            # 普通情况：收集当前块的所有数据项
            current_block_items = [(abs_reg_addr, reg_count, row)]
            current_block_end = abs_reg_addr + reg_count - 1
            j = i + 1

            while j < len(ro_rows):
                next_addr, next_reg_count, next_row = ro_rows[j]
                # 检查下一个数据项是否能放入当前块
                next_end = next_addr + next_reg_count - 1
                new_block_end = max(current_block_end, next_end)
                block_length = new_block_end - abs_reg_addr + 1

                # 如果放入后不超过最大块长度，且地址是连续的或接近的
                if block_length <= max_length:
                    current_block_items.append((next_addr, next_reg_count, next_row))
                    current_block_end = new_block_end
                    j += 1
                else:
                    break

            # 创建当前块
            block_start_addr = abs_reg_addr
            block_end_addr = current_block_end
            block_length = block_end_addr - block_start_addr + 1

            read_block = {
                "Comment": f"{device_type}_地址块范围{block_start_addr}-{block_end_addr}",
                "Interval": modbus_params["Interval"],
                "Group": modbus_params["Group"],
                "Priority": modbus_params["Priority"],
                "SlaveID": modbus_params["SlaveID"],
                "Function": modbus_params["Function"],
                "Address": block_start_addr,
                "Length": block_length,
                "Parser": []
            }

            # 设置 base_addr 为当前块的起始地址
            self.address_parser.base_addr = block_start_addr

            for item_addr, item_reg_count, item_row in current_block_items:
                parser_item = self._create_parser_item(device_type, item_row, table_lang, table_name, item_addr)
                if parser_item:
                    read_block["Parser"].append(parser_item)

            blocks.append(read_block)
            i = j

        return blocks

    def _create_write_blocks(self, device_type: str, data_rows: List[List[str]],
                             table_lang: str, table_name: str = "",
                             start_addr: int = 0, end_addr: int = None) -> List[Dict[str, Any]]:
        """创建写入数据块（支持多设备地址范围筛选）"""
        blocks = []

        # 设置 base_addr 为设备起始地址
        self.address_parser.base_addr = start_addr

        # 计算寄存器定义表格的地址范围（用于计算偏移量）
        reg_def_addrs = []
        for row in data_rows:
            hex_addr_str = row[0]
            dec_addr_str = row[1]

            # 优先使用十六进制地址
            if hex_addr_str:
                if '.' in hex_addr_str:
                    addr_value = int(hex_addr_str.split('.')[0], 16)
                    reg_def_addrs.append(addr_value)
                else:
                    try:
                        addr_value = int(hex_addr_str, 16)
                        reg_def_addrs.append(addr_value)
                    except ValueError:
                        pass
            elif dec_addr_str:
                try:
                    addr_value = int(dec_addr_str.split('.')[0]) if '.' in dec_addr_str else int(dec_addr_str)
                    reg_def_addrs.append(addr_value)
                except ValueError:
                    pass

        # 计算寄存器定义的基准地址和偏移量
        reg_def_base_addr = min(reg_def_addrs) if reg_def_addrs else 0
        offset = start_addr - reg_def_base_addr

        for row in data_rows:
            if row[2] not in ('WO', 'RW', 'R/W'):
                continue

            # 解析寄存器地址
            addr_str = row[1]
            try:
                addr_value = int(addr_str.split('.')[0]) if '.' in addr_str else int(addr_str)
            except ValueError:
                continue

            # 如果指定了地址范围，筛选在范围内的寄存器
            if end_addr is not None:
                # 判断地址是否在设备范围内
                abs_addr = None

                # 尝试绝对地址模式
                if addr_value >= start_addr and addr_value <= end_addr:
                    abs_addr = addr_value
                else:
                    # 尝试相对地址模式（使用偏移量）
                    if reg_def_base_addr <= addr_value <= (reg_def_base_addr + (end_addr - start_addr)):
                        abs_addr = start_addr + (addr_value - reg_def_base_addr)

                if abs_addr is None:
                    continue  # 不在当前设备范围内，跳过

            else:
                # 单设备模式，使用偏移量计算绝对地址
                abs_addr = start_addr + (addr_value - reg_def_base_addr)

            parser_item = self._create_parser_item(device_type, row, table_lang, table_name)
            if not parser_item:
                continue

            # 验证写操作条件：仅支持单寄存器（BitLength <= 16）且起始位为 0
            start_bit = parser_item["StartBit"]
            bit_length = parser_item["BitLength"]
            if bit_length > 16 or start_bit % 16 != 0:
                self._logger.warning(f"写操作不支持起始位 {start_bit} 或位长度 {bit_length}，跳过")
                continue

            value_map = self.table_processor.extract_value_map(row[6])
            comment = parser_item["Comment"]
            if value_map:
                comment = f"{comment}_valueMap:{value_map}"

            modbus_params = self.config_manager.get_write_modbus_params()

            # 根据BitLength选择功能码和Length
            if bit_length <= 16:
                function_code = 6  # 写单个寄存器
                length = 1
            else:
                function_code = 16  # 写多个寄存器
                length = (bit_length + 15) // 16  # 向上取整

            write_block = {
                "Name": parser_item["Name"],
                "Comment": self.table_processor.clean_text(comment),
                "MsgName": parser_item["Name"],
                "Address": abs_addr,  # 使用计算出的绝对地址
                "Length": length,
                "SlaveID": modbus_params["SlaveID"],
                "Function": function_code,
                "Priority": modbus_params["Priority"],
                "Creators": [{
                    "Name": parser_item["Name"],
                    "StartBit": start_bit % 16,  # 寄存器内的起始位
                    "BitLength": bit_length,
                    "Offset": parser_item.get("Offset", 0),
                    "Multi": parser_item.get("Multi", 0),
                    "Unit": parser_item.get("Unit", 0),
                    "Comment": self.table_processor.clean_text(row[6]),
                    "Enable": True,
                    "Data": 0,
                    "Checker": {
                        "Name": parser_item["Name"],
                        "IsCheck": True,
                        "CheckTime": 1000,
                        "CheckCnt": 60,
                        "Type": 3,
                        "ValueMap": value_map
                    }
                }]
            }

            blocks.append(write_block)

        return blocks

    def _create_parser_item(self, device_type: str, row: List[str], table_lang: str,
                            table_name: str = "", abs_reg_addr: int = None) -> Optional[Dict[str, Any]]:
        """创建解析器项"""
        # 计算StartBit
        if abs_reg_addr is not None:
            # 使用绝对地址计算相对于当前块起始地址的偏移
            start_bit = (abs_reg_addr - self.address_parser.base_addr) * 16

            # 检查是否有位偏移（如 "6.1" 表示第6个寄存器的第1位）
            addr_str = str(row[1]).strip()
            if '.' in addr_str:
                try:
                    parts = addr_str.split('.')
                    if len(parts) == 2:
                        bit_offset = int(parts[1])
                        if 0 <= bit_offset < 16:
                            start_bit += bit_offset
                except ValueError:
                    pass
        else:
            # 使用原始的地址解析方法
            start_bit = self.address_parser.parse_address_to_startbit(row[1])

        if start_bit is None:
            return None

        # 计算BitLength
        if row[3] == "bit":
            bit_length = int(row[4]) if row[4].isdigit() else 1
        else:
            byte_count = self.table_processor._safe_extract_int(row[4])
            bit_length = byte_count * 8

        # 获取数据类型
        data_type_str = row[3].lower() if row[3] else ""
        if data_type_str in self.translation_manager.DATA_TYPE_ENUM:
            pre_type = self.translation_manager.DATA_TYPE_ENUM[data_type_str]
        else:
            self._logger.warning(f"无法识别的数据类型 '{row[3]}'，跳过该行")
            return None

        # 翻译字段名
        field_name = row[5]
        use_device_type = device_type

        if table_lang == "zh":
            translated, success = self.translation_manager.translate(field_name, "en")
            comment = f"{use_device_type}_{field_name}"
            name = f"{use_device_type}_{translated}"
        else:
            translated, success = self.translation_manager.translate(field_name, "zh")
            comment = f"{use_device_type}_{translated}"
            name = f"{use_device_type}_{field_name}"

        if not success:
            self.translation_manager.record_failure(field_name, translated, context=table_name)

        # 清理名称
        name = self.table_processor.clean_text(name)
        comment = comment.replace(".", "_").replace("/", "_").replace(":", "_")
        name = name.replace(".", "_").replace("/", "_").replace(":", "_")

        parser_item = {
            "Comment": comment,
            "Name": name,
            "PreType": pre_type,
            "Type": 10,
            "StartBit": start_bit,
            "BitLength": bit_length
        }

        # 添加备注解析结果
        note_info = self.table_processor.parse_note(row[6])
        parser_item.update(note_info)

        return parser_item

    def _parse_sub_ranges_from_note(self, note: str) -> List[Dict[str, Any]]:
        """
        解析备注中的子范围信息
        例如："0x20A0 ~ 0x20AF：1#电芯电压~16#电芯电压数据"
        返回：[{"start_addr": 8352, "end_addr": 8367, "desc": "1#电芯电压~16#电芯电压数据"}, ...]
        """
        sub_ranges = []
        if not note:
            return sub_ranges

        import re

        # 匹配十六进制地址范围和描述
        # 模式：0xXXXX ~ 0xXXXX：描述
        pattern = r'0x([0-9A-Fa-f]+)\s*[~-]\s*0x([0-9A-Fa-f]+)\s*[：:]\s*([^\n]+)'
        matches = re.findall(pattern, note)

        for match in matches:
            try:
                start_addr = int(match[0], 16)
                end_addr = int(match[1], 16)
                desc = match[2].strip()
                sub_ranges.append({
                    'start_addr': start_addr,
                    'end_addr': end_addr,
                    'desc': desc
                })
            except ValueError:
                continue

        # 按起始地址排序
        sub_ranges.sort(key=lambda x: x['start_addr'])
        return sub_ranges

    def _generate_block_comment(self, device_type: str, field_name: str,
                                block_start_addr: int, block_end_addr: int,
                                sub_ranges: List[Dict[str, Any]], block_index: int) -> str:
        """
        根据备注信息生成块名称
        """
        # 根据地址计算电芯范围（每个电芯占用1个寄存器=2字节）
        if sub_ranges:
            first_addr = sub_ranges[0]['start_addr']
            # 计算块起始地址对应的电芯起始编号（每个寄存器对应1个电芯）
            start_cell = (block_start_addr - first_addr) + 1
            # 计算块结束地址对应的电芯结束编号
            end_cell = (block_end_addr - first_addr) + 1
            return f"{device_type}_{field_name}_地址块范围{block_start_addr}-{block_end_addr}_{start_cell}#电芯~{end_cell}#电芯"
        else:
            # 使用默认格式，添加块索引
            return f"{device_type}_{field_name}_地址块范围{block_start_addr}-{block_end_addr}"

    def _create_parser_item_for_split_block(self, device_type: str, row: List[str], table_lang: str,
                                            table_name: str, original_addr: int, block_start_addr: int,
                                            block_length: int, sub_ranges: List[Dict[str, Any]],
                                            block_index: int) -> Optional[Dict[str, Any]]:
        """
        为拆分的块创建parser项
        """
        block_end_addr = block_start_addr + block_length - 1

        # 计算当前块的BitLength（每个寄存器16位）
        bit_length = block_length * 16

        # 计算StartBit（相对于当前块起始地址的偏移）
        start_bit = 0  # 在当前块内始终从0开始

        # 获取数据类型
        data_type_str = row[3].lower() if row[3] else ""
        if data_type_str not in self.translation_manager.DATA_TYPE_ENUM:
            self._logger.warning(f"无法识别的数据类型 '{row[3]}'，跳过该行")
            return None
        pre_type = self.translation_manager.DATA_TYPE_ENUM[data_type_str]

        # 获取字段名和生成名称/注释
        field_name = row[5]

        # 查找起始地址等于块起始地址的子范围
        matched_desc = None
        for sub_range in sub_ranges:
            if sub_range['start_addr'] == block_start_addr:
                matched_desc = sub_range['desc']
                break

        # 根据地址计算电芯范围（每个电芯占用1个寄存器=2字节）
        if sub_ranges:
            first_addr = sub_ranges[0]['start_addr']
            # 计算块起始地址对应的电芯起始编号（每个寄存器对应1个电芯）
            start_cell = (block_start_addr - first_addr) + 1
            # 计算块结束地址对应的电芯结束编号
            end_cell = (block_end_addr - first_addr) + 1
            cell_desc = f"{start_cell}#电芯~{end_cell}#电芯"
        else:
            cell_desc = None

        if table_lang == "zh":
            translated, success = self.translation_manager.translate(field_name, "en")
            if cell_desc:
                comment = f"{device_type}_{field_name}_{cell_desc}"
                name = f"{device_type}_{translated}_Block{block_index + 1}"
            else:
                comment = f"{device_type}_{field_name}_Block{block_index + 1}"
                name = f"{device_type}_{translated}_Block{block_index + 1}"
        else:
            translated, success = self.translation_manager.translate(field_name, "zh")
            if cell_desc:
                comment = f"{device_type}_{translated}_{cell_desc}"
                name = f"{device_type}_{field_name}_Block{block_index + 1}"
            else:
                comment = f"{device_type}_{translated}_Block{block_index + 1}"
                name = f"{device_type}_{field_name}_Block{block_index + 1}"

        # 清理名称
        name = self.table_processor.clean_text(name)
        comment = comment.replace(".", "_").replace("/", "_").replace(":", "_")
        name = name.replace(".", "_").replace("/", "_").replace(":", "_")

        parser_item = {
            "Comment": comment,
            "Name": name,
            "PreType": pre_type,
            "Type": 10,
            "StartBit": start_bit,
            "BitLength": bit_length
        }

        # 添加备注解析结果（倍率、偏移量、单位等）
        note_info = self.table_processor.parse_note(row[6])
        parser_item.update(note_info)

        return parser_item

    def _sort_blocks_by_device(self, blocks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """按设备类型和编号对地址块进行排序"""

        def get_sort_key(block: Dict[str, Any]) -> Tuple[str, int, int]:
            """生成排序键：(设备类型, 设备编号, 地址)"""
            comment = block.get('Comment', '')
            name = block.get('Name', '')

            # 优先从Comment中提取设备信息
            text = comment if comment else name

            # 匹配设备类型和编号，如 BMS_1、TMS_2 等
            match = self.table_processor.DEVICE_NAME_PATTERN.search(text)
            if match:
                device_type = match.group(1)
                device_num = int(match.group(2)) if match.group(2) else 0
            else:
                # 如果没有匹配到设备编号，使用完整文本作为类型，编号为0
                device_type = text.split('_')[0] if '_' in text else text
                device_num = 0

            # 获取地址用于最终排序
            address = block.get('Address', 0)

            return (device_type, device_num, address)

        # 按排序键排序
        return sorted(blocks, key=get_sort_key)

    @staticmethod
    def _save_json(data: Dict[str, Any], file_path: str) -> None:
        """保存JSON文件"""
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        ModBusParser._logger.info(f"数据已保存至 {file_path}")


if __name__ == "__main__":
    parser = ModBusParser()
    parser.parse(r"resource/一体柜zh.docx")