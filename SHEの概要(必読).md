# Discord Bot(モデレーション + AIキャラクターチャット)

モデレーション機能、対話機能を持つ、ローカルLLMを組み込んだDiscord用 AI botの椎ちゃん(SHEちゃん)

SHEの人格元：-
開発者：midobon
協力者：-


# 動作環境、ソースコードについて
以下のPC性能で動作する事を確認しています。
   CPU　:Intel Core i7-6850K
   GPU　:NVIDIA GeForce GTX1080
   RAM　:64GB
   言語　:Python
LLMモデル:Ollama Llama-3 ELYZA-JP-8B

SHEちゃんの頭脳となる、Ollama Llama-3 ELYZA-JP-8Bを選択した理由を以下に記す。
・8GBしかないVRAMで十分に動作できるため（動作中は約7.5GBを占有する。また、メッセージを出力する際にGPU使用率が90~100%を推移した。RTX4000番台ではどの程度か不明）
・日本語に特化したモデルであるため


## フォルダ・ファイル構成

```
cogs/                      Botの機能コグ
├─ auto_message.py         起動,停止時・定期の自発メッセージ投稿
├─ chat.py                 AIキャラクターチャット機能本体(人格設定・応答生成)
├─ fun.py                  /crime コマンドなど、皆使えるお遊び系コマンド集
└─ moderation.py           モデレーションコマンド(purge/warn/timeout等)


data/                      実行時データ(大半が.gitignore対象、初回実行時に自動生成)
├─ chat_logs/              会話ログ(.gitignore対象)
├─ warnings.json           警告データ(.gitignore対象、未作成でも動作)
├─ command_settings.json   コマンドON/OFF設定(.gitignore対象、未作成でも動作)
└─ images/                 画像トリガー用の画像ファイル

documents/                 キャラクター設定資料

ollama/                    Ollama用カスタムModelfile

utils/                     共通ユーティリティ
├─ permissions.py          権限チェック・コマンドON/OFF判定
├─ command_settings.py     コマンドON/OFF設定の読み書き
├─ storage.py              警告データの読み書き
├─ context.py              現在時刻・天気情報の取得
└─ websearch.py            Web検索(DuckDuckGo)の実行と結果の整形


.env.example               環境変数(トークン等)。

.gitignore                 gitで管理する際、アップロードしないファイルを指定できる。

bot.py                     起動エントリーポイント

config.py                  モデレーションコマンドのマスタースイッチ(有効/無効)

requirements.txt           依存パッケージ一覧

```


## セットアップ

1. `pip install -r requirements.txt`
2. `.env.example` を `.env` にコピーして設定
   - `DISCORD_TOKEN`: Botトークン(必須)
   - `GUILD_ID`: 開発用サーバーID(任意、指定するとコマンド反映が速い)
   - `STARTUP_CHANNEL_IDS`: 起動時・定期的にAIが自発メッセージを投稿するチャンネルID(任意、カンマ区切りで複数可)
   - `AUTO_MESSAGE_INTERVAL_MINUTES`: 自発メッセージの投稿間隔(分)。既定240分、0以下で無効

3. [Ollama](https://ollama.com/) をインストールし、モデルを作成
   ```
   ollama pull huggingface.co/elyza/Llama-3-ELYZA-JP-8B-GGUF:latest
   ollama create elyza-jp-8b-fixed -f ollama/Modelfile.elyza-jp-8b-fixed
   ```
   (Ollama自動インポート時の誤ったテンプレート(ChatML)適用を修正したカスタムModelfile)
4. `python bot.py` で起動。AI会話機能を使わない場合は `bot.py` の `INITIAL_EXTENSIONS` から該当コグを削除してください。


## コマンド一覧

・サーバオーナ、モデレータのみ

 `/purge amount [member]`
 指定した数量分の直近のメッセージを削除。名前を入力して、その人だけのメッセージの削除も可

 `/warn` `/warnings` `/unwarn` `/clearwarnings`
 警告の追加・確認・削除

 `/timeout` `/untimeout`
 タイムアウトの設定・解除

 `/slowmode seconds`
チャンネルのスローモード設定(0で解除)

 `/commandtoggle` `/commandstatus`
 上記コマンドのサーバー別ON/OFF管理


・誰でも可
 `/crime [member]`
 ランダムな数字(犯罪係数)を表示。`member`指定でその人をメンションして表示

 `/search question`
 調べものを依頼。Web検索した上で回答するはず(口調はSHEちゃんのまま)。
 メンションで「調べて」と頼む場合は人格が優先され、素っ気なく断られることがある。
 確実に答えが欲しい時はコチラ。

 `/janken hand`
 SHEちゃんとじゃんけん。グー/チョキ/パーを選んで対戦し、勝敗とSHEちゃんの一言を表示。

 `/chinchiro`
 SHEちゃんとちんちろ。サイコロ3つを振り合い、役(ピンゾロ・アラシ・シゴロ・〇の目・目なし・ヒフミ)で勝敗を判定。

モデレーター限定コマンドは`moderate_members`権限(サーバー主は常に対象)を持たないユーザーには表示・実行不可。
`config.py`のマスタースイッチ、または`/commandtoggle`によるサーバー個別設定でも無効化できます(優先順位: `config.py`の無効化 > `/commandtoggle` > 既定で有効)。


## AIキャラクターチャット機能(`cogs/chat.py`)

- Botにメンションすると、ローカルLLM(Ollama、`elyza-jp-8b-fixed`)で応答します。外部API課金なし。誰でも使用可。
- ユーザーごとの会話履歴(直近6往復)とチャンネル全体の話題(参考情報)を踏まえて応答。現在時刻・天気([Open-Meteo](https://open-meteo.com/))も自動で加味します。
- キャラクター設定は`SYSTEM_PROMPT`、口調は`STYLE_REMINDER`、話し方の見本は`EXAMPLE_DIALOGUE`で管理。**会話ログ(`data/chat_logs/`)を見て良い/悪い受け答えを見つけたら、この3つを直接編集して改善する運用**です。
- プロンプトインジェクション対策(人格変更・設定漏洩・言語切替強制などの検知)と、出力側の最終防衛線(キャラクター逸脱・丁寧語スリップの検知→再生成)を実装済み。
- 特定キーワードで画像を返す機能(`IMAGE_TRIGGERS`、画像は`data/images/`に配置)。
- 応答生成はキュー化されており、複数メッセージが来ても1件ずつ順番に処理します(Ollama自体も同時1件までのため)。
- **Web検索**(`utils/websearch.py`): DuckDuckGoで検索し、結果を踏まえて回答します。使用モデルはtool-calling非対応のため、検索要否をLLMに判断させず(推論回数が倍になりGPU負荷が上がるため)入力側で確定的に分岐しています。用途に応じて2つの入口があります。
  - **メンション + 「調べて」「検索して」「ググって」** — 人格優先。素っ気なく断られることもあります(実測で受け流し率およそ半分)。
  - **`/search` コマンド** — 回答優先。断らずに必ず事実を答えます(実測で受け流し 1/15)。
  - どちらも検索失敗時は通常応答へフォールバックします。
- 起動時は「おはよう」から始まる独り言、以降は`AUTO_MESSAGE_INTERVAL_MINUTES`間隔で時刻に応じた独り言を自発的に投稿します(`cogs/auto_message.py`)。
- Bot終了時は「おやすみ」から始まる独り言を投稿してから終了します。`Ctrl+C`や`taskkill`(通常)で終了した場合に動作し、タスクマネージャーの「タスクの終了」や`taskkill /F`のような強制終了ではOSが即座にプロセスを止めるため投稿されません。


## 開発者より

元々はモデレータの助けになるようなbot（メッセージの一括削除とか）を作るつもりだったが、途中からSHEちゃんを作ることに。
Discordサーバの皆様方にはこの場を借りて謝辞を述べる。
皆がSHEちゃんに話しかけてきてくれたから、ここまで成長できた（未だその精度に粗さが目立つが）と考える。心より感謝を申し上げる。

私の望むところは、SHEのソースコードを公開することによる彼女の高知能化、そしてこの開発・改良作業の属人化を防ぐことにある。

皆が興味・関心を持ってコードに触れ、考え、そして何よりSHEとの会話を楽しんでくれることを祈る。



========== 以上 ==========
