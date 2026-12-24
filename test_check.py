import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().with_name('export_check.py')


class LocalTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.folder = Path(t.name)
        self.src = self.folder / 'input.json'
        self.dest = self.folder / 'copy.txt'

    def run_tool(self, obj, *args):
        self.src.write_text(obj if isinstance(obj, str) else json.dumps(obj))
        p = subprocess.run([sys.executable, str(TOOL), str(self.src), *args],
                           capture_output=True, text=True, cwd=self.folder)
        for marker in ['PRIVATE', 'example.org', 'REJECTED', '5550100']:
            self.assertNotIn(marker, p.stdout + p.stderr)
        return p.returncode

    def save(self, obj, n=1):
        return self.run_tool(obj, '--conversation', str(n), '--save', str(self.dest))

    def test_private_summary(self):
        self.assertEqual(self.run_tool({'messages':[{'role':'user','content':'PRIVATE'}]}), 0)
        self.assertEqual(list(self.folder.iterdir()), [self.src])

    def test_branch_and_mask(self):
        def node(parent, line):
            return {'parent':parent, 'message':{'author':{'role':'user'},
                    'content':{'content_type':'text','parts':[line]}}}
        data = {'current_node':'b','mapping':{'a':node(None,'first'), 'b':node('a',
                'sky@example.org https://example.org +1 415 5550100'), 'c':node('a','REJECTED')}}
        self.assertEqual(self.save(data), 0)
        self.assertEqual(self.dest.read_text().strip(),'user\nfirst\n\nuser\n[email] [link] [number]')
        if os.name == 'posix':
            self.assertEqual(self.dest.stat().st_mode & 0o077, 0)

    def test_bad_inputs(self):
        for obj in ('PRIVATE {', {}, [], {'current_node':'a','mapping':{'a':{'parent':'a'}}},
                    {'current_node':'x','mapping':{}}, {'messages':[{'role':'system','content':'PRIVATE'}]}):
            self.assertEqual(self.save(obj), 2)
            self.assertFalse(self.dest.exists())

    def test_selected_chat(self):
        data = [{'messages':[{'role':'user','content':'PRIVATE'}]},
                {'chat_messages':[{'sender':'assistant','content':[{'type':'text','text':'✨'},
                    {'type':'tool_use','text':'PRIVATE'}]},{'sender':'human','text':'PRIVATE','hidden':True}]}]
        self.assertEqual(self.save(data, 0), 2)
        self.assertEqual(self.save(data, 2), 0)
        self.assertEqual(self.dest.read_text(), 'assistant\n✨\n')
        self.assertEqual(self.save(data, 1), 2)
        self.assertEqual(self.dest.read_text(), 'assistant\n✨\n')

    def test_exclude_tool_and_hidden_content(self):
        messages = [
            {'author': {'role': 'assistant'}, 'content': 'PRIVATE', 'recipient': 'tool'},
            {'role': 'user', 'metadata': {'is_visually_hidden_from_conversation': True}, 'content':'PRIVATE'},
            {'role': 'tool', 'content':'PRIVATE'},
            {'role': 'assistant', 'content': 'A paper lantern.'},
        ]
        self.assertEqual(self.save({'messages': messages}), 0)
        self.assertEqual(self.dest.read_text(), 'assistant\nA paper lantern.\n')

    def test_jsonl(self):
        self.src = self.folder / 'chat.jsonl'
        self.assertEqual(self.save('{"metadata":{}}\n{"is_user":true,"mes":"hello"}\n'), 0)
        self.assertEqual(self.dest.read_text(),'user\nhello\n')


if __name__ == '__main__':
    unittest.main()
