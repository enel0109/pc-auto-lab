import time
import pyautogui

# 暴走したらマウスを画面の左上すみへ持っていけば強制停止します
pyautogui.FAILSAFE = True

# 3秒待つ（その間に手を離す）
time.sleep(3)

# Winキーを押してメモ帳を開く
pyautogui.press("win")
time.sleep(0.5)
pyautogui.write("notepad", interval=0.05)
pyautogui.press("enter")
time.sleep(1.0)

# 文字を自動で打つ
pyautogui.write("Hello! Auto PC test.", interval=0.05)
pyautogui.press("enter")
pyautogui.write("Step 1 OK!", interval=0.05)
