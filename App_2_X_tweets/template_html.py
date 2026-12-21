from jinja2 import Template
from parser_md import PYGMENTS_CSS

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<style>
  {{ pygments_css }}

  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1200px;
    height: 676px;
    background:
      radial-gradient(circle at 18% 18%, rgba(233, 84, 32, 0.12), transparent 48%),
      #0e0e0e;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: "Ubuntu", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: #f3f3f3;
    padding: 44px;
  }
  .card {
    width: 100%;
    height: 100%;
    background: #212121;
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 18px;
    box-shadow: 0 24px 48px rgba(0, 0, 0, 0.65);
    padding: 38px 46px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .header-bar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 26px;
    padding-bottom: 16px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  }
  .window-controls { display: flex; gap: 9px; }
  .dot { width: 13px; height: 13px; border-radius: 50%; }
  .red { background: #e95420; }
  .yellow { background: #eab308; }
  .green { background: #22c55e; }
  .slide-counter {
    font-size: 15px;
    color: #9e9e9e;
    font-family: "Ubuntu Mono", "JetBrains Mono", monospace;
  }

  .content {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 18px;
    font-size: 25px;
    line-height: 1.55;
  }
  .content:has(h1:only-child),
  .content:has(h2:only-child) {
    justify-content: center;
    align-items: center;
    text-align: center;
  }
  .content:has(h1:only-child) h1,
  .content:has(h2:only-child) h2 {
    font-family: "FreeMono", "Ubuntu Mono", monospace;
    font-size: 56px;
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #f2784b;
  }

  ul, ol {
    list-style: none;
    padding-left: 8px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  li { padding-left: 24px; position: relative; }
  .li-bullet {
    position: absolute;
    left: 0;
    color: #f2784b;
    font-weight: 700;
  }

  h1 { font-size: 38px; font-weight: 800; color: #f2784b; letter-spacing: -0.01em; }
  h2 { font-size: 30px; font-weight: 700; color: #f6b289; }
  p, li { color: #e5e5e5; }
  strong { color: #ffffff; font-weight: 700; }

  .tok { display: inline; opacity: 0; }

  .math-display {
    margin: 10px 0;
    padding: 8px 0;
    display: flex;
    justify-content: center;
    align-items: center;
    font-size: 1.3em;
    color: #fafaf9;
  }

  .math-box-wrap {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 6px 14px;
    margin: 0 3px;
    vertical-align: middle;
  }
  .math-box-wrap math {
    font-family: "STIX Two Math", "Cambria Math", "DejaVu Math TeX Gyre", serif;
  }

  .dash-frame {
    position: absolute;
    inset: 0;
    pointer-events: none;
    opacity: 0;
  }
  .dash-top { position: absolute; top: 0; left: 0; height: 0; width: 0%; border-top: 1.5px dashed #f2784b; }
  .dash-right { position: absolute; top: 0; right: 0; width: 0; height: 0%; border-right: 1.5px dashed #f2784b; }
  .dash-bottom { position: absolute; bottom: 0; right: 0; height: 0; width: 0%; border-bottom: 1.5px dashed #f2784b; }
  .dash-left { position: absolute; bottom: 0; left: 0; width: 0; height: 0%; border-left: 1.5px dashed #f2784b; }

  pre {
    border-radius: 14px;
    overflow: hidden;
    font-size: 19px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: #181818;
    padding: 18px 20px;
    color: #ebdbb2;
    opacity: 0;
  }
  code { font-family: "Ubuntu Mono", "JetBrains Mono", "Fira Code", monospace; }
  .cursor {
    display: inline-block;
    width: 9px;
    height: 1.1em;
    background: #f2784b;
    vertical-align: text-bottom;
    margin-left: 2px;
  }
</style>
</head>
<body>
  <div class="card">
    <div class="header-bar">
      <div class="window-controls">
        <div class="dot red"></div>
        <div class="dot yellow"></div>
        <div class="dot green"></div>
      </div>
      {% if total_slides > 1 %}
      <div class="slide-counter">{{ slide_num }} / {{ total_slides }}</div>
      {% endif %}
    </div>
    <div class="content" id="content">
      {{ html_content }}
    </div>
  </div>

  <script>
    const container = document.getElementById('content');
    const steps = new Array();

    function createMathBox(mathNode, isBlock) {
      const wrap = document.createElement('span');
      wrap.className = 'math-box-wrap';
      if (isBlock) wrap.style.padding = '10px 20px';

      const clonedMath = mathNode.cloneNode(true);
      clonedMath.style.opacity = '0';
      wrap.appendChild(clonedMath);

      const frame = document.createElement('div');
      frame.className = 'dash-frame';

      const top = document.createElement('div'); top.className = 'dash-top';
      const right = document.createElement('div'); right.className = 'dash-right';
      const bottom = document.createElement('div'); bottom.className = 'dash-bottom';
      const left = document.createElement('div'); left.className = 'dash-left';

      frame.append(top, right, bottom, left);
      wrap.appendChild(frame);

      return { wrap, mathEl: clonedMath, frame, edges: { top, right, bottom, left } };
    }

    function setBoxDrawProgress(edges, p) {
      const clamped = Math.max(0, Math.min(1, p));
      edges.top.style.width = Math.min(1, clamped / 0.25) * 100 + '%';
      edges.right.style.height = Math.max(0, Math.min(1, (clamped - 0.25) / 0.25)) * 100 + '%';
      edges.bottom.style.width = Math.max(0, Math.min(1, (clamped - 0.50) / 0.25)) * 100 + '%';
      edges.left.style.height = Math.max(0, Math.min(1, (clamped - 0.75) / 0.25)) * 100 + '%';
    }

    function tokenizeElement(el) {
      const tokens = new Array();
      function walk(node, bold, italic) {
        if (node.nodeType === Node.TEXT_NODE) {
          node.nodeValue.split(/(\s+)/).forEach(part => {
            if (!part) return;
            const span = document.createElement('span');
            span.className = 'tok';
            if (bold) { span.style.fontWeight = '700'; span.style.color = '#ffffff'; }
            if (italic) { span.style.fontStyle = 'italic'; }
            span.textContent = part;
            tokens.push({ kind: 'text', el: span });
          });
        } else if (node.nodeType === Node.ELEMENT_NODE) {
          const tag = node.tagName.toUpperCase();
          if (tag === 'MATH') {
            const box = createMathBox(node, false);
            tokens.push({ kind: 'math', el: box.wrap, box });
          } else if (tag === 'CODE') {
            const span = document.createElement('span');
            span.className = 'tok';
            span.appendChild(node.cloneNode(true));
            tokens.push({ kind: 'text', el: span });
          } else {
            const isBold = bold || tag === 'STRONG' || tag === 'B';
            const isItalic = italic || tag === 'EM' || tag === 'I';
            Array.from(node.childNodes).forEach(child => walk(child, isBold, isItalic));
          }
        }
      }
      Array.from(el.childNodes).forEach(child => walk(child, false, false));
      return tokens;
    }

    function splitTextIntoVisualLines(el, prefixSpan = null) {
      const tokens = tokenizeElement(el);
      el.innerHTML = '';
      if (prefixSpan) el.appendChild(prefixSpan);
      tokens.forEach(t => el.appendChild(t.el));

      const lines = new Array();
      let currentLine = new Array();
      let currentTop = null;
      if (prefixSpan) currentLine.push({ kind: 'text', el: prefixSpan });

      tokens.forEach(tok => {
        if (tok.kind === 'text' && !tok.el.textContent.trim() && tok.el.querySelectorAll('*').length === 0) {
          currentLine.push(tok);
          return;
        }
        const rect = tok.el.getBoundingClientRect();
        if (currentTop === null) {
          currentTop = rect.top;
          currentLine.push(tok);
        } else if (Math.abs(rect.top - currentTop) > 12) {
          lines.push(currentLine);
          currentLine = [tok];
          currentTop = rect.top;
        } else {
          currentLine.push(tok);
        }
      });
      if (currentLine.length > 0) lines.push(currentLine);

      lines.forEach(lineTokens => {
        const textEls = lineTokens.filter(t => t.kind === 'text').map(t => t.el);
        const mathTokens = lineTokens.filter(t => t.kind === 'math');

        if (textEls.length > 0) {
          steps.push({
            type: 'line',
            tokens: textEls,
            length: textEls.reduce((acc, t) => acc + t.textContent.length, 0)
          });
        }
        mathTokens.forEach(mt => {
          steps.push({
            type: 'math',
            isBlockMath: false,
            box: mt.box,
            length: mt.box.mathEl.textContent.trim().length
          });
        });
      });
    }

    Array.from(container.children).forEach(el => {
      if (el.tagName === 'UL' || el.tagName === 'OL') {
        Array.from(el.children).forEach((li, idx) => {
          const bullet = document.createElement('span');
          bullet.className = 'tok li-bullet';
          bullet.textContent = el.tagName === 'OL' ? (idx + 1) + '.' : '•';
          splitTextIntoVisualLines(li, bullet);
        });
      } else if (el.tagName === 'PRE') {
        const codeEl = el.querySelector('code');
        if (codeEl) {
          steps.push({
            type: 'code',
            el: el,
            codeEl: codeEl,
            rawText: codeEl.textContent,
            fullHtml: codeEl.innerHTML,
            length: codeEl.textContent.length
          });
        }
      } else if (el.classList.contains('math-display')) {
        const mathNode = el.querySelector('math');
        if (mathNode) {
          const box = createMathBox(mathNode, true);
          el.innerHTML = '';
          el.appendChild(box.wrap);
          steps.push({
            type: 'math',
            isBlockMath: true,
            box: box,
            length: box.mathEl.textContent.trim().length
          });
        }
      } else {
        splitTextIntoVisualLines(el);
      }
    });

    window.getStepsInfo = () => steps.map(s => ({
      type: s.type,
      isBlockMath: Boolean(s.isBlockMath),
      length: s.length || 0
    }));

    window.renderFrameState = (stepIndex, progress) => {
      steps.forEach((s, idx) => {
        if (idx < stepIndex) {
          if (s.type === 'line') s.tokens.forEach(t => { t.style.opacity = '1'; });
          if (s.type === 'code') { s.el.style.opacity = '1'; s.codeEl.innerHTML = s.fullHtml; }
          if (s.type === 'math') { s.box.mathEl.style.opacity = '1'; s.box.frame.style.opacity = '0'; }
        } else if (idx === stepIndex) {
          if (s.type === 'line') {
            s.tokens.forEach(t => { t.style.opacity = String(progress); });
          } else if (s.type === 'code') {
            s.el.style.opacity = '1';
            if (progress >= 1) {
              s.codeEl.innerHTML = s.fullHtml;
            } else {
              const charCount = Math.max(1, Math.floor(s.rawText.length * progress));
              s.codeEl.textContent = s.rawText.slice(0, charCount);
              const cursor = document.createElement('span');
              cursor.className = 'cursor';
              s.codeEl.appendChild(cursor);
            }
          } else if (s.type === 'math') {
            if (progress <= 0.30) {
              s.box.mathEl.style.opacity = String(progress / 0.30);
              s.box.frame.style.opacity = '0';
              setBoxDrawProgress(s.box.edges, 0);
            } else if (progress <= 0.78) {
              s.box.mathEl.style.opacity = '1';
              s.box.frame.style.opacity = '1';
              setBoxDrawProgress(s.box.edges, (progress - 0.30) / 0.48);
            } else if (progress <= 0.88) {
              s.box.mathEl.style.opacity = '1';
              s.box.frame.style.opacity = '1';
              setBoxDrawProgress(s.box.edges, 1);
            } else {
              s.box.mathEl.style.opacity = '1';
              setBoxDrawProgress(s.box.edges, 1);
              s.box.frame.style.opacity = String(1 - (progress - 0.88) / 0.12);
            }
          }
        } else {
          if (s.type === 'line') s.tokens.forEach(t => { t.style.opacity = '0'; });
          if (s.type === 'code') s.el.style.opacity = '0';
          if (s.type === 'math') {
            s.box.mathEl.style.opacity = '0';
            s.box.frame.style.opacity = '0';
            setBoxDrawProgress(s.box.edges, 0);
          }
        }
      });
    };
  </script>
</body>
</html>
"""


def build_slide_html(html_body: str, slide_num: int, total_slides: int) -> str:
    return Template(HTML_TEMPLATE).render(
        html_content=html_body,
        slide_num=slide_num,
        total_slides=total_slides,
        pygments_css=PYGMENTS_CSS,
    )

