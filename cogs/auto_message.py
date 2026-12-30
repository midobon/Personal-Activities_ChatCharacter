import os

import discord
from discord.ext import commands, tasks

# 起動時・定期的に自発メッセージを投稿するチャンネル(起動通知と同じ環境変数を共用)。
# 複数指定する場合はカンマ区切り。未設定なら自発メッセージ機能は無効。
STARTUP_CHANNEL_IDS = os.getenv("STARTUP_CHANNEL_IDS", "")

# 自発メッセージを投稿する間隔(分)。既定は240分(4時間)。
# 0以下にすると自発メッセージ機能を無効化する(起動時の投稿も行わない)。
try:
    AUTO_MESSAGE_INTERVAL_MINUTES = int(os.getenv("AUTO_MESSAGE_INTERVAL_MINUTES", "240"))
except ValueError:
    AUTO_MESSAGE_INTERVAL_MINUTES = 240

# 起動直後の挨拶のLLM生成に失敗した場合に代わりに投稿する固定文。
# (起動時は必ず「おはよう」から始める独り言調の仕様に合わせている)
STARTUP_FALLBACK_MESSAGE = "おはよう。……ふぁ、まだ眠いわ。"

# 終了時の挨拶のLLM生成に失敗した場合に代わりに投稿する固定文。
SHUTDOWN_FALLBACK_MESSAGE = "おやすみ。……もう寝るわ。"


def _parse_channel_ids(raw: str) -> list[int]:
    ids = []
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            ids.append(int(part))
        except ValueError:
            print(f"自発メッセージ: チャンネルID「{part}」が数値ではありません。")
    return ids


class AutoMessage(commands.Cog):
    """起動時および一定間隔ごとに、現在時刻を踏まえた自発メッセージを
    LLMで生成してチャンネルへ投稿するコグ。"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.channel_ids = _parse_channel_ids(STARTUP_CHANNEL_IDS)
        # 起動後の最初の投稿かどうか(最初は「おはよう」始まりの起動挨拶、
        # 2回目以降は時刻に合わせた自発メッセージにする)。
        self._did_startup = False

    async def cog_load(self) -> None:
        if not self.channel_ids or AUTO_MESSAGE_INTERVAL_MINUTES <= 0:
            # 送信先未設定、または間隔が無効の場合は何もしない。
            return
        # tasks.loopの最初の1回(=起動時)と、以降の定期実行を1つのループで担う。
        self._auto_message_loop.change_interval(minutes=AUTO_MESSAGE_INTERVAL_MINUTES)
        self._auto_message_loop.start()

    async def cog_unload(self) -> None:
        self._auto_message_loop.cancel()

    # 実際の間隔はcog_loadでchange_intervalにより上書きするため、ここの値は仮。
    @tasks.loop(minutes=240)
    async def _auto_message_loop(self) -> None:
        await self._post_time_message()

    @_auto_message_loop.before_loop
    async def _before_auto_message_loop(self) -> None:
        # Botの接続完了(チャンネル取得が可能になる)まで待ってから最初の投稿を行う。
        await self.bot.wait_until_ready()

    async def _post_time_message(self) -> None:
        # 起動後の最初の投稿は「おはよう」始まりの起動挨拶、以降は時刻に合わせる。
        is_startup = not self._did_startup
        self._did_startup = True

        text = ""
        chat_cog = self.bot.get_cog("Chat")
        if chat_cog is not None:
            try:
                if is_startup:
                    text = await chat_cog.generate_startup_greeting()
                else:
                    text = await chat_cog.generate_time_message()
            except Exception as e:
                print(f"自発メッセージの生成に失敗しました: {e}")

        if not text:
            if is_startup:
                # 起動挨拶は必ず投稿する(固定の「おはよう」始まりの文にフォールバック)。
                text = STARTUP_FALLBACK_MESSAGE
            else:
                # 定期投稿は、時刻に合わない固定文を出すより今回はスキップする。
                return

        await self._broadcast(text, chat_cog)

    async def _broadcast(self, text: str, chat_cog=None) -> None:
        """設定された全チャンネルへ投稿する。"""
        # LLMが生成した文章にメンション文字列が含まれていても通知として機能させない。
        no_mentions = discord.AllowedMentions.none()
        for channel_id in self.channel_ids:
            channel = self.bot.get_channel(channel_id)
            try:
                if channel is None:
                    channel = await self.bot.fetch_channel(channel_id)
                await channel.send(text, allowed_mentions=no_mentions)
                # 送信できた分だけ、そのチャンネルの参考情報に自分の発言として
                # 記録する(挨拶に返事をされた際に文脈として拾えるようにするため)。
                if chat_cog is not None:
                    chat_cog.record_own_message(channel_id, text)
            except discord.HTTPException as e:
                # チャンネルが見つからない・送信権限がない等でもBotは止めない。
                print(f"自発メッセージの送信に失敗しました (channel={channel_id}): {e}")

    async def post_shutdown_message(self) -> None:
        """Bot終了時に「おやすみ」の挨拶を投稿する(bot.pyの終了処理から呼ばれる)。
        Discordとの接続が切れる前に送る必要があるため、bot.close()より先に
        呼び出すこと。"""
        if not self.channel_ids:
            return

        text = ""
        chat_cog = self.bot.get_cog("Chat")
        if chat_cog is not None:
            try:
                text = await chat_cog.generate_shutdown_greeting()
            except Exception as e:
                print(f"終了メッセージの生成に失敗しました: {e}")
        # 終了時は必ず挨拶する(生成できなければ固定文)。
        await self._broadcast(text or SHUTDOWN_FALLBACK_MESSAGE)


async def setup(bot: commands.Bot):
    await bot.add_cog(AutoMessage(bot))
