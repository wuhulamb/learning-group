#!/usr/bin/env python3
"""将课程目录下的 Markdown 文档转换为 HTML 页面。

用法（在项目根目录执行）：
    python3 build.py

功能：将每个课程目录（如 01/）下的 index.md 转为同目录的 index.html。
根目录 index.html 由人工维护，不在此脚本生成。

只依赖 Python 标准库，主题色与 01/slides.html 保持一致：#a31f34。
"""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ACCENT = "#a31f34"

BASE_CSS = """
:root {
  --accent: #a31f34;
  --fg: #24212b;
  --muted: #6a6570;
  --border: #e6e2ea;
  --bg: #faf9fb;
  --code-bg: #f7f2f3;
  --quote-bg: #fbf4f5;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  min-height: 100vh;
  padding: 64px 24px;
  background: var(--bg);
  color: var(--fg);
  font-family: system-ui, "PingFang SC", "Noto Sans CJK SC", "Source Han Sans SC", sans-serif;
  line-height: 1.6;
}
main {
  max-width: 760px;
  margin: 0 auto;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
.back {
  margin-bottom: 24px;
  font-size: 15px;
}

@media (max-width: 640px) {
  body {
    padding: 40px 20px;
  }
}
"""


def inline(text: str) -> str:
    """处理行内 Markdown：代码、链接、图片、粗体、斜体。"""
    parts: list[str] = []

    def stash(value: str) -> str:
        parts.append(value)
        return f"\x00{len(parts) - 1}\x00"

    # 行内代码先占位，避免其中的符号被后续规则改写
    text = re.sub(
        r"`([^`]+)`",
        lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"),
        text,
    )
    text = html.escape(text, quote=False)

    # 图片与链接（转义后括号、冒号等仍为原字符）
    text = re.sub(
        r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
        lambda m: f'<img src="{m.group(2)}" alt="{m.group(1)}">',
        text,
    )
    text = re.sub(
        r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)",
        lambda m: f'<a href="{m.group(2)}">{m.group(1)}</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)

    return re.sub(r"\x00(\d+)\x00", lambda m: parts[int(m.group(1))], text)


def markdown_to_html(md: str) -> str:
    """极简 Markdown 转 HTML，覆盖课程文档常用的块级语法。"""
    lines = md.splitlines()
    out: list[str] = []
    i = 0

    def is_block_start(line: str) -> bool:
        return bool(
            re.match(r"^\s{0,3}(#{1,6}\s|```|>|[-*+]\s|\d+\.\s|([-*_]\s*){3,}$)", line)
        )

    while i < len(lines):
        line = lines[i]

        if not line.strip():
            i += 1
            continue

        # 代码块
        if line.strip().startswith("```"):
            i += 1
            code: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
            continue

        # 标题
        m = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            level = len(m.group(1))
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1
            continue

        # 分隔线
        if re.match(r"^\s*([-*_]\s*){3,}$", line):
            out.append("<hr>")
            i += 1
            continue

        # 引用
        if line.lstrip().startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].lstrip().startswith(">"):
                quote.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            out.append(f"<blockquote>{markdown_to_html(chr(10).join(quote))}</blockquote>")
            continue

        # 表格
        if (
            "|" in line
            and i + 1 < len(lines)
            and re.match(r"^\s*\|?[\s:-]+\|[\s|:-]*$", lines[i + 1])
        ):
            def cells(row: str) -> list[str]:
                return [c.strip() for c in row.strip().strip("|").split("|")]

            header = cells(line)
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(cells(lines[i]))
                i += 1
            table = ["<table><thead><tr>"]
            table += [f"<th>{inline(c)}</th>" for c in header]
            table.append("</tr></thead><tbody>")
            for row in rows:
                table.append("<tr>")
                table += [f"<td>{inline(c)}</td>" for c in row]
                table.append("</tr>")
            table.append("</tbody></table>")
            out.append("".join(table))
            continue

        # 无序列表
        if re.match(r"^\s*[-*+]\s+", line):
            items: list[str] = []
            while i < len(lines) and re.match(r"^\s*[-*+]\s+", lines[i]):
                items.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]))
                i += 1
            out.append(
                "<ul>" + "".join(f"<li>{inline(it)}</li>" for it in items) + "</ul>"
            )
            continue

        # 有序列表
        if re.match(r"^\s*\d+\.\s+", line):
            items = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]))
                i += 1
            out.append(
                "<ol>" + "".join(f"<li>{inline(it)}</li>" for it in items) + "</ol>"
            )
            continue

        # 段落：收集到空行或下一个块级元素之前
        para: list[str] = [line.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not is_block_start(lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")

    return "\n".join(out)


COURSE_CSS = """
article h1 {
  margin: 0 0 24px;
  font-size: 32px;
  line-height: 1.35;
  letter-spacing: 0.02em;
}
article h2 {
  margin: 0;
  padding: 1.5rem 0 0.5rem;
  font-size: 1.25rem;
  font-weight: 700;
  line-height: 1.75rem;
  letter-spacing: 0;
}
article h3 {
  margin: 28px 0 10px;
  font-size: 18px;
  color: var(--muted);
}
article p {
  margin: 0;
  font-size: 1rem;
  line-height: 1.9;
  text-align: justify;
  text-indent: 2em;
}
article p + p {
  margin-top: 0.5rem;
}
article ul, article ol {
  margin: 0 0 18px;
  padding-left: 1.5em;
  font-size: 17px;
}
article li { margin: 6px 0; }
article blockquote {
  margin: 0 0 20px;
  padding: 12px 18px;
  background: var(--quote-bg);
  border-left: 4px solid var(--accent);
  border-radius: 0 8px 8px 0;
}
article blockquote p { margin: 0; }
article code {
  padding: 0.12em 0.35em;
  background: var(--code-bg);
  border-radius: 4px;
  font-size: 0.92em;
}
article pre {
  margin: 0 0 20px;
  padding: 16px 18px;
  background: var(--code-bg);
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow-x: auto;
}
article pre code { padding: 0; background: none; }
article table {
  width: 100%;
  margin: 0 0 20px;
  border-collapse: collapse;
  font-size: 16px;
}
article th, article td {
  padding: 10px 12px;
  border: 1px solid var(--border);
  text-align: left;
}
article th {
  background: var(--quote-bg);
  color: var(--accent);
}
article hr {
  margin: 32px 0;
  border: 0;
  border-top: 1px solid var(--border);
}
article img { max-width: 100%; height: auto; border-radius: 8px; }

/* 手机屏幕：正文字号适度放大，阅读更轻松 */
@media (max-width: 640px) {
  article p {
    font-size: 17px;
    line-height: 2;
  }
  article ul, article ol {
    font-size: 17px;
  }
  article table {
    font-size: 16px;
  }
  article pre {
    font-size: 15px;
  }
}
"""


def course_page(title: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
{BASE_CSS.strip()}
{COURSE_CSS.strip()}
  </style>
</head>
<body>
  <main>
    <nav class="back"><a href="../index.html">← 返回首页</a></nav>
    <article>
{body_html}
    </article>
  </main>
</body>
</html>
"""


def first_h1(path: Path) -> str | None:
    if not path.exists():
        return None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^#\s+(.+?)\s*#*\s*$", line)
        if m:
            return m.group(1)
    return None


def build() -> None:
    course_dirs = sorted(
        p for p in ROOT.iterdir() if p.is_dir() and p.name.isdigit() and (p / "index.md").exists()
    )

    for course_dir in course_dirs:
        md_path = course_dir / "index.md"
        title = first_h1(md_path) or course_dir.name
        body = markdown_to_html(md_path.read_text(encoding="utf-8"))
        out_path = course_dir / "index.html"
        out_path.write_text(course_page(title, body), encoding="utf-8")
        print(f"generated {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    build()
