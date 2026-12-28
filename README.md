# pc-auto-lab

PythonでPC操作を自動化する練習用リポジトリです。

> **⚠ このリポジトリは公開（Public）です。**
> 誰でも Issue を作れます。**Issue には個人情報・パスワード・APIキー・秘密情報は絶対に書かないでください。**
> Step 5 が実行するのは「作成者が enel0109 本人」かつ「ラベル `pc-task`」の open な Issue だけです。
> 他人の Issue は無視します。実行前には必ず `y/n` の確認が入ります。

| Step | テーマ | 内容 |
| --- | --- | --- |
| Step 1 | 手 | マウス／キーボード操作（`step1_hand.py`） |
| Step 2 | 目 | スクリーンショット取得（`step2_eye.py`） |
| Step 3 | 頭脳 | Gemini APIでスクショを認識・判断（`step3_brain.py`） |
| Step 4 | 合体 | 目＋頭脳＋手（`step4_agent.py`：確認付きAIクリック） |
| Step 5 | 橋渡し | GitHub Issue の指示をPC操作へ（`step5_bridge.py`：確認付き） |

## かんたん実行（ダブルクリック）

初回だけ `git pull` で `.bat` ファイルを取ってくれば、あとは `run_step1.bat` ／ `run_step2.bat` ／ `run_step3.bat` ／ `run_step4.bat` ／ `run_step5.bat` をダブルクリックするだけで動きます。

ダブルクリックすると、次の処理が自動でまとめて行われます。

1. `git pull` で最新版に更新
2. `.venv`（仮想環境）が無ければ作成し、`requirements.txt` のパッケージを更新
3. `step1_hand.py` ／ `step2_eye.py` ／ `step3_brain.py` ／ `step4_agent.py` ／ `step5_bridge.py` を実行

実行が終わると画面が止まったままになるので、結果を確認してから何かキーを押すと閉じられます。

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
.venv\Scripts\python.exe step3_brain.py
.venv\Scripts\python.exe step4_agent.py
.venv\Scripts\python.exe step5_bridge.py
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

## Step 3 でやること

`step3_brain.py` は、画面のスクリーンショットを撮って Gemini API に送り、
画面の説明と「次に押すとよさそうな要素の座標 (x, y)」を日本語で表示します。
**第1版ではAIは自分でクリックしません**（座標を表示するだけ）。動作を確認できたら次のステップで自動クリックを有効にします。

### 準備（初回だけ）

1. Google AI Studio（https://aistudio.google.com/apikey ）で無料のAPIキーを取得
2. このフォルダの `.env.example` をコピーして `.env` にリネーム
3. `.env` を開き、`GEMINI_API_KEY=` の右側に取得したキーを貼る
4. `run_step3.bat` をダブルクリック

モデルを変えたい場合は `.env` の `GEMINI_MODEL` を書き換えてください（デフォルトは `gemini-3.5-flash-lite`）。旧モデル名 `gemini-2.5-flash` が `.env` に残っていても自動で `gemini-3.5-flash-lite` に切り替わります。

`.env` は `.gitignore` で除外されているため、**APIキーが入った `.env` がGitHubに上がることはありません**。`.env` は自分PCの中だけに置き、他人に渡したりアップロードしたりしないでください。

## Step 4 でやること

`step4_agent.py` は、Step 2 の「目（スクショ）」、Step 3 の「頭脳（Gemini API）」、Step 1 の「手（マウス操作）」を合体させたものです。

1. AIにやらせたい操作を入力（空のままなら「スタートボタンをクリックして」）
2. 3秒後に画面全体のスクリーンショットを撮って `screenshots\step4_YYYYMMDD_HHMMSS.png` に保存し、画面サイズを表示
3. Gemini API に画像と指示を送り、クリックすべき場所を JSON（対象名・理由・座標）で受け取る
4. **まずはクリックせず**、マウスをその場所へゆっくり動かすだけ（「おお、AIがそこを指した！」と視覚的に分かります）
5. 「この場所をクリックしますか？ (y/n)」と確認して、`y` のときだけクリック。`n` なら「キャンセルしました」と表示して何もしません。`y` でも `n` でもない誤入力（空や `yt6y` など）はスキップせず、聞き直します（Windows では確認の前に溜まっていたキー入力も捨てます）

対象が見つからなかったときや、回答を JSON として読めなかったときは、生の回答を表示して何も動かさずに終了します。座標は画面の範囲に収まるよう調整してから使います。
事前の準備（APIキーの設定）は Step 3 と同じです。`run_step4.bat` をダブルクリックするか、`.venv\Scripts\python.exe step4_agent.py` で実行してください。

## Step 5 でやること（ピクル ⇄ GitHub Issue ⇄ PC）

`step5_bridge.py` は、GitHub Issue に書いた指示を PC 操作（Step 4 の `run_goal`）へ橋渡しするスクリプトです。

1. 公開リポジトリ `enel0109/pc-auto-lab` の Issue を **65秒おき（約1分おき）** に確認（公開 Issue の読み取りなので API トークンは不要。`Ctrl+C` で終了）。1時間で約55回なので、認証なしの GitHub API 上限（60回/時）を超えずに回せます
2. 次の条件を **すべて** 満たす Issue だけを対象にする
   - 作成者が **enel0109 本人**（`user.login == "enel0109"`）。他人が作った Issue は無視する
   - ラベル **`pc-task`** が付いている
   - **open** である
   - Pull Request ではない
   - まだ処理していない（`.seen_issues.json` に無い）
3. 見つけたら番号・タイトル・本文を表示し、「この指示を PC で試しますか？ (y/n) >」で確認（`y` / `n` 以外の誤入力は聞き直し、Windows では確認前に溜まっていたキー入力も捨てる）
4. `y` のときだけ Step 4 と同じ処理（スクショ → Gemini 判定 → マウス移動 →「この場所をクリックしますか？ (y/n) >」で確認してクリック）を実行
5. 確認した Issue の番号はローカルの `.seen_issues.json`（`.gitignore` で除外）に記録し、同じ Issue を何度も聞かない

### Issue の書き方

GitHub で新しい Issue を作り、タイトルと本文に「PCにやらせたい操作」を書いて、ラベル `pc-task` を付けてください。本文は指示の一部としてそのまま Gemini に渡されます。

### 公開リポジトリでのセキュリティ注意（重要）

- **Issue には個人情報・パスワード・APIキー・住所・口座情報などの秘密情報は絶対に書かないでください。** Issue は誰でも読めます。
- 実行されるのは **enel0109 本人が作成した** かつ **ラベル `pc-task`** の **open な Issue** だけです。他人の Issue や PR は絶対に実行しません。
- 勝手な自動実行はしません。Issue を見つけても **`y/n` 確認**、クリック前にも **もう一度 `y/n` 確認** の2段階です。
- `n` を選んだ Issue も処理済みとして記録されます。もう一度試したいときは `.seen_issues.json` からその番号を消すか、新しい Issue を作ってください。
- `.env` に `GITHUB_TOKEN` を入れておけば任意で認証して取得します（無くても動きます）。レート制限や通信エラーになったときは表示して次の回に待ちます。
- 実行中に止めたいときは `Ctrl+C`、またはマウスを画面の左上すみへ（`pyautogui.FAILSAFE`）。
- 画面のスクショは Gemini API に送信されます（Step 3・4 と同じ）。機密情報が映っている画面では実行しないでください。

事前の準備（APIキーの設定）は Step 3 と同じです。`run_step5.bat` をダブルクリックするか、`.venv\Scripts\python.exe step5_bridge.py` で実行してください。

## 安全メモ

実行中に止めたいときは、**マウスを画面の左上すみへ持っていく**と強制停止します（`pyautogui.FAILSAFE = True`）。
最初の3秒の間に手を離しておいてください。

## 注意

APIキーなどを入れる `.env` や、スクリーンショット画像（`*.png` / `*.jpg` / `*.jpeg`）、
保存先フォルダ（`screenshots/`）、処理済み Issue 番号の記録（`.seen_issues.json`）は `.gitignore` で除外しています。
リポジトリに入っているのは `.env.example`（キーの枠だけの見本）です。

なお Step 3・4・5 では撮影した画面を Google の Gemini API に送信します。機密情報が映っている画面では実行しないでください。
