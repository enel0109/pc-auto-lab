import os
import sys
from datetime import datetime
from pathlib import Path
import time

from dotenv import load_dotenv
from google import genai
import pyautogui

# 暴走防止の保険（Step 1・2 と同じ）
pyautogui.FAILSAFE = True

SAMPLE_KEY = "ここにGoogle_AI_StudioのAPIキーを貼る"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
# 旧モデル名が .env に残っていても自動で新しいモデルに切り替える
OLD_MODEL_ALIASES = {"gemini-2.5-flash": DEFAULT_MODEL}
DEFAULT_PROMPT = (
    "今この画面に表示されているものを簡潔に説明して、"
    "次に操作するなら面白そうな要素と座標(x, y)を1つ提案してください"
)

# .env を読み込む（.env は .gitignore でGit管理外）
load_dotenv()

api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
if not api_key or api_key == SAMPLE_KEY:
    print("GEMINI_API_KEY が設定されていません。")
    print("次の手順で設定してください。")
    print("  1. Google AI Studio (https://aistudio.google.com/apikey) で無料のAPIキーを取得")
    print("  2. このフォルダの .env.example をコピーして .env にリネーム")
    print("  3. .env を開き、GEMINI_API_KEY= の右側に取得したキーを貼る")
    print("  ※ .env は .gitignore で除外されているのでGitHubには上がりません。")
    sys.exit(1)

model = (os.getenv("GEMINI_MODEL") or "").strip()
if not model:
    model = DEFAULT_MODEL
elif model in OLD_MODEL_ALIASES:
    model = OLD_MODEL_ALIASES[model]
    print(f"※旧モデル名のため {model} に切り替えました")

# 保存先フォルダ（.gitignore でGit管理外にしてある）
out_dir = Path("screenshots")
out_dir.mkdir(exist_ok=True)

print("3秒後に画面を撮影して Gemini に送ります…")
time.sleep(3)

size = pyautogui.size()
print(f"画面サイズ: {size.width} x {size.height}")

filename = out_dir / f"step3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
img = pyautogui.screenshot()
img.save(filename)
print(f"保存完了: {filename}")

prompt = input("AIへの指示（例: 検索ボックスの場所を教えて）> ").strip()
if not prompt:
    prompt = DEFAULT_PROMPT

# 座標を答えてもらうときの参考に画面サイズを添える
full_prompt = f"{prompt}\n\n（画面サイズ: {size.width} x {size.height} ピクセル。座標は左上を(0, 0)としたピクセルで答えてください）"

print(f"Gemini ({model}) に問い合わせ中…")
try:
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=[full_prompt, img],
    )
    print("\n===== Gemini の回答 =====")
    print(response.text or "（回答が空でした）")
except Exception as e:
    print("\nエラーが発生しました:", type(e).__name__)
    print(str(e))
    sys.exit(1)
