"""Step 5: 橋渡し — GitHub Issue に書いた指示を PC 操作（step6_multi の連続操作）へ渡す。

仕組み:
  1. リポジトリ（.env の GITHUB_REPO、未設定時は enel0109/pc-auto-lab）の open な Issue を
     65 秒おき（約1分おき）に確認する
     （APIトークン不要。.env に GITHUB_TOKEN があれば任意で使う）
  2. 次のすべてを満たす Issue だけを対象にする
       - 作成者が許可ユーザー（.env の ALLOWED_AUTHOR、未設定時は enel0109。user.login == ALLOWED_OWNER）
       - ラベル pc-task が付いている
       - open である
       - Pull Request ではない
       - まだ処理していない（.seen_issues.json に無い）
  3. 見つけたら番号・タイトル・本文を表示し
     「この指示を PC で実行しますか？（途中で止めるにはマウスを左上すみへ） (y/n)」で**最初に1回だけ**確認
     （y/n 以外の誤入力は聞き直し、Windows では確認前に溜まっていたキー入力も捨てる）
  4. y のときだけ step6_multi.run_task(指示) を実行する（Step 6 の連続操作）
     （開始前に1回確認したら、あとは最大10手まで自動で連続実行する。毎手の y/n 確認はしない。
       開始直後に CMD ウィンドウを最小化してフォーカスを外し、終了時に元に戻す。
       スクショ → Gemini が次の1手 → 実行 を繰り返し、done で終わる）
  5. 確認した Issue の番号は .seen_issues.json に保存し、同じ Issue を何度も聞かない

止め方: Ctrl+C、またはマウスを画面の左上すみへ（pyautogui.FAILSAFE）。
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv
import pyautogui

import step4_agent
import step6_multi

# 暴走防止の保険（Step 1〜4 と同じ）
pyautogui.FAILSAFE = True

# 既定値（enel0109 本人の環境）。.env の GITHUB_REPO / ALLOWED_AUTHOR が未設定でもそのまま動く
DEFAULT_REPO = "enel0109/pc-auto-lab"
DEFAULT_ALLOWED_OWNER = "enel0109"

# 現在の設定。main() の先頭で .env / 環境変数の値に切り替えられる（apply_env_config）
ALLOWED_OWNER = DEFAULT_ALLOWED_OWNER
REPO = DEFAULT_REPO
REQUIRED_LABEL = "pc-task"
# 約1分おき（1時間で約55回）。認証なしの GitHub API 上限（60回/時）に収まる間隔
POLL_INTERVAL = 65

API_URL = f"https://api.github.com/repos/{REPO}/issues"
SEEN_FILE = Path(".seen_issues.json")
PER_PAGE = 100
TIMEOUT = 15
USER_AGENT = "pc-auto-lab-step5-bridge"


class FetchError(Exception):
    """GitHub API から Issue を取得できなかった（レート制限・応答異常など）。"""


def apply_env_config():
    """環境変数 GITHUB_REPO / ALLOWED_AUTHOR を設定に反映する。

    未設定（または空）なら enel0109 本人の環境用の既定値を使う（後方互換）。
    Fork した人は .env に GITHUB_REPO=自分の名前/pc-auto-lab と
    ALLOWED_AUTHOR=自分のGitHubユーザー名 を書けば、コードを触らずに使える。
    """
    global ALLOWED_OWNER, REPO, API_URL

    repo = (os.getenv("GITHUB_REPO") or "").strip() or DEFAULT_REPO
    allowed = (os.getenv("ALLOWED_AUTHOR") or "").strip() or DEFAULT_ALLOWED_OWNER

    # GITHUB_REPO は owner/repo の形だけ受け付ける（打ち間違いで変な URL を作らない）
    parts = repo.split("/")
    if len(parts) != 2 or not parts[0] or not parts[1] or any(c.isspace() for c in repo):
        print(
            f"警告: GITHUB_REPO の形式が正しくありません（{repo!r}）。"
            f"「owner/repo」の形で書いてください。既定値 {DEFAULT_REPO} を使います。"
        )
        repo = DEFAULT_REPO

    REPO = repo
    ALLOWED_OWNER = allowed
    API_URL = f"https://api.github.com/repos/{REPO}/issues"
    return REPO, ALLOWED_OWNER


def load_seen(path=SEEN_FILE):
    """処理済み Issue 番号の集合を読み込む。ファイルが無い・壊れているときは空。"""
    try:
        text = Path(path).read_text(encoding="utf-8")
        data = json.loads(text)
    except (FileNotFoundError, OSError, json.JSONDecodeError, ValueError):
        return set()

    if isinstance(data, dict):
        data = data.get("seen", [])
    if not isinstance(data, list):
        return set()

    seen = set()
    for n in data:
        if isinstance(n, int) and not isinstance(n, bool):
            seen.add(n)
    return seen


def save_seen(seen, path=SEEN_FILE):
    """処理済み Issue 番号の集合を JSON で保存する。"""
    numbers = sorted(n for n in seen if isinstance(n, int) and not isinstance(n, bool))
    payload = {"seen": numbers}
    Path(path).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def has_label(issue, label_name):
    """Issue に指定ラベルが付いているか（大文字小文字は無視）。"""
    labels = issue.get("labels") or []
    if not isinstance(labels, list):
        return False
    wanted = label_name.strip().lower()
    for label in labels:
        if isinstance(label, dict):
            name = label.get("name")
        else:
            name = label
        if isinstance(name, str) and name.strip().lower() == wanted:
            return True
    return False


def is_allowed_issue(issue, seen):
    """PC操作の指示として扱ってよい Issue かどうか。

    公開リポジトリなので、他人が作った Issue・PR・未処理でない Issue は絶対に通さない。
    """
    if not isinstance(issue, dict):
        return False
    if "pull_request" in issue:
        # Issues API の結果には Pull Request も混ざるので除外する
        return False
    if issue.get("state") != "open":
        return False

    user = issue.get("user")
    login = user.get("login") if isinstance(user, dict) else None
    if login != ALLOWED_OWNER:
        return False

    if not has_label(issue, REQUIRED_LABEL):
        return False

    number = issue.get("number")
    if not isinstance(number, int) or isinstance(number, bool):
        return False
    if number in seen:
        return False

    return True


def filter_new_issues(issues, seen):
    """新しく確認すべき Issue だけを、番号の古い順に返す。"""
    if not isinstance(issues, list):
        return []
    picked = [issue for issue in issues if is_allowed_issue(issue, seen)]
    picked.sort(key=lambda issue: issue["number"])
    return picked


def build_goal(issue):
    """Issue のタイトルと本文から、step4_agent に渡す指示文字列を作る。"""
    title = (issue.get("title") or "").strip()
    body = (issue.get("body") or "").strip()
    if body:
        return f"{title}\n{body}"
    return title


def fetch_open_issues(token=None):
    """ラベル pc-task が付いた open Issue を取得する。失敗時は FetchError。"""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    params = {"state": "open", "labels": REQUIRED_LABEL, "per_page": PER_PAGE}

    try:
        resp = requests.get(API_URL, headers=headers, params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise FetchError(f"通信エラー: {type(e).__name__}: {e}") from e

    if resp.status_code in (403, 429) and (
        resp.headers.get("X-RateLimit-Remaining") == "0" or resp.status_code == 429
    ):
        reset = resp.headers.get("X-RateLimit-Reset")
        reset_text = ""
        if reset and reset.isdigit():
            reset_at = datetime.fromtimestamp(int(reset))
            reset_text = f"（解除予定: {reset_at.strftime('%H:%M:%S')}）"
        raise FetchError(
            f"GitHub API のレート制限に達しました{reset_text}。"
            "しばらく待つか、.env に GITHUB_TOKEN を設定してください。"
        )

    if resp.status_code == 403:
        raise FetchError("GitHub API に拒否されました（403）。時間をおいて再試行します。")

    if resp.status_code >= 400:
        raise FetchError(f"GitHub API がエラーを返しました（HTTP {resp.status_code}）。")

    try:
        data = resp.json()
    except ValueError as e:
        raise FetchError("GitHub API の応答を JSON として読めませんでした。") from e

    if not isinstance(data, list):
        raise FetchError("GitHub API の応答が想定の形式ではありません。")

    return data


def handle_issue(issue, seen, seen_path=SEEN_FILE):
    """1件の Issue を表示して最初に1回だけ y/n 確認し、y なら step6_multi.run_task を自動連続実行する。"""
    number = issue["number"]
    title = (issue.get("title") or "").strip() or "（タイトルなし）"
    body = (issue.get("body") or "").strip() or "（本文なし）"

    print("\n========================================")
    print(f"新しい Issue を見つけました: #{number}")
    print(f"タイトル: {title}")
    print("本文:")
    print(body)
    print("========================================")

    if step4_agent.ask_yes_no(step6_multi.START_CONFIRM_PROMPT):
        goal = build_goal(issue)
        print("確認しました。以降は自動で連続実行します（途中で止めるには Ctrl+C かマウスを左上すみへ）。")
        try:
            result = step6_multi.run_task(goal)
        except step4_agent.SetupError as e:
            print(e)
            print("設定が済んでいないため実行できません。この Issue は未処理のままにして、次の回にまた確認します。")
            return
        except pyautogui.FailSafeException:
            print("マウスが画面左上に移動したため、フェイルセーフで強制停止しました。")
            print("この Issue は未処理のままにして、次の回にまた確認します。")
            return
        print(f"実行結果: {result}")
    else:
        print("スキップしました（この Issue は処理済みとして記録します）。")

    seen.add(number)
    save_seen(seen, seen_path)
    print(f"処理済み Issue 番号: {sorted(seen)}")


def poll_once(seen, token=None, seen_path=SEEN_FILE):
    """GitHub API を1回確認し、新しい Issue があれば順に handle_issue する。"""
    stamp = datetime.now().strftime("%H:%M:%S")
    try:
        issues = fetch_open_issues(token)
    except FetchError as e:
        print(f"[{stamp}] {e} 次の回に待ちます。")
        return

    new_issues = filter_new_issues(issues, seen)
    if not new_issues:
        print(f"[{stamp}] 新しい指示はありません（open の {REQUIRED_LABEL} Issue {len(issues)} 件を確認）")
        return

    print(f"[{stamp}] 新しい指示が {len(new_issues)} 件あります。")
    for issue in new_issues:
        handle_issue(issue, seen, seen_path)


def main():
    # .env を読み込む（.env は .gitignore でGit管理外）
    load_dotenv()
    token = (os.getenv("GITHUB_TOKEN") or "").strip() or None
    # GITHUB_REPO / ALLOWED_AUTHOR は未設定なら既定値（enel0109/pc-auto-lab・enel0109）のまま
    apply_env_config()

    try:
        step4_agent.get_api_key()
    except step4_agent.SetupError as e:
        print(e)
        sys.exit(1)

    print("Step 5 橋渡し: GitHub Issue の指示を確認します")
    print(f"  対象リポジトリ: {REPO}")
    print(f"  許可ユーザー（Issue 作成者）: {ALLOWED_OWNER}")
    print(f"  条件: {ALLOWED_OWNER} が作成した open の Issue にラベル「{REQUIRED_LABEL}」")
    if not (os.getenv("GITHUB_REPO") or "").strip() and not (os.getenv("ALLOWED_AUTHOR") or "").strip():
        print("  （GITHUB_REPO / ALLOWED_AUTHOR は未設定のため既定値を使用中。Fork した場合は .env で設定してください）")
    print(f"  確認間隔: {POLL_INTERVAL} 秒（Ctrl+C で終了）")
    if token:
        print("  GITHUB_TOKEN: あり（認証して取得します）")
    else:
        print("  GITHUB_TOKEN: なし（公開 Issue をそのまま読み取ります）")

    seen = load_seen()
    print(f"  処理済み Issue 番号: {sorted(seen) if seen else 'なし'}")

    try:
        while True:
            poll_once(seen, token)
            time.sleep(POLL_INTERVAL)
    except KeyboardInterrupt:
        print("\n中断しました（Ctrl+C）。")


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
