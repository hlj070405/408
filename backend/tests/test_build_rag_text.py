"""真题灌库脚本：build_rag_text 的纯函数行为。

被测对象：`scripts.import_real_exams.build_rag_text`
为什么要锁：这是 RAG 召回的唯一文本入口，格式一变所有已灌库 chunk 的语义就和新问题对不上。
"""
from scripts.import_real_exams import build_rag_text


def _fake_q(**overrides):
    base = {
        "year": 2023,
        "number": "01",
        "subject": "ds",
        "stem": "下列对顺序存储的有序表实现给定操作的算法中，平均时间复杂度为 O(1) 的是",
        "options": {"A": "查找", "B": "插入", "C": "删除", "D": "访问首元素"},
        "has_image": False,
        "image_desc": None,
        "answer": "D",
        "explanation": "顺序存储随机访问是 O(1)。",
    }
    base.update(overrides)
    return base


def test_rag_text_contains_stem_options_answer_explanation():
    text = build_rag_text(_fake_q())
    assert "2023年 第01题" in text
    assert "DS" in text
    assert "题干" in text and "O(1)" in text
    assert "选项" in text and "A. 查找" in text
    assert "官方答案：D" in text
    assert "官方解析：顺序存储随机访问是 O(1)。" in text


def test_rag_text_without_options():
    text = build_rag_text(_fake_q(options=None))
    assert "选项" not in text
    assert "官方答案：D" in text


def test_rag_text_with_image():
    text = build_rag_text(_fake_q(has_image=True, image_desc="二叉树示意图"))
    assert "（题目含图：二叉树示意图）" in text


def test_rag_text_when_answer_missing():
    """真题解析文件偶尔缺失某题时，生成文本应仍然可用，只是没有答案段落。"""
    text = build_rag_text(_fake_q(answer="", explanation=""))
    assert "官方答案" not in text
    assert "官方解析" not in text
    assert "题干" in text  # 题干必须在
