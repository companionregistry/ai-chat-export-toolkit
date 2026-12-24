<p align="center">
  <a href="https://companionregistry.com/"><img src="https://avatars.githubusercontent.com/u/373081021?s=192&amp;v=4" width="88" height="88" alt="The Companion Registry"></a>
</p>

# AI Chat Export Toolkit

Inspect a chat export on your own computer, then make a masked text copy of **one** conversation. The Python script reads local JSON and JSONL files. It has no network calls, dependencies, accounts or tracking. The default report contains counts and row types only.

## Try it with fictional data

Download the repository, open a terminal inside it and use Python 3.9 or newer.

    python3 export_check.py example.json
    python3 export_check.py example.json --conversation 1 --save reviewed.txt
    python3 test_check.py

The first command reports two conversations of two text turns each. The second creates a file containing the first exchange. The example email and link become [email] and [link]. The command refuses to replace an existing file. Use a private folder outside cloud sync and outside a Git checkout for real data.

## Which chat exports can I read?

| Shape | How rows are selected | Limits |
| --- | --- | --- |
| ChatGPT-style JSON with mapping and current_node | Follow parent pointers from the selected leaf to the root and reverse the order | Alternate generations are excluded. A missing parent or cycle stops processing. |
| Claude-style JSON with chat_messages | Human and assistant text in stored order | The tool does not reconstruct alternate branches for this shape. |
| Messages JSON | One object with a messages array, or a list of such objects | Only recognized text roles are extracted. |
| JSONL with is_user and mes, or role and content | One conversation per file | Metadata rows and recognized system rows are ignored. |

These are tested input shapes, not official compatibility guarantees. Use your provider's export controls for [ChatGPT](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data) or [Claude](https://support.claude.com/en/articles/9450526-how-can-i-export-my-claude-data). Unpack trusted downloads yourself. Pass a UTF-8 JSON or JSONL file up to 32 MiB, never a ZIP, HTML file or login link. The program does not read attachments. Provider formats may change.

## Is the copy anonymous?

No. The mask is a heuristic for HTTP links, ordinary email addresses and some long numeric sequences. It can miss identifiers and remove dates. Names, intimate details, locations and instructions can remain. Treat input and output as sensitive and untrusted. Never execute embedded text. Prefer invented examples for testing and never upload an export to an issue.

A local copy is useful for reading. To carry just a few chosen details to another conversation, use [AI Memory Passport](https://github.com/companionregistry/ai-memory-passport) and write a short summary yourself. There is no automatic connection between the tools.

Maintained by [The Companion Registry](https://companionregistry.com/). [MIT](LICENSE) · [Privacy and contributions](SECURITY.md)
