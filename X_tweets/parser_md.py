import html
import re

import latex2mathml.converter
import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name
from pygments.util import ClassNotFound

PYGMENTS_FORMATTER = HtmlFormatter(style="gruvbox-dark", nowrap=True)
PYGMENTS_CSS = HtmlFormatter(style="gruvbox-dark").get_style_defs(".codehilite")


def split_slides(raw_md: str) -> list[str]:
    slides = [s.strip() for s in re.split(r"(?m)^\s*---\s*$", raw_md) if s.strip()]
    if not slides:
        raise ValueError("Input Markdown file is empty or contains no slides.")
    return slides


def _latex_to_html(latex_expr: str, is_display: bool) -> str:
    cleaned = re.sub(r"\\to(?![a-zA-Z])", r"\\rightarrow", latex_expr.strip())
    display_mode = "block" if is_display else "inline"
    try:
        mathml = latex2mathml.converter.convert(cleaned, display=display_mode)
        if is_display:
            return f'<div class="math-display">{mathml}</div>'
        return mathml
    except Exception as exc:
        escaped = html.escape(latex_expr)
        if is_display:
            return f'<div class="math-display"><code>{escaped} ({exc})</code></div>'
        return f"<code>{escaped}</code>"


def parse_slide_to_html(slide_md: str) -> str:
    code_blocks: list[str] = []
    math_blocks: list[str] = []

    def code_replacer(match):
        lang = (match.group(1) or "").strip()
        code = match.group(2)
        try:
            lexer = get_lexer_by_name(lang) if lang else TextLexer()
        except ClassNotFound:
            lexer = TextLexer()
        highlighted = highlight(code, lexer, PYGMENTS_FORMATTER)
        code_blocks.append(f'<pre class="codehilite"><code>{highlighted}</code></pre>')
        return f"XCODEX{len(code_blocks) - 1}XCODEX"

    code_pat = re.compile(r"```([a-zA-Z0-9_+-]*)\n(.*?)```", flags=re.DOTALL)
    text = code_pat.sub(code_replacer, slide_md)

    def block_math_replacer(match):
        expr = match.group(1) if match.group(1) is not None else match.group(2)
        math_blocks.append(_latex_to_html(expr, is_display=True))
        return f"\n\nXMATHX{len(math_blocks) - 1}XMATHX\n\n"

    block_math_pat = re.compile(r"\$\$(.+?)\$\$|\\\[(.+?)\\\]", flags=re.DOTALL)
    text = block_math_pat.sub(block_math_replacer, text)

    def inline_math_replacer(match):
        expr = match.group(1) if match.group(1) is not None else match.group(2)
        math_blocks.append(_latex_to_html(expr, is_display=False))
        return f"XMATHX{len(math_blocks) - 1}XMATHX"

    inline_math_pat = re.compile(r"\$([^\n]+?)\$|\\\((.+?)\\\)", flags=re.DOTALL)
    text = inline_math_pat.sub(inline_math_replacer, text)

    html_body = markdown.markdown(text, extensions=["tables"])

    for i, block in enumerate(math_blocks):
        html_body = html_body.replace(f"<p>XMATHX{i}XMATHX</p>", block)
        html_body = html_body.replace(f"XMATHX{i}XMATHX", block)

    for i, block in enumerate(code_blocks):
        html_body = html_body.replace(f"<p>XCODEX{i}XCODEX</p>", block)
        html_body = html_body.replace(f"XCODEX{i}XCODEX", block)

    return html_body
