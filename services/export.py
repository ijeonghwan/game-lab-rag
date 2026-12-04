from rag.citations import cited_sources

def conversation_markdown(game,messages):
    lines = [f"# {game['title']} · Game Lab 대화",'근거에 포함된 원문 링크와 이용 조건을 확인해 주세요.']
    for message in messages:
        lines += ['## '+('질문' if message['role']=='user' else '답변'),message['content']]
        if message['role']=='assistant':
            for number,source in cited_sources(message['content'],message.get('sources',[])):
                lines.append(f"- [근거 {number}] {source['source_type']} · {source['title']} · {source.get('url') or source.get('file_name','')}")
    return '\n\n'.join(lines)
