import asyncio
import os
import signal

import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = os.getenv("GUILD_ID")
# 起動時・定期的な自発メッセージの投稿先(STARTUP_CHANNEL_IDS)と間隔は、
# cogs/auto_message.py が環境変数から読み込んで処理する。

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

INITIAL_EXTENSIONS = [
    "cogs.moderation",
    "cogs.chat",
    "cogs.fun",
    "cogs.auto_message",
]


@bot.event
async def on_ready():
    print(f"ログイン完了: {bot.user} (ID: {bot.user.id})")

    # 導入している全サーバーで使えるよう、常にグローバル同期する(反映まで最大1時間かかる場合がある)
    synced = await bot.tree.sync()
    print(f"{len(synced)}個のスラッシュコマンドをグローバルに同期しました。")

    # GUILD_IDが指定されている場合、そのサーバーには即時反映させる(開発・動作確認用)
    if GUILD_ID:
        guild = discord.Object(id=int(GUILD_ID))
        bot.tree.copy_global_to(guild=guild)
        guild_synced = await bot.tree.sync(guild=guild)
        print(f"{len(guild_synced)}個のスラッシュコマンドをサーバー{GUILD_ID}に即時反映しました。")


def _install_stop_handlers(stop_event: asyncio.Event) -> None:
    """Ctrl+C(SIGINT)やtaskkill(SIGTERM)を受け取ったら、いきなり停止するのではなく
    stop_eventを立てて、終了メッセージを送る余地を作る。"""
    loop = asyncio.get_running_loop()

    def request_stop() -> None:
        if not stop_event.is_set():
            stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, request_stop)
        except NotImplementedError:
            # Windowsではadd_signal_handlerが使えないため、signalモジュールで登録する。
            signal.signal(sig, lambda _s, _f: loop.call_soon_threadsafe(request_stop))


async def _post_shutdown_message() -> None:
    """終了前に「おやすみ」の挨拶を投稿する。Discordとの接続が生きているうちに
    呼ぶ必要があるため、bot.close()より前に実行する。"""
    cog = bot.get_cog("AutoMessage")
    if cog is None:
        return
    try:
        # 生成と送信で待たされ続けて終了できなくなることがないよう、上限を設ける。
        await asyncio.wait_for(cog.post_shutdown_message(), timeout=60)
    except asyncio.TimeoutError:
        print("終了メッセージの送信がタイムアウトしました。")
    except Exception as e:
        print(f"終了メッセージの送信に失敗しました: {e}")


async def main():
    if not TOKEN:
        raise RuntimeError("DISCORD_TOKENが設定されていません。.envファイルを確認してください。")

    async with bot:
        for extension in INITIAL_EXTENSIONS:
            await bot.load_extension(extension)

        stop_event = asyncio.Event()
        _install_stop_handlers(stop_event)

        bot_task = asyncio.create_task(bot.start(TOKEN))
        stop_task = asyncio.create_task(stop_event.wait())
        # Botが自然に停止した場合と、停止要求を受けた場合の早い方で先に進む。
        done, pending = await asyncio.wait(
            {bot_task, stop_task}, return_when=asyncio.FIRST_COMPLETED
        )

        if stop_task in done:
            print("停止要求を受け取りました。終了メッセージを送信します…")
            await _post_shutdown_message()

        for task in pending:
            task.cancel()
        # bot.startが例外で終わっていた場合は、その内容を表に出す。
        if bot_task in done:
            bot_task.result()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        # シグナルハンドラで処理済み。ここに来た場合は静かに終了する。
        pass
