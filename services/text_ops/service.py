"""
文本操作服务
提供文本分析、处理功能
"""
import re
import json
from typing import List, Dict, Any, Optional, Set
from collections import Counter
import hashlib


class TextOpsService:
    """文本操作服务"""

    # 中文停用词
    STOP_WORDS_ZH: Set[str] = {
        "的", "了", "在", "是", "我", "有", "和", "就", "不", "人",
        "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去",
        "你", "会", "着", "没有", "看", "好", "自己", "这", "来", "他",
        "她", "它", "我们", "你们", "他们", "她们", "它们", "这个", "那个",
        "什么", "怎么", "为什么", "哪里", "哪个", "多少", "几"
    }

    # 英文停用词
    STOP_WORDS_EN: Set[str] = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
        "for", "of", "with", "by", "from", "as", "is", "was", "are", "were",
        "be", "been", "being", "have", "has", "had", "do", "does", "did",
        "will", "would", "could", "should", "may", "might", "must", "can",
        "this", "that", "these", "those", "i", "you", "he", "she", "it",
        "we", "they", "what", "which", "who", "when", "where", "why", "how"
    }

    def __init__(self):
        self.stop_words = self.STOP_WORDS_ZH | self.STOP_WORDS_EN

    def extract_keywords(
        self,
        text: str,
        top_n: int = 10,
        min_length: int = 2
    ) -> List[tuple[str, int]]:
        """提取关键词（词频统计）"""
        # 分词（简单实现，支持中文和英文）
        words = self._tokenize(text)

        # 过滤停用词
        words = [w for w in words if len(w) >= min_length and w not in self.stop_words]

        # 统计词频
        counter = Counter(words)
        return counter.most_common(top_n)

    def _tokenize(self, text: str) -> List[str]:
        """分词（简单实现）"""
        # 提取中文词语
        zh_pattern = re.compile(r'[\u4e00-\u9fff]+')
        zh_words = []
        for match in zh_pattern.finditer(text):
            # 简单按2-4字切分（实际应使用jieba等分词库）
            segment = match.group()
            for i in range(len(segment) - 1):
                for j in range(2, min(5, len(segment) - i + 1)):
                    if i + j <= len(segment):
                        zh_words.append(segment[i:i+j])

        # 提取英文单词
        en_pattern = re.compile(r'\b[a-zA-Z]{2,}\b')
        en_words = en_pattern.findall(text.lower())

        return zh_words + en_words

    def summarize(self, text: str, max_length: int = 200) -> str:
        """生成摘要（提取式）"""
        sentences = re.split(r'[。！？.!?]', text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if len(sentences) <= 1:
            return text[:max_length]

        # 计算句子重要性（基于句子长度和关键词）
        keyword_set = set(word for word, _ in self.extract_keywords(text, top_n=20))
        scores = []

        for sentence in sentences:
            score = 0
            for keyword in keyword_set:
                if keyword in sentence:
                    score += 1
            scores.append((sentence, score))

        # 选择最重要的句子
        scores.sort(key=lambda x: x[1], reverse=True)
        selected = []
        total_len = 0

        for sentence, _ in scores:
            if total_len + len(sentence) > max_length:
                break
            selected.append(sentence)
            total_len += len(sentence)

        return "。".join(selected) + "。" if selected else text[:max_length]

    def classify(self, text: str, categories: Optional[Dict[str, List[str]]] = None) -> str:
        """文本分类（基于关键词匹配）"""
        default_categories = {
            "技术": ["代码", "开发", "编程", "软件", "系统", "算法", "数据", "网络", "API"],
            "经济": ["经济", "金融", "股市", "投资", "贸易", "货币", "银行", "市场"],
            "政治": ["政治", "政府", "政策", "法律", "选举", "国家", "国际"],
            "体育": ["体育", "比赛", "运动", "足球", "篮球", "奥运", "冠军"],
            "娱乐": ["娱乐", "电影", "音乐", "明星", "综艺", "游戏"],
            "科技": ["科技", "AI", "人工智能", "手机", "电脑", "互联网", "芯片"],
            "健康": ["健康", "医疗", "疾病", "药物", "治疗", "病毒", "疫苗"],
            "教育": ["教育", "学校", "学生", "老师", "课程", "考试", "学习"]
        }

        categories = categories or default_categories

        scores = {}
        for category, keywords in categories.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                scores[category] = score

        return max(scores.items(), key=lambda x: x[1])[0] if scores else "其他"

    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """提取实体（简单版）"""
        entities = {
            "emails": re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text),
            "urls": re.findall(r'https?://[^\s<>"{}|\\^`\[\]]+', text),
            "phone_numbers": re.findall(r'1[3-9]\d{9}', text),
            "numbers": re.findall(r'\d+\.?\d*', text),
            "ip_addresses": re.findall(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', text)
        }
        return entities

    def calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度（简单的词频余弦相似度）"""
        words1 = set(self._tokenize(text1.lower()))
        words2 = set(self._tokenize(text2.lower()))

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union) if union else 0.0

    def clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)
        # 移除特殊字符（保留中英文、数字、常用标点）
        text = re.sub(r'[^\u4e00-\u9fff\w\s，。！？、；：""''（）【】《》,.\!\?;:\-\"\(\)\[\]<>\-]', '', text)
        return text.strip()

    def truncate(self, text: str, max_length: int, suffix: str = "...") -> str:
        """截断文本"""
        if len(text) <= max_length:
            return text
        return text[:max_length - len(suffix)] + suffix

    def count_stats(self, text: str) -> Dict[str, int]:
        """统计文本信息"""
        chars = len(text)
        chars_no_spaces = len(text.replace(" ", "").replace("\n", "").replace("\t", ""))
        words = len(self._tokenize(text))
        sentences = len(re.split(r'[。！？.!?]', text))
        lines = len(text.split("\n"))
        paragraphs = len([p for p in text.split("\n\n") if p.strip()])

        return {
            "chars": chars,
            "chars_no_spaces": chars_no_spaces,
            "words": words,
            "sentences": sentences,
            "lines": lines,
            "paragraphs": paragraphs
        }

    def detect_language(self, text: str) -> str:
        """检测语言"""
        zh_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        en_chars = len(re.findall(r'[a-zA-Z]', text))

        if zh_chars > en_chars:
            return "zh"
        elif en_chars > zh_chars:
            return "en"
        else:
            return "mixed"

    def validate_json(self, text: str) -> tuple[bool, Optional[str]]:
        """验证JSON格式"""
        try:
            json.loads(text)
            return True, None
        except json.JSONDecodeError as e:
            return False, str(e)

    def format_json(self, text: str, indent: int = 2) -> Optional[str]:
        """格式化JSON"""
        try:
            obj = json.loads(text)
            return json.dumps(obj, ensure_ascii=False, indent=indent)
        except:
            return None

    def hash_text(self, text: str, algorithm: str = "md5") -> str:
        """计算文本哈希"""
        hash_func = hashlib.new(algorithm)
        hash_func.update(text.encode("utf-8"))
        return hash_func.hexdigest()


# 全局实例
text_ops = TextOpsService()
