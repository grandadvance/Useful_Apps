# Story GIF Generator — Animated 9:16 Release Cards

**Story GIF Generator** is a lightweight Python desktop utility for creating sleek `9:16` (`1080×1920 px`) animated GIF announcements for social media stories. It combines signature graphite typography, line-by-line text reveals, and a smooth 9-tile grid assembly effect for project screenshots or artwork.

---

## 🎯 Project Goal

To streamline sharing new open-source releases and project updates in vertical story formats (Telegram, Instagram, VK) without manual video editing — paste your release notes, pick an image, and export a ready-to-post GIF in seconds.

---

## ✨ Key Features

* **Vertical Story Canvas (`1080×1920 px`):** Dynamic layout engine that automatically scales title and bullet font sizes to fit your copy cleanly.
* **Two Signature Themes:**
  * *Graphite Grid + Orange* (`#262628` dark slate background with `#EA6A00` accents).
  * *Light Grid + Orange & Graphite* (`#F5F5F7` crisp light background with `#EA6A00` accents).
* **Multi-Stage Frame Animation:**
  * Smooth title fade-in followed by sequential line-by-line bullet reveals.
  * Animated diagonal-gradient progress bars in the footer.
  * **9-Tile Proportional Assembly (`3×3` Grid):** Supports `.png`, `.jpg`, and `.jpeg` images of any aspect ratio, preserving original proportions with a cubic ease-out reveal.
* **Exact Duration Control:** Configure total GIF runtime, per-step animation speed, and frame rate (`FPS`).
* **Instant Live Preview:** Inspect the final composed frame directly inside the app before exporting.

---

## 🛠 Tech Stack

* **Language:** Python 3.9+
* **GUI Framework:** `tkinter` / `ttk` (Python Standard Library)
* **Image Processing & GIF Encoding:** `Pillow (PIL)` with adaptive color quantization for compact file sizes.

---

## 📂 Project Structure

```text
App_5_Story_GIF_Generator/
├── main.py             # Application entry point
├── ui_app.py           # Main window UI, live preview, and clipboard hotkeys
├── models.py           # Data models, color palettes, and text parser
├── graphics_utils.py   # Font loader, pixel-aware text wrapper, and gradient helpers
├── cube_image.py       # 9-tile (3×3) proportional image assembly animator
├── slide_animator.py   # Frame composition and timeline builder
├── exporter.py         # GIF palette optimizer and file exporter
├── README_RU.md        # Russian documentation
├── README_EN.md        # English documentation
└── LICENSE             # MIT License text
```

---

## 🚀 Getting Started

1. **Clone the repository:**
   ```bash
   git clone git@github.com:grandadvance/Useful_Apps.git
   cd Useful_Apps/App_5_Story_GIF_Generator
   ```

2. **Install Pillow:**
   ```bash
   pip install Pillow
   ```

3. **Launch the app:**
   ```bash
   python main.py
   ```

---

## 📝 Quick Workflow

1. Drop any `.png`, `.jpg`, or `.jpeg` image into the project folder (auto-detected on startup) or select one manually via **"Выбрать фото 1:1..."**.
2. Set the top category tag, footer text, and slide copy: the **first line** becomes the bold headline, and each subsequent line renders as an accented bullet point.
3. Click **"Обновить превью"** to verify the layout, then hit **"Экспортировать GIF (1080×1920)"** to save your animation.

---

## 📄 License

This project is licensed under the **MIT License** — feel free to use, modify, and distribute the software with proper attribution. See the [LICENSE](LICENSE) file for full details.

---

## 👨‍💻 Author & Contact

* **Developer:** Ildar Mustafin, Brainsburg
* **Email:** main@brainsburg.university

