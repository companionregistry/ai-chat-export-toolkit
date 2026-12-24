"""Count messages locally or extract one selected transcript to a new private file."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

LIMIT = 32 * 1024 * 1024


def require(ok):
    if not ok:
        raise ValueError


def read_input(path):
    with path.open('rb') as f:
        data = f.read(LIMIT + 1)
    require(len(data) <= LIMIT)
    text = data.decode('utf-8-sig')
    if path.suffix.lower() == '.jsonl':
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
        return [('JSONL', rows)]
    obj = json.loads(text)
    rows = obj if isinstance(obj, list) else [obj]
    require(rows)
    out = []
    for item in rows:
        require(isinstance(item, dict))
        if 'mapping' in item:
            # Follow only the current leaf. Never splice a rejected branch into the record.
            graph, key = item['mapping'], item['current_node']
            messages, visited = [], set()
            require(isinstance(graph, dict) and isinstance(key, str))
            while key is not None:
                require(isinstance(key, str) and key not in visited)
                visited.add(key)
                node = graph[key]
                require(isinstance(node, dict))
                if node.get('message') is not None:
                    messages.append(node['message'])
                key = node['parent']
            out.append(('ChatGPT-style active branch', messages[::-1]))
        elif 'chat_messages' in item:
            out.append(('Claude-style stored order', item['chat_messages']))
        else:
            out.append(('Messages', item['messages']))
    return out


def visible(row):
    require(isinstance(row, dict))
    if row.get('recipient') not in (None, 'all'):
        return
    if row.get('is_system') or row.get('hidden') or row.get('metadata', {}).get('is_visually_hidden_from_conversation'):
        return
    role = row.get('author', {}).get('role', row.get('sender', row.get('role')))
    if role is None and isinstance(row.get('is_user'), bool) and 'mes' in row:
        role = 'user' if row['is_user'] else 'assistant'
    if role not in ('human', 'user', 'assistant'):
        return
    content = row.get('content')
    if isinstance(content, dict):
        if content.get('content_type') not in ('text', 'multimodal_text'):
            return
        content = content.get('parts', [])
    if not isinstance(content, str) and isinstance(row.get('text'), str) and row['text']:
        content = row['text']
    if isinstance(content, list):
        chunks = []
        for chunk in content:
            if isinstance(chunk, str):
                chunks.append(chunk)
            elif isinstance(chunk, dict) and chunk.get('type') == 'text' and isinstance(chunk.get('text'), str):
                chunks.append(chunk['text'])
        content = '\n'.join(chunks)
    if content is None:
        content = row.get('mes')
    if isinstance(content, str) and content.strip():
        return ('assistant' if role == 'assistant' else 'user', content)


def mask(text):
    for pattern, label in [
        (r'https?://\S+', '[link]'),
        (r'(?<![\w.+-])[\w.+-]+@[\w.-]+\.\w+', '[email]'),
        (r'(?<!\w)\+?\d[\d ()-]{6,}\d(?!\w)', '[number]'),
    ]:
        text = re.sub(pattern, label, text, flags=re.I)
    return text


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('input', type=Path)
    p.add_argument('--conversation', type=int, help='One-based index for extraction.')
    p.add_argument('--save', type=Path, help='New local .txt file, always masked.')
    a = p.parse_args()
    try:
        chats = read_input(a.input)
        require((a.save is None) == (a.conversation is None))
        if a.save is not None:
            require(1 <= a.conversation <= len(chats) and a.save.suffix.lower() == '.txt')
        result = []
        for idx, (kind, rows) in enumerate(chats, 1):
            require(isinstance(rows, list) and rows)
            found = 0
            for row in rows:
                message = visible(row)
                if message:
                    found += 1
                    if a.conversation == idx:
                        result.append(message[0] + '\n' + mask(message[1]) + '\n')
            print(f'#{idx} | {kind} | {found} text turns | {len(rows)-found} other rows')
        if a.save is not None:
            require(result)
            output = '\n'.join(result)
            output.encode('utf-8')
            with open(a.save, 'x', encoding='utf-8', opener=private_open) as f:
                f.write(output)
            print('Wrote a private text copy. Review it manually before sharing.')
        return 0
    except (ValueError, AttributeError, TypeError, KeyError, RecursionError, OSError, OverflowError):
        print('Cannot process input or create a new .txt file. Check format, size, index and destination.', file=sys.stderr)
        return 2


def private_open(path, flags):
    return os.open(path, flags, 0o600)


if __name__ == '__main__':
    sys.exit(run())
