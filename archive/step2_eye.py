from datetime import datetime
from pathlib import Path
import time
import pyautogui

# 暴走防止の保険（Step 1 と同じ）
pyautogui.FAILSAFE = True

# 保存先フォルダ（.gitignore でGit管理外にしてある）
out_dir = Path("screenshots")
out_dir.mkdir(exist_ok=True)

print("3秒後にスクリーンショットを撮ります…")
time.sleep(3)

# 画面全体のサイズを表示して撮影
size = pyautogui.size()
print(f"画面サイズ: {size.width} x {size.height}")

filename = out_dir / f"shot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
img = pyautogui.screenshot()
img.save(filename)

print(f"保存完了: {filename}")
