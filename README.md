# pc-auto-lab

PythonでPC操作を自動化する練習用リポジトリです。

| Step | テーマ | 内容 |
| --- | --- | --- |
| Step 1 | 手 | マウス／キーボード操作（`step1_hand.py`） |
| Step 2 | 目 | スクリーンショット取得（`step2_eye.py`） |
| Step 3 | 頭脳 | AI連携（予定） |

## 動かし方（Windows PowerShell）

初回セットアップ：

```powershell
git clone https://github.com/enel0109/pc-auto-lab.git
cd pc-auto-lab
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

実行：

```powershell
.venv\Scripts\python.exe step1_hand.py
.venv\Scripts\python.exe step2_eye.py
```

`activate` で有効化する場合は次の通りですが、PowerShell の実行ポリシーで
`.venv\Scripts\activate` が弾かれることがあります。その場合は上の
`.venv\Scripts\python.exe` を直接指定する形が確実です。

```powershell
.venv\Scripts\activate
pip install -r requirements.txt
python step1_hand.py
```

## 更新したときの流れ

```powershell
git pull
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe step2_eye.py
```

## Step 1 でやること

`step1_hand.py` を実行すると、3秒待ってから Win キーで「notepad」と入力してメモ帳を開き、続けて次の文字を自動で打ち込みます。

```text
Hello! Auto PC test.
Step 1 OK!
```

## Step 2 でやること

`step2_eye.py` を実行すると、3秒待ってから画面全体のスクリーンショットを撮り、
`screenshots\shot_YYYYMMDD_HHMMSS.png` として保存します。保存先フォルダは無ければ自動で作られます。

## 安全メモ

実行中に止めたいときは、**マウスを画面の左上すみへ持っていく**と強制停止します（`pyautogui.FAILSAFE = True`）。
最初の3秒の間に手を離しておいてください。

## 注意

APIキーなどを入れる `.env` や、スクリーンショット画像（`*.png` / `*.jpg` / `*.jpeg`）、
保存先フォルダ（`screenshots/`）は `.gitignore` で除外しています。
