import tkinter as tk
from ui_app import StoryGifApp


def main() -> None:
    root = tk.Tk()
    StoryGifApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
