"""Step 6: 連続操作 — スクショ → Gemini が次の1手 → 確認 → 実行 を繰り返す。

仕組み（最大 MAX_STEPS = 10 手）:
  1. 画面全体のスクリーンショットを撮って screenshots/step6_YYYYMMDD_HHMMSS_step{N}.png に保存
  2. ゴール・これまでの実行履歴・現在の画面を Gemini API に送り、次の1手を JSON で受け取る
  3. 内容を表示し、step4_agent.ask_yes_no(...) で「(y/n)」の確認を取る
     （クリック系は確認の前にマウスを対象へ移動して目視確認させる）
  4. y のときだけ実行し、履歴に追加して次の手へ。n のときは履歴に追加せず、その場で中断する
  5. AI が done を返したら正常終了

対応アクション（JSON形式）:
  {"action": "click", "x": 123, "y": 456, "target": "...", "reason": "..."}
  {"action": "double_click", "x": 123, "y": 456, "target": "...", "reason": "..."}
  {"action": "type", "text": "...", "reason": "..."}
  {"action": "press", "keys": ["enter"], "reason": "..."}  /  ["ctrl", "l"]
  {"action": "scroll", "amount": -500, "reason": "..."}   （正＝上、負＝下、-2000〜2000）
  {"action": "wait", "seconds": 1.5, "reason": "..."}     （0.5〜5.0）
  {"action": "done", "reason": "..."}

止め方: Ctrl+C、またはマウスを画面の左上すみへ（pyautogui.FAILSAFE）。
"""

import math
import os
import sys
import time
from datetime import datetime
from pathlib import Path

from google import genai
import pyautogui
import pyperclip

import step4_agent

# 暴走防止の保険（Step 1〜4 と同じ）
pyautogui.FAILSAFE = True

MAX_STEPS = 10
CLICK_MOVE_SECONDS = 0.6
SETTLE_SECONDS = 0.8
TYPE_INTERVAL = 0.04
SCROLL_LIMIT = 2000
WAIT_MIN = 0.5
WAIT_MAX = 5.0
MAX_KEYS = 5

# 同時押し（hotkey）の修飾キーとして使ってよいもの
MODIFIER_KEYS = {"ctrl", "alt", "shift", "win"}

# 名前で指定できるキー
NAMED_KEYS = {
    "enter", "return", "tab", "esc", "escape", "space", "backspace", "delete", "del",
    "insert", "home", "end", "pageup", "pagedown", "up", "down", "left", "right",
    "capslock", "numlock", "scrolllock", "printscreen", "pause", "apps", "menu",
    "volumeup", "volumedown", "volumemute", "playpause", "nexttrack", "prevtrack",
} | {f"f{n}" for n in range(1, 25)}

ACTION_GUIDE = """使えるアクション（この中のどれか1つだけ返す）:
1. {"action": "click", "x": 123, "y": 456, "target": "対象の名前", "reason": "理由"}
2. {"action": "double_click", "x": 123, "y": 456, "target": "対象の名前", "reason": "理由"}
3. {"action": "type", "text": "入力する文字", "reason": "理由"}
4. {"action": "press", "keys": ["enter"], "reason": "理由"}   （同時押しは ["ctrl", "l"] のように並べる）
5. {"action": "scroll", "amount": -500, "reason": "理由"}   （正＝上、負＝下、-2000〜2000）
6. {"action": "wait", "seconds": 1.5, "reason": "理由"}   （0.5〜5.0）
7. {"action": "done", "reason": "完了理由"}"""


def _to_number(value):
    """数値として読める値だけを float に変換する。読めなければ None（bool と NaN/Inf は不可）。"""
    if isinstance(value, bool) or value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(num):
        return None
    return num


def is_allowed_key(key):
    """press で押してよいキーか（1文字の英数字・記号、修飾キー、名前付きキーだけ許可）。"""
    if not isinstance(key, str) or not key or len(key) > 12:
        return False
    if key in MODIFIER_KEYS or key in NAMED_KEYS:
        return True
    if len(key) == 1 and key.isascii() and key.isprintable() and not key.isspace():
        return True
    return False


def normalize_keys(keys):
    """press の keys を検証して正規化したリストを返す。不正なら None。

    - 文字列1つでも、1要素のリストと同じ扱いにする
    - 2要素以上は、最後以外が修飾キー（ctrl / alt / shift / win）であること
    """
    if isinstance(keys, str):
        keys = [keys]
    if not isinstance(keys, list) or not keys or len(keys) > MAX_KEYS:
        return None

    normalized = []
    for key in keys:
        if not isinstance(key, str):
            return None
        k = key.strip().lower()
        if not is_allowed_key(k):
            return None
        normalized.append(k)

    if len(normalized) >= 2:
        for mod in normalized[:-1]:
            if mod not in MODIFIER_KEYS:
                return None
    return normalized


def screen_point(data, img_w, img_h, screen_w, screen_h):
    """JSON の x, y（画像ピクセル座標）を画面座標へスケーリングし、画面内に収める。

    戻り値は (cx, cy, clamped)。座標が読み取れなければ None。
    """
    x = _to_number(data.get("x"))
    y = _to_number(data.get("y"))
    if x is None or y is None:
        return None
    if img_w <= 0 or img_h <= 0:
        return None

    scale_x = screen_w / img_w
    scale_y = screen_h / img_h
    px = round(x * scale_x)
    py = round(y * scale_y)
    cx = step4_agent.clamp(px, 0, screen_w - 1)
    cy = step4_agent.clamp(py, 0, screen_h - 1)
    return cx, cy, (cx, cy) != (px, py)


def build_prompt(goal, history, img_w, img_h):
    """Gemini に送る、次の1手を決めるための指示文を作る。"""
    lines = [
        f"目的（ゴール）: {goal}",
        "",
        "いま送った画像はPCの画面全体のスクリーンショットです。",
        f"これまでの実行履歴（全{len(history)}手）:",
    ]
    if history:
        for i, entry in enumerate(history, 1):
            lines.append(f"  {i}. {entry}")
    else:
        lines.append("  （まだ何も操作していません）")

    lines += [
        "",
        f"ゴールを達成するために「次にやる1手」を1つ選び、次の形式のJSONだけを返してください"
        f"（説明文やコードフェンスは付けない）。操作は最大 {MAX_STEPS} 手までです。",
        ACTION_GUIDE,
        f"・x, y は画像のピクセル座標で答える。左上 (0, 0) 〜 右下 ({img_w}, {img_h})"
        f"（画像の実サイズ {img_w} x {img_h}）",
        "・ゴールを達成できたら action を done にし、reason に完了理由を書く",
        "・対象が見つからない、またはこれ以上進められないと判断したときは、無理に操作せず"
        " done を返し、reason に状況を書く",
    ]
    return "\n".join(lines)


def _print_raw_and_reason(raw, message):
    print("\n===== Gemini の生レスポンス =====")
    print(raw or "（回答が空でした）")
    print(f"\n{message}")


def _cancelled(step_no, executed_steps):
    print(
        f"キャンセルしました。連続操作を中断します"
        f"（{step_no}手目、実行済み {executed_steps} 手。この操作は履歴に追加していません）。"
    )
    return "cancelled"


def run_task(goal, max_steps=MAX_STEPS, client=None):
    """指示 goal を、最大 max_steps 手の連続操作で実行する（Step 5 の step5_bridge.py からも呼び出す）。

    毎回「スクショ撮影 → Gemini にゴール・履歴・現在画面を送る → 次の1手を JSON で受け取る →
    y/n 確認 → y なら実行」を繰り返す。

    戻り値は結果を表す文字列:
      "done"（AI が完了と判断） / "cancelled"（n で中断） / "max_steps"（上限到達）
      "parse_error"（JSON やアクションが読めない） / "error"（Gemini 問い合わせ失敗）
    APIキー未設定など設定の問題は step4_agent.SetupError を送出する。
    """
    api_key = step4_agent.get_api_key()
    model = step4_agent.get_model()
    if (os.getenv("GEMINI_MODEL") or "").strip() in step4_agent.OLD_MODEL_ALIASES:
        print(f"※旧モデル名のため {model} に切り替えました")

    if client is None:
        client = genai.Client(api_key=api_key)

    # 保存先フォルダ（.gitignore でGit管理外にしてある）
    out_dir = Path("screenshots")
    out_dir.mkdir(exist_ok=True)

    screen_w, screen_h = pyautogui.size()
    history = []

    print(f"Step 6 連続操作を開始します（最大 {max_steps} 手）")
    print(f"目的: {goal}")
    print(f"画面サイズ: {screen_w} x {screen_h}")
    print("3秒後に画面を撮影して Gemini に送ります…")
    time.sleep(3)

    for step_no in range(1, max_steps + 1):
        print(f"\n----- {step_no}手目 / 最大 {max_steps}手 -----")
        filename = out_dir / f"step6_{datetime.now().strftime('%Y%m%d_%H%M%S')}_step{step_no}.png"
        img = pyautogui.screenshot()
        img.save(filename)
        print(f"保存完了: {filename}  （画像サイズ: {img.width} x {img.height}）")

        prompt = build_prompt(goal, history, img.width, img.height)
        print(f"Gemini ({model}) に次の1手を問い合わせ中…")
        try:
            response = client.models.generate_content(
                model=model,
                contents=[prompt, img],
            )
        except Exception as e:
            print("\nGemini への問い合わせでエラーが発生しました:", type(e).__name__)
            print(str(e))
            return "error"

        raw = getattr(response, "text", None) or ""
        data = step4_agent.extract_json(raw)
        if data is None:
            _print_raw_and_reason(raw, "JSONとして解析できなかったので、何も動かさずに終了します。")
            return "parse_error"

        action = str(data.get("action") or "").strip().lower()
        reason = str(data.get("reason") or "（理由なし）")

        # --- 完了 ---
        if action == "done":
            print("\n===== AI の判断: 完了 =====")
            print(f"理由: {reason}")
            print(f"連続操作を終了します（{step_no}手目で完了、実行済み {len(history)} 手）。")
            return "done"

        # --- クリック / ダブルクリック ---
        if action in ("click", "double_click"):
            point = screen_point(data, img.width, img.height, screen_w, screen_h)
            if point is None:
                _print_raw_and_reason(raw, "座標 (x, y) が読み取れなかったので、何も動かさずに終了します。")
                return "parse_error"
            cx, cy, clamped = point
            target = str(data.get("target") or "（名前なし）")
            label = "ダブルクリック" if action == "double_click" else "クリック"

            print("\n===== AI が選んだ操作 =====")
            print(f"操作: {label}")
            print(f"対象: {target}")
            print(f"理由: {reason}")
            print(f"座標: ({cx}, {cy})  （画面 {screen_w} x {screen_h}）")
            if clamped:
                print(f"※座標が画面の外だったので ({cx}, {cy}) に収めました")

            print("マウスをそこへゆっくり動かします…")
            pyautogui.moveTo(cx, cy, duration=CLICK_MOVE_SECONDS)

            if action == "double_click":
                if not step4_agent.ask_yes_no("この場所をダブルクリックしますか？ (y/n) > "):
                    return _cancelled(step_no, len(history))
                pyautogui.doubleClick(interval=0.12)
                print("ダブルクリックしました！")
                entry = f"{step_no}手目: ({cx}, {cy})「{target}」をダブルクリックした"
            else:
                if not step4_agent.ask_yes_no("この場所をクリックしますか？ (y/n) > "):
                    return _cancelled(step_no, len(history))
                pyautogui.click()
                print("クリックしました！")
                entry = f"{step_no}手目: ({cx}, {cy})「{target}」をクリックした"

        # --- 文字入力 ---
        elif action == "type":
            text = data.get("text")
            if not isinstance(text, str) or text == "":
                _print_raw_and_reason(raw, "入力する文字 (text) が読み取れなかったので、何も動かさずに終了します。")
                return "parse_error"

            print("\n===== AI が選んだ操作 =====")
            print("操作: 文字入力")
            print(f"入力する文字: {text}")
            print(f"理由: {reason}")
            if not step4_agent.ask_yes_no("この文字を入力しますか？ (y/n) > "):
                return _cancelled(step_no, len(history))

            if text.isascii():
                pyautogui.write(text, interval=TYPE_INTERVAL)
                print("入力しました（キーを直接打ち込み）。")
                method = "直接キー入力"
            else:
                pyperclip.copy(text)
                pyautogui.hotkey("ctrl", "v")
                print("入力しました（クリップボードにコピーして貼り付け）。")
                method = "クリップボード貼り付け"
            entry = f"{step_no}手目: 「{text}」を入力した（{method}）"

        # --- キーを押す ---
        elif action == "press":
            keys = normalize_keys(data.get("keys"))
            if keys is None:
                _print_raw_and_reason(
                    raw,
                    "キーの指定が読み取れないか、許可されていないキーだったので、何も動かさずに終了します。",
                )
                return "parse_error"
            display = " + ".join(keys)

            print("\n===== AI が選んだ操作 =====")
            print(f"操作: キーを押す（{display}）")
            print(f"理由: {reason}")
            if not step4_agent.ask_yes_no(f"キー「{display}」を押しますか？ (y/n) > "):
                return _cancelled(step_no, len(history))

            if len(keys) == 1:
                pyautogui.press(keys[0])
            else:
                pyautogui.hotkey(*keys)
            print(f"キー「{display}」を押しました！")
            entry = f"{step_no}手目: キー「{display}」を押した"

        # --- スクロール ---
        elif action == "scroll":
            amount = _to_number(data.get("amount"))
            if amount is None:
                _print_raw_and_reason(raw, "スクロール量 (amount) が読み取れなかったので、何も動かさずに終了します。")
                return "parse_error"
            clamped_amount = int(round(step4_agent.clamp(amount, -SCROLL_LIMIT, SCROLL_LIMIT)))
            direction = "上" if clamped_amount > 0 else ("下" if clamped_amount < 0 else "（動かさない）")

            print("\n===== AI が選んだ操作 =====")
            print(f"操作: スクロール（{clamped_amount}、{direction}）")
            print(f"理由: {reason}")
            if clamped_amount != amount:
                print(f"※スクロール量は -{SCROLL_LIMIT}〜{SCROLL_LIMIT} に収めました")
            if not step4_agent.ask_yes_no(f"{clamped_amount} スクロールしますか？ (y/n) > "):
                return _cancelled(step_no, len(history))

            pyautogui.scroll(clamped_amount)
            print("スクロールしました！")
            entry = f"{step_no}手目: {clamped_amount} スクロールした（{direction}）"

        # --- 待つ ---
        elif action == "wait":
            seconds = _to_number(data.get("seconds"))
            if seconds is None:
                _print_raw_and_reason(raw, "待ち時間 (seconds) が読み取れなかったので、何も動かさずに終了します。")
                return "parse_error"
            wait_seconds = step4_agent.clamp(seconds, WAIT_MIN, WAIT_MAX)

            print("\n===== AI が選んだ操作 =====")
            print(f"操作: 待つ（{wait_seconds:.1f} 秒）")
            print(f"理由: {reason}")
            if wait_seconds != seconds:
                print(f"※待ち時間は {WAIT_MIN}〜{WAIT_MAX} 秒に収めました")
            if not step4_agent.ask_yes_no(f"{wait_seconds:.1f} 秒待ちますか？ (y/n) > "):
                return _cancelled(step_no, len(history))

            time.sleep(wait_seconds)
            print("待ちました。")
            entry = f"{step_no}手目: {wait_seconds:.1f} 秒待った"

        # --- 知らないアクション ---
        else:
            _print_raw_and_reason(
                raw,
                f"知らないアクション「{action or '（空）'}」だったので、何も動かさずに終了します。",
            )
            return "parse_error"

        history.append(entry)
        # 画面が切り替わるのを少し待ってから次のスクショへ
        time.sleep(SETTLE_SECONDS)

    print(f"\n最大 {max_steps} 手に達したので終了します（実行済み {len(history)} 手）。")
    return "max_steps"


def main():
    # 入力を求める前に、.env の設定を確認しておく
    try:
        step4_agent.get_api_key()
    except step4_agent.SetupError as e:
        print(e)
        sys.exit(1)

    goal = input("AIにやらせたい操作（例: 検索ボックスをクリックして「テスト」と入力して）> ").strip()
    if not goal:
        goal = step4_agent.DEFAULT_GOAL

    try:
        result = run_task(goal)
    except step4_agent.SetupError as e:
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
