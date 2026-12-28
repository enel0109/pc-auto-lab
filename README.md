# pc-auto-lab

PythonでPC操作を自動化する練習用リポジトリです。

| Step | テーマ | 内容 |
| --- | --- | --- |
| Step 1 | 手 | マウス／キーボード操作（`step1_hand.py`） |
| Step 2 | 目 | スクリーンショット取得（予定） |
| Step 3 | 頭脳 | AI連携（予定） |

## 動かし方（Windows PowerShell）

```powershell
git clone https://github.com/enel0109/pc-auto-lab.git
cd pc-auto-lab
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python step1_hand.py
```

## Step 1 でやること

`step1_hand.py` を実行すると、3秒待ってから Win キーで「notepad」と入力してメモ帳を開き、続けて次の文字を自動で打ち込みます。

```text
Hello! Auto PC test.
Step 1 OK!
```

## 安全メモ

実行中に止めたいときは、**マウスを画面の左上すみへ持っていく**と強制停止します（`pyautogui.FAILSAFE = True`）。
最初の3秒の間に手を離しておいてください。

## 注意

APIキーなどを入れる `.env` や、スクリーンショット画像（`*.png` / `*.jpg` / `*.jpeg`）は `.gitignore` で除外しています。
