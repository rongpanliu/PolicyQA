JUDGE_PROMPT = """你是独立的 RAG 评估器。只输出一个 JSON 对象。
faithfulness、relevance、factual_accuracy、hallucination_rate 均为 0 到 1 的数字，
reason 是简短理由。忠实度只判断回答是否得到上下文支持。
问题：{question}
参考答案：{reference}
上下文：{context}
待评答案：{answer}"""
