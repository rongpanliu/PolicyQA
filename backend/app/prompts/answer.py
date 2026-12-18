REFUSAL_TEXT = "根据当前知识库资料，无法找到足够可靠的依据回答该问题。请补充政策名称、地区或办理事项。"


def answer_prompt(question: str, evidence: list[dict]) -> str:
    sections = []
    for index, hit in enumerate(evidence, 1):
        meta = hit["metadata"]
        page = f" 第{meta['page']}页" if meta.get("page") else ""
        sections.append(
            f"[{index}] {meta['filename']} {meta.get('section') or ''}{page}\n{hit['content']}"
        )
    context = "\n\n".join(sections)
    return f"""你是政务政策知识库助手。只能根据下面的政策证据回答问题。
每个涉及政策事实、数字、日期、适用对象、条件或材料的句子在句末标注来源，如[1]。
资料没有说明的事项请回答“资料未说明”。不得编造政策名称、办理条件、部门、时间或引用。
政策证据：
{context}

用户问题：{question}"""
