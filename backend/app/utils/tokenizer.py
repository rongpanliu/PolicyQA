import re

import jieba

STOP_WORDS = {"的", "了", "是", "在", "和", "有", "就", "都", "而", "及"}
WORD = re.compile(r"[\u4e00-\u9fff]+|[A-Za-z0-9]+")


def tokenize_chinese(text: str) -> list[str]:
    return [
        word for word in jieba.lcut_for_search(text.lower())
        if len(word) > 1 and word not in STOP_WORDS and WORD.fullmatch(word)
    ]
