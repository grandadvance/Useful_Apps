# md2media 🎬✨

**Turn Markdown notes, LaTeX math, and code snippets into sleek, animated MP4/GIF slides for X (Twitter), LinkedIn, and tech threads.**

Stop posting walls of plain text or static screenshots. `md2media` converts a simple `.md` file into a 16:9 (`1200×676`) animated presentation with smooth line-by-line text reveals, typewriter code animations, and animated dashed frames around mathematical formulas—rendered 100% offline with zero external CDN dependencies.

![Demo](tweet.gif)

---

## ✨ Key Features

* **100% Offline & Secure Rendering:** Uses local Python libraries (`latex2mathml` + `Pygments`) and headless Chromium (`Playwright`)—no external CDNs or third-party scripts required.
* **Smart Multi-Stage Animations:**
  * **Text & Lists:** Smooth, readable line-by-line fade-in reveals.
  * **Code Blocks:** Realistic character-by-character typewriter effect with a blinking cursor and `gruvbox-dark` syntax highlighting.
  * **LaTeX Math (`$$...$$` & `$...$`):** Native MathML rendering accompanied by an animated dashed bounding box that draws around each formula and fades away.
* **Multi-Slide Support:** Split long threads into clean, paginated slides using standard `---` dividers.
* **Social-Ready Output:** Exports crisp `H.264` (`yuv420p`) `.mp4` videos or looped `.gif` files optimized for X (Twitter) mobile and desktop feeds.

---

## 📂 Project Structure

```text
├── md2media.py        # CLI entry point
├── parser_md.py       # Markdown, LaTeX-to-MathML, and Pygments code parser
├── template_html.py   # Ubuntu-inspired dark UI template & frame animation engine
├── renderer.py        # Headless Chromium frame capture via Playwright
├── exporter.py        # MP4 (H.264) and adaptive-palette GIF encoder
├── post.md            # Sample input file
├── demo.gif           # Animated preview for README
├── requirements.txt   # Python dependencies
├── README.md          # Project documentation
├── LICENSE            # MIT License
└── .gitignore         # Git ignore rules
```

---

## 🚀 Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/grandadvance/Useful_Apps
cd Useful_Apps/X_tweets
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
playwright install chromium
```

### 3. Generate your first video
```bash
python3 md2media.py post.md -o tweet.mp4 --fps 24
```

### 4. Or generate both MP4 and GIF at once
```bash
python3 md2media.py post.md -o tweet.mp4 --fps 24 --gif
```

---

## 📝 Writing Your `post.md`

Use standard Markdown syntax. Separate individual slides with `---` on a new line:

````markdown
# Gradient Descent

At each step, model weights are updated opposite to the loss gradient:

\[w_{t+1} = w_t - \eta \nabla L(w_t)\]

---

## Python Implementation

```python
def gradient_step(w: float, grad: float, lr: float = 0.01) -> float:
    return w - lr * grad
```
````

### Supported Math Delimiters
* **Display (block) math:** `$$ ... $$` or `\[ ... \]`
* **Inline math:** `$ ... $` or `\( ... \)`

---

## ⚙️ CLI Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `input` | *(required)* | Path to the source `.md` file |
| `-o`, `--out` | `output.mp4` | Output file path (supports `.mp4` and `.gif`) |
| `--fps` | `20` | Frame rate (use `24` or `30` for extra-smooth MP4s) |
| `--gif` | `False` | Also save a looped `.gif` alongside the `.mp4` output |


---

## 💡 Tips for Maximum Engagement on X (Twitter)
1. **Use `.mp4` over `.gif`:** X automatically converts GIFs to video anyway—uploading `.mp4` directly preserves crisp text and reduces file size.
2. **Keep slides concise:** Aim for 1 heading, 2–3 short bullet points, and 1 formula or code block per slide so viewers can read comfortably on mobile screens.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to open a PR to add new color themes, custom aspect ratios (`1:1`, `9:16` for Reels/Shorts), or CLI flags.

---

## About the Author

This project was developed within the **Brainsburg** educational ecosystem.

* **Author:** An instructor specializing in mathematics, Python programming, machine learning, and neural networks (with 17 years of experience in software development and adult education).


## License

This project is distributed under the **MIT** open-source license. Further details can be found in the [LICENSE](LICENSE) file.

