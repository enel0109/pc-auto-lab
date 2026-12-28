import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from google import genai
import pyautogui

try:
    import msvcrt  # Windows でのみ使えるキー入力用モジュール
except ImportError:  # Windows 以外
    msvcrt = None

# 暴走防止の保険（Step 1〜3 と同じ）
pyautogui.FAILSAFE = True

SAMPLE_KEY = "ここにGoogle_AI_StudioのAPIキーを貼る"
DEFAULT_MODEL = "gemini-3.5-flash-lite"
# 旧モデル名が .env に残っていても自動で新しいモデルに切り替える
OLD_MODEL_ALIASES = {"gemini-2.5-flash": DEFAULT_MODEL}
DEFAULT_GOAL = "スタートボタンをクリックして"
JSON_FORMAT = '{"found": true, "target": "対象の名前", "reason": "理由", "x": 123, "y": 456}'


def flush_stdin():
    """Windows で、確認前に溜まっていたキー入力（打ち間違いや余分な Enter）を捨てる。

    非 Windows では何もしない。
    """
    if msvcrt is None:
        return
    try:
        while msvcrt.kbhit():
            msvcrt.getwch()
    except Exception:
        pass


def ask_yes_no(prompt):
    """y/n の確認を取る。「y」なら True、「n」なら False（大文字小文字は無視）。

    それ以外の入力（空や「yt6y」のような誤入力）は、スキップとして扱わず
    「y」か「n」を入力してください、と表示して同じ質問を聞き直す。
    確認の直前に残っていたキー入力も flush_stdin() で捨てる。
    """
    while True:
        flush_stdin()
        raw = input(prompt)
        answer = raw.strip().lower()
        if answer == "y":
            return True
        if answer == "n":
            return False
        print(f"「y」か「n」を入力してください（入力: {raw.strip()}）")


def extract_json(text):
    """Gemini の回答から JSON オブジェクトだけを取り出して dict で返す。取り出せなければ None。"""
    if not text:
        return None
    s = text.strip()

    # コードフェンス（```json ... ```）が付いていたら中身だけにする
    fence = re.search(r"```(?:json)?\s*(.*?)\s*```", s, re.DOTALL | re.IGNORECASE)
    if fence:
        s = fence.group(1).strip()

    try:
        data = json.loads(s)
    except (json.JSONDecodeError, ValueError):
        # 前後に説明文が混ざっていたら、最初の { から最後の } を切り出して試す
        start = s.find("{")
        end = s.rfind("}")
        if start == -1 or end <= start:
            return None
        try:
            data = json.loads(s[start:end + 1])
        except (json.JSONDecodeError, ValueError):
            return None

    return data if isinstance(data, dict) else None


def clamp(value, low, high):
    """value を low〜high の範囲に収める。"""
    return max(low, min(high, value))


class SetupError(Exception):
    """GEMINI_API_KEY の未設定など、実行前に準備が必要な状態。"""


SETUP_GUIDE = (
    "GEMINI_API_KEY が設定されていません。\n"
    "次の手順で設定してください。\n"
    "  1. Google AI Studio (https://aistudio.google.com/apikey) で無料のAPIキーを取得\n"
    "  2. このフォルダの .env.example をコピーして .env にリネーム\n"
    "  3. .env を開き、GEMINI_API_KEY= の右側に取得したキーを貼る\n"
    "  ※ .env は .gitignore で除外されているのでGitHubには上がりません。"
)


def get_api_key():
    """.env を読み込み、GEMINI_API_KEY を返す。未設定なら SetupError を送出する。"""
    load_dotenv()
    api_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not api_key or api_key == SAMPLE_KEY:
        raise SetupError(SETUP_GUIDE)
    return api_key


def get_model():
    """使用する Gemini モデル名を返す（旧モデル名は自動で新しい名前に読み替え）。"""
    model = (os.getenv("GEMINI_MODEL") or "").strip()
    if not model:
        return DEFAULT_MODEL
    if model in OLD_MODEL_ALIASES:
        return OLD_MODEL_ALIASES[model]
    return model


def run_goal(goal):
    """指示 goal を1回実行する（Step 5 の step5_bridge.py からも呼び出す）。

    スクリーンショット撮影 → Gemini でクリック対象を判定 → マウス移動 →
    「この場所をクリックしますか？ (y/n)」で確認 → y のときだけクリック。

    戻り値は結果を表す文字列:
      "clicked" / "cancelled" / "not_found" / "parse_error" / "error"
    APIキー未設定など設定の問題は SetupError を送出する。
    """
    api_key = get_api_key()
    model = get_model()
    if (os.getenv("GEMINI_MODEL") or "").strip() in OLD_MODEL_ALIASES:
        print(f"※旧モデル名のため {model} に切り替えました")

    # 保存先フォルダ（.gitignore でGit管理外にしてある）
    out_dir = Path("screenshots")
    out_dir.mkdir(exist_ok=True)

    print("3秒後に画面を撮影して Gemini に送ります…")
    time.sleep(3)

    w, h = pyautogui.size()
    print(f"画面サイズ: {w} x {h}")

    filename = out_dir / f"step4_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    img = pyautogui.screenshot()
    img.save(filename)
    print(f"保存完了: {filename}  （画像サイズ: {img.width} x {img.height}）")

    full_prompt = (
        f"指示: {goal}\n\n"
        "いま送った画像はPCの画面全体のスクリーンショットです。"
        "指示に合うクリック対象を1つ探してください。\n"
        "次の形式のJSONだけを返してください（説明文やコードフェンスは付けない）:\n"
        f"{JSON_FORMAT}\n"
        "・found: 対象が見つかれば true、見つからなければ false\n"
        "・target: 対象の名前\n"
        "・reason: そこだと判断した理由\n"
        f"・x, y: 対象の中心のピクセル座標。画像の左上 (0, 0) 〜 右下 ({w}, {h})"
        f"（画像の実サイズ {img.width} x {img.height}）で答える\n"
        "見つからないときは found を false にし、x と y は 0 にしてください。"
    )

    print(f"Gemini ({model}) に問い合わせ中…")
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=[full_prompt, img],
        )
    except Exception as e:
        print("\nGemini への問い合わせでエラーが発生しました:", type(e).__name__)
        print(str(e))
        return "error"

    raw = response.text or ""
    data = extract_json(raw)
    if data is None:
        print("\n===== Gemini の生レスポンス =====")
        print(raw or "（回答が空でした）")
        print("\nJSONとして解析できなかったので、何も動かさずに終了します。")
        return "parse_error"

    found = data.get("found")
    if isinstance(found, str):
        found = found.strip().lower() == "true"
    if not found:
        print("\n===== Gemini の生レスポンス =====")
        print(raw)
        print("\n対象が見つからなかったので、何も動かさずに終了します。")
        return "not_found"

    target = data.get("target", "（名前なし）")
    reason = data.get("reason", "（理由なし）")
    try:
        x = float(data.get("x"))
        y = float(data.get("y"))
    except (TypeError, ValueError):
        print("\n===== Gemini の生レスポンス =====")
        print(raw)
        print("\n座標 (x, y) が読み取れなかったので、何も動かさずに終了します。")
        return "error"

    # 画像の実サイズと画面サイズが違う場合（高DPIなど）に合わせてスケーリング
    scale_x = w / img.width
    scale_y = h / img.height
    px = round(x * scale_x)
    py = round(y * scale_y)
    cx = clamp(px, 0, w - 1)
    cy = clamp(py, 0, h - 1)
    if (cx, cy) != (px, py):
        print(f"※座標 ({px}, {py}) は画面の外だったので ({cx}, {cy}) に合わせました")

    print("\n===== AI が見つけた場所 =====")
    print(f"対象: {target}")
    print(f"理由: {reason}")
    print(f"座標: ({cx}, {cy})  （画面 {w} x {h}）")

    print("マウスをそこへゆっくり動かします…")
    pyautogui.moveTo(cx, cy, duration=0.8)

    if ask_yes_no("この場所をクリックしますか？ (y/n) > "):
        pyautogui.click()
        print("クリックしました！")
        return "clicked"
    print("キャンセルしました（マウスは動かしたままです）。")
    return "cancelled"


def main():
    # 入力を求める前に、.env の設定を確認しておく
    try:
        get_api_key()
    except SetupError as e:
        print(e)
        sys.exit(1)

    goal = input("AIにやらせたい操作（例: 検索ボックスをクリックして）> ").strip()
    if not goal:
        goal = DEFAULT_GOAL

    try:
        result = run_goal(goal)
    except SetupError as e:
        print(e)
        sys.exit(1)
    if result == "error":
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n中断しました（Ctrl+C）。")
    except pyautogui.FailSafeException:
        print("\nマウスが画面左上に移動したため、フェイルセーフで強制停止しました。")
    except Exception as e:
        print("\nエラーが発生しました:", type(e).__name__)
        print(str(e))
        sys.exit(1)
