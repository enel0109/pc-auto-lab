# pc-auto-lab

PythonでPC操作を自動化する練習用リポジトリです。

> **⚠ このリポジトリは公開（Public）です。**
> 誰でも Issue を作れます。**Issue には個人情報・パスワード・APIキー・秘密情報は絶対に書かないでください。**
> Step 5 が実行するのは「作成者が許可ユーザー（`.env` の `ALLOWED_AUTHOR`、未設定時は enel0109 本人）」かつ「ラベル `pc-task`」の open な Issue だけです。
> 他人の Issue は無視します。実行前には必ず `y/n` の確認が入ります（確認は**開始時の1回だけ**。以降は自動で連続実行し、止めるときは `Ctrl+C` かマウスを左上すみへ）。

## 普段使うのはこの2つだけ

| ファイル | 用途 |
| --- | --- |
| `start_from_pickle.bat` | ピクルにチャットで頼んだ操作（GitHub Issue）を待って自動実行（Step 5） |
| `start_direct.bat` | 自分のPCで直接やりたいことを打って自動実行（Step 6） |

重複していた `run_step1.bat`〜`run_step6.bat` は削除しました（git の履歴には残っています）。Step 1〜3 の練習用スクリプトは `archive/` フォルダに保管してあります。

### ファイル構成

```text
pc-auto-lab/
├ start_from_pickle.bat   … 普段使う（Step 5）
├ start_direct.bat        … 普段使う（Step 6）
├ step4_agent.py          … Step 4（AIクリックの単体練習）
├ step5_bridge.py         … Step 5（共通ヘルパーもここ）
├ step6_multi.py          … Step 6（連続操作）
├ requirements.txt
├ .env.example
├ .gitignore
├ README.md
└ archive/
  ├ step1_hand.py         … 練習用（Step 1）
  ├ step2_eye.py          … 練習用（Step 2）
  └ step3_brain.py        … 練習用（Step 3）
```

| Step | テーマ | 内容 |
| --- | --- | --- |
| Step 1 | 手 | マウス／キーボード操作（`archive/step1_hand.py`） |
| Step 2 | 目 | スクリーンショット取得（`archive/step2_eye.py`） |
| Step 3 | 頭脳 | Gemini APIでスクショを認識・判断（`archive/step3_brain.py`） |
| Step 4 | 合体 | 目＋頭脳＋手（`step4_agent.py`：確認付きAIクリック） |
| Step 5 | 橋渡し | GitHub Issue の指示をPC操作へ（`step5_bridge.py`：開始時に1回確認、Step 6の連続操作を呼び出す） |
| Step 6 | 連続操作 | スクショ→AIが次の1手→実行のループ（`step6_multi.py`：最大10手、開始時に1回確認→以降は自動連続実行） |

## かんたん実行（ダブルクリック）

初回だけ `git clone`（または `git pull`）でファイルを取ってくれば、あとは `start_from_pickle.bat` か `start_direct.bat` をダブルクリックするだけで動きます。

ダブルクリックすると、次の処理が自動でまとめて行われます。

1. `git pull` で最新版に更新
2. `.venv`（仮想環境）が無ければ作成し、`requirements.txt` のパッケージを更新
3. `start_from_pickle.bat` なら `step5_bridge.py`、`start_direct.bat` なら `step6_multi.py` を実行

実行が終わると画面が止まったままになるので、結果を確認してから何かキーを押すと閉じられます。

`step4_agent.py` と `archive/` の Step 1〜3 には専用の `.bat` はありません。下の「動かし方」のように `.venv\Scripts\python.exe` で直接実行してください。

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
.venv\Scripts\python.exe step5_bridge.py
.venv\Scripts\python.exe step6_multi.py
.venv\Scripts\python.exe step4_agent.py
.venv\Scripts\python.exe archive\step1_hand.py
.venv\Scripts\python.exe archive\step2_eye.py
.venv\Scripts\python.exe archive\step3_brain.py
```

`activate` で有効化する場合は次の通りですが、PowerShell の実行ポリシーで
`.venv\Scripts\activate` が弾かれることがあります。その場合は上の
`.venv\Scripts\python.exe` を直接指定する形が確実です。

```powershell
.venv\Scripts\activate
pip install -r requirements.txt
python step6_multi.py
```

## 更新したときの流れ

```powershell
git pull
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe step6_multi.py
```

## 他の人が使う場合（Fork して `.env` の2行を設定）

このリポジトリを Fork して自分の PC で使う場合も、コードは書き換えずに `.env`（`.env.example` をコピーして作る）の次の2行を自分のものに変えるだけで動きます。

```dotenv
GITHUB_REPO=あなたのGitHubユーザー名/pc-auto-lab
ALLOWED_AUTHOR=あなたのGitHubユーザー名
```

- `GITHUB_REPO` … Step 5 が監視するリポジトリ（`owner/repo` 形式）。未設定なら `enel0109/pc-auto-lab` を使います
- `ALLOWED_AUTHOR` … PC操作の指示として実行してよい Issue の作成者（GitHub ユーザー名）。未設定なら `enel0109` を使います
- 自分の Fork の Issue で試すには、そのリポジトリにも `pc-task` ラベルを作っておいてください
- `.env` は `.gitignore` で除外されているので、書いた内容（APIキーなど）が GitHub に上がることはありません
- 起動時に「対象リポジトリ」と「許可ユーザー」が表示されるので、設定が合っているか確認できます

## Step 1 でやること

Step 1〜3 は練習用として `archive/` に保管してあります（実行: `.venv\Scripts\python.exe archive\step1_hand.py`）。

`archive/step1_hand.py` を実行すると、3秒待ってから Win キーで「notepad」と入力してメモ帳を開き、続けて次の文字を自動で打ち込みます。

```text
Hello! Auto PC test.
Step 1 OK!
```

## Step 2 でやること

`archive/step2_eye.py` を実行すると、3秒待ってから画面全体のスクリーンショットを撮り、
`screenshots\shot_YYYYMMDD_HHMMSS.png` として保存します。保存先フォルダは無ければ自動で作られます。

## Step 3 でやること

`archive/step3_brain.py` は、画面のスクリーンショットを撮って Gemini API に送り、
画面の説明と「次に押すとよさそうな要素の座標 (x, y)」を日本語で表示します。
スクリーンショットは `screenshots\latest.png` に保存します（毎回上書きするので、常に1枚だけ残ります）。
**第1版ではAIは自分でクリックしません**（座標を表示するだけ）。動作を確認できたら次のステップで自動クリックを有効にします。

### 準備（初回だけ）

1. Google AI Studio（https://aistudio.google.com/apikey ）で無料のAPIキーを取得
2. このフォルダの `.env.example` をコピーして `.env` にリネーム
3. `.env` を開き、`GEMINI_API_KEY=` の右側に取得したキーを貼る
4. `.venv\Scripts\python.exe archive\step3_brain.py` を実行（Step 4〜6 も同じ `.env` を使います）

モデルを変えたい場合は `.env` の `GEMINI_MODEL` を書き換えてください（デフォルトは `gemini-3.5-flash-lite`）。旧モデル名 `gemini-2.5-flash` が `.env` に残っていても自動で `gemini-3.5-flash-lite` に切り替わります。

`.env` は `.gitignore` で除外されているため、**APIキーが入った `.env` がGitHubに上がることはありません**。`.env` は自分PCの中だけに置き、他人に渡したりアップロードしたりしないでください。

## Step 4 でやること

`step4_agent.py` は、Step 2 の「目（スクショ）」、Step 3 の「頭脳（Gemini API）」、Step 1 の「手（マウス操作）」を合体させたものです。

1. AIにやらせたい操作を入力（空のままなら「スタートボタンをクリックして」）
2. 3秒後に画面全体のスクリーンショットを撮って `screenshots\latest.png` に保存し（毎回上書きで1枚だけ保持）、画面サイズを表示
3. Gemini API に画像と指示を送り、クリックすべき場所を JSON（対象名・理由・座標）で受け取る
4. **まずはクリックせず**、マウスをその場所へゆっくり動かすだけ（「おお、AIがそこを指した！」と視覚的に分かります）
5. 「この場所をクリックしますか？ (y/n)」と確認して、`y` のときだけクリック。`n` なら「キャンセルしました」と表示して何もしません。`y` でも `n` でもない誤入力（空や `yt6y` など）はスキップせず、聞き直します（Windows では確認の前に溜まっていたキー入力も捨てます）

対象が見つからなかったときや、回答を JSON として読めなかったときは、生の回答を表示して何も動かさずに終了します。座標は画面の範囲に収まるよう調整してから使います。
事前の準備（APIキーの設定）は Step 3 と同じです。`.venv\Scripts\python.exe step4_agent.py` で実行してください（専用の `.bat` はありません）。

## Step 5 でやること（ピクル ⇄ GitHub Issue ⇄ PC）

`step5_bridge.py` は、GitHub Issue に書いた指示を PC 操作（Step 6 の `step6_multi.run_task`：連続操作）へ橋渡しするスクリプトです。

1. リポジトリ（`.env` の `GITHUB_REPO`、未設定時は `enel0109/pc-auto-lab`）の Issue を **65秒おき（約1分おき）** に確認（公開 Issue の読み取りなので API トークンは不要。`Ctrl+C` で終了）。1時間で約55回なので、認証なしの GitHub API 上限（60回/時）を超えずに回せます
2. 次の条件を **すべて** 満たす Issue だけを対象にする
   - 作成者が **許可ユーザー**（`.env` の `ALLOWED_AUTHOR`、未設定時は `enel0109`。`user.login` と一致）。他人が作った Issue は無視する
   - ラベル **`pc-task`** が付いている
   - **open** である
   - Pull Request ではない
   - まだ処理していない（`.seen_issues.json` に無い）
3. 見つけたら番号・タイトル・本文を表示し、「この指示を PC で実行しますか？（途中で止めるにはマウスを左上すみへ） (y/n) >」で**最初に1回だけ**確認（`y` / `n` 以外の誤入力は聞き直し、Windows では確認前に溜まっていたキー入力も捨てる）
4. `y` のときだけ Step 6 の連続操作を実行。開始直後に CMD ウィンドウ自身を最小化してフォーカスを外し、あとは最大10手まで**自動で連続実行**します（毎手の `y/n` 確認はしません）。スクショ → Gemini が次の1手 → 実行 を繰り返し、`done` で終わり。終了時（`done` / エラー / 10手到達）に CMD ウィンドウを元に戻します。1クリックだけの指示でも、1手目に `click`、2手目に `done` が返って自然に終わります
5. 確認した Issue の番号はローカルの `.seen_issues.json`（`.gitignore` で除外）に記録し、同じ Issue を何度も聞かない

### Issue の書き方

GitHub で新しい Issue を作り、タイトルと本文に「PCにやらせたい操作」を書いて、ラベル `pc-task` を付けてください。本文は指示の一部としてそのまま Gemini に渡されます。

### 公開リポジトリでのセキュリティ注意（重要）

- **Issue には個人情報・パスワード・APIキー・住所・口座情報などの秘密情報は絶対に書かないでください。** Issue は誰でも読めます。
- 実行されるのは **許可ユーザー（`.env` の `ALLOWED_AUTHOR`、未設定時は enel0109 本人）が作成した** かつ **ラベル `pc-task`** の **open な Issue** だけです。他人の Issue や PR は絶対に実行しません。
- 勝手な自動実行はしません。Issue を見つけても **開始時に1回だけ `y/n` 確認** が入り、`y` のあとは最大10手まで自動で連続実行します（途中で止めるときは `Ctrl+C` かマウスを左上すみへ）。
- `n` を選んだ Issue も処理済みとして記録されます。もう一度試したいときは `.seen_issues.json` からその番号を消すか、新しい Issue を作ってください。
- `.env` に `GITHUB_TOKEN` を入れておけば任意で認証して取得します（無くても動きます）。レート制限や通信エラーになったときは表示して次の回に待ちます。
- 実行中に止めたいときは `Ctrl+C`、またはマウスを画面の左上すみへ（`pyautogui.FAILSAFE`）。
- 画面のスクショは Gemini API に送信されます（Step 3・4 と同じ）。機密情報が映っている画面では実行しないでください。

事前の準備（APIキーの設定）は Step 3 と同じです。`start_from_pickle.bat` をダブルクリックするか、`.venv\Scripts\python.exe step5_bridge.py` で実行してください。

## Step 6 でやること（連続操作）

`step6_multi.py` は、1手だけで終わらず、**最大10手（`MAX_STEPS = 10`）まで連続で操作するエージェント**です。
**開始時に1回だけ `y` で確認 → 以降は自動で最後まで実行**します（毎手の `y/n` 確認はしません）。
毎回の流れは次の通りです。

1. 単体起動時は、目的を入力したあと「この指示を PC で実行しますか？（途中で止めるにはマウスを左上すみへ） (y/n) >」で1回だけ確認（Step 5 から呼ばれたときは Step 5 が確認済み）
2. 実行開始直後、いまアクティブなウィンドウ（CMD ウィンドウ自身）を最小化してフォーカスを外す（最小化できなくても落ちずにそのまま続行）。これで `type` や `press` が CMD に飛ばず、対象アプリへ届きやすくなります
3. 画面全体のスクリーンショットを撮り、`screenshots\latest.png` に保存（毎回上書きで1枚だけ保持）
4. ゴール・これまでの実行履歴・現在の画面を Gemini API に送り、次の1手を JSON で受け取る（「実行履歴だけで完了と判断せず、最新のスクショに結果が実際に映っているか確認してから `done` にすること」という注意つき）
5. 内容（操作・対象・理由・座標など）を表示し、確認なしでそのまま実行。履歴に追加して次の手へ
   （`run_task(..., confirm_each_step=True)` にすれば従来どおり毎手 `y/n` 確認にもできます）
6. AI が `done` を返したら正常終了。10手に達したら終了します
7. 終了時（`done` / エラー / 10手到達 / キャンセル）に、最小化した CMD ウィンドウを `.restore()` で元に戻して結果が見えるようにする

`type` / `press` の実行時に、アクティブウィンドウのタイトルに `cmd.exe` や `pc-auto-lab` や `Windows PowerShell` が入っていた場合は「フォーカスが CMD に残っている可能性」の警告を出します。余計な `Alt+Tab` などはせず、そのまま実行して実行ログ（履歴）に注記を残します。

AI が返すアクション（JSON形式）:

| action | 内容 | 動き |
| --- | --- | --- |
| `click` | クリック | マウスを対象へゆっくり移動（0.6秒）→ クリック |
| `double_click` | ダブルクリック | 同上 → ダブルクリック |
| `type` | 文字入力 | 英語・数字だけならキーを直接打ち込み（`pyautogui.write`）、日本語などを含むならクリップボードにコピーして貼り付け（`pyperclip` → `Ctrl+V`） |
| `press` | キーを押す | 1つなら `pyautogui.press`、同時押し（例: `["ctrl", "l"]`）なら `pyautogui.hotkey`。許可したキー（英数字・記号・修飾キー・名前付きキー）以外は拒否。2つ以上は最後以外が修飾キー（ctrl / alt / shift / win）であること |
| `scroll` | スクロール | 正＝上、負＝下。`-2000〜2000` に収める |
| `wait` | 待つ | `0.5〜5.0` 秒に収める |
| `done` | 完了 | 理由を表示してループを正常終了 |

- 座標 (x, y) は画像ピクセル座標として受け取り、画面サイズに合わせてスケーリングし、画面の外に出ないよう調整（clamp）します。
- 確認は最初の1回だけで、`y` / `n` 以外の誤入力は聞き直します（Step 4 と同じ `ask_yes_no`。Windows では確認前に溜まっていたキー入力を捨てます）。
- JSON として読めない回答や、知らないアクション・読み取れない値が返ってきたときは、何も動かさずに終了します。
- 日本語の入力に使う `pyperclip` は `requirements.txt` に入っているので、`start_direct.bat` なら自動でインストールされます。

事前の準備（APIキーの設定）は Step 3 と同じです。`start_direct.bat` をダブルクリックするか、`.venv\Scripts\python.exe step6_multi.py` で実行してください。

## 安全メモ

実行中に止めたいときは、**マウスを画面の左上すみへ持っていく**と強制停止します（`pyautogui.FAILSAFE = True`）。
最初の3秒の間に手を離しておいてください。

## 注意

APIキーなどを入れる `.env` や、スクリーンショット画像（`*.png` / `*.jpg` / `*.jpeg`）、
保存先フォルダ（`screenshots/`）、処理済み Issue 番号の記録（`.seen_issues.json`）は `.gitignore` で除外しています。
リポジトリに入っているのは `.env.example`（キーの枠だけの見本）です。

なお Step 3・4・5・6 では撮影した画面を Google の Gemini API に送信します。機密情報が映っている画面では実行しないでください。
