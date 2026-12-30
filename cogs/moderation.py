from datetime import timedelta
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from utils.permissions import CommandDisabledError, command_toggle_check, mod_or_owner_check
from utils import command_settings, storage


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ):
        if isinstance(error, CommandDisabledError):
            message = str(error)
        elif isinstance(error, app_commands.CheckFailure):
            message = "このコマンドはサーバー主またはモデレーターのみ使用できます。"
        elif isinstance(error, app_commands.CommandInvokeError) and isinstance(
            error.original, discord.Forbidden
        ):
            message = "Botの権限が不足しているため実行できませんでした。サーバー設定でBotのロールに必要な権限(チャンネルの閲覧、メッセージ履歴の閲覧、メッセージの管理など)が付与されているか確認してください。"
        else:
            message = f"エラーが発生しました: {error}"

        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)

    # ---------- メッセージ削除 ----------
    @app_commands.command(name="purge", description="メッセージを削除します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(
        amount="削除する件数(最大100)",
        member="指定した場合、そのユーザーのメッセージのみ削除します",
    )
    @mod_or_owner_check()
    @command_toggle_check()
    async def purge(
        self,
        interaction: discord.Interaction,
        amount: app_commands.Range[int, 1, 100],
        member: Optional[discord.Member] = None,
    ):
        await interaction.response.defer(ephemeral=True)

        def check(msg: discord.Message) -> bool:
            if member is None:
                return True
            return msg.author.id == member.id

        deleted = await interaction.channel.purge(limit=amount, check=check)
        target_desc = f"({member.mention}のメッセージのみ)" if member else ""
        await interaction.followup.send(
            f"{len(deleted)}件のメッセージを削除しました{target_desc}", ephemeral=True
        )

    # ---------- 警告機能 ----------
    @app_commands.command(name="warn", description="ユーザーに警告を出します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="警告対象のユーザー", reason="警告の理由")
    @mod_or_owner_check()
    @command_toggle_check()
    async def warn(
        self, interaction: discord.Interaction, member: discord.Member, reason: str
    ):
        count = storage.add_warning(
            interaction.guild_id, member.id, interaction.user.id, reason
        )
        await interaction.response.send_message(
            f"{member.mention} に警告しました。(累計{count}件)\n理由: {reason}"
        )

    @app_commands.command(name="warnings", description="ユーザーの警告一覧を表示します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="確認対象のユーザー")
    @mod_or_owner_check()
    @command_toggle_check()
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        warns = storage.get_warnings(interaction.guild_id, member.id)
        if not warns:
            await interaction.response.send_message(
                f"{member.mention} に警告はありません。", ephemeral=True
            )
            return

        lines = [
            f"{i}. {w['reason']} (モデレーター: <@{w['moderator_id']}>)"
            for i, w in enumerate(warns, start=1)
        ]
        await interaction.response.send_message(
            f"{member.mention} の警告一覧 ({len(warns)}件):\n" + "\n".join(lines),
            ephemeral=True,
        )

    @app_commands.command(name="unwarn", description="指定した番号の警告を削除します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="対象のユーザー", index="削除する警告の番号(/warningsで確認)")
    @mod_or_owner_check()
    @command_toggle_check()
    async def unwarn(
        self, interaction: discord.Interaction, member: discord.Member, index: int
    ):
        ok = storage.remove_warning(interaction.guild_id, member.id, index)
        if ok:
            await interaction.response.send_message(
                f"{member.mention} の警告 #{index} を削除しました。"
            )
        else:
            await interaction.response.send_message(
                "指定した番号の警告が見つかりません。", ephemeral=True
            )

    @app_commands.command(name="clearwarnings", description="ユーザーの警告を全て削除します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="対象のユーザー")
    @mod_or_owner_check()
    @command_toggle_check()
    async def clearwarnings(self, interaction: discord.Interaction, member: discord.Member):
        storage.clear_warnings(interaction.guild_id, member.id)
        await interaction.response.send_message(f"{member.mention} の警告を全て削除しました。")

    # ---------- 個人に対する制限機能(タイムアウト) ----------
    @app_commands.command(name="timeout", description="ユーザーを一定時間タイムアウト(発言禁止)にします")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="対象のユーザー", minutes="タイムアウトする時間(分)", reason="理由")
    @mod_or_owner_check()
    @command_toggle_check()
    async def timeout(
        self,
        interaction: discord.Interaction,
        member: discord.Member,
        minutes: app_commands.Range[int, 1, 40320],
        reason: str = "理由未指定",
    ):
        duration = discord.utils.utcnow() + timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        await interaction.response.send_message(
            f"{member.mention} を{minutes}分間タイムアウトにしました。理由: {reason}"
        )

    @app_commands.command(name="untimeout", description="ユーザーのタイムアウトを解除します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(member="対象のユーザー")
    @mod_or_owner_check()
    @command_toggle_check()
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member):
        await member.timeout(None)
        await interaction.response.send_message(f"{member.mention} のタイムアウトを解除しました。")

    # ---------- チャンネルに対する制限機能(スローモード) ----------
    @app_commands.command(name="slowmode", description="チャンネルのスローモード(送信間隔制限)を設定します")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(seconds="メッセージ送信の間隔(秒)。0で解除")
    @mod_or_owner_check()
    @command_toggle_check()
    async def slowmode(
        self,
        interaction: discord.Interaction,
        seconds: app_commands.Range[int, 0, 21600],
    ):
        channel = interaction.channel
        await channel.edit(slowmode_delay=seconds)
        if seconds == 0:
            await interaction.response.send_message(f"{channel.mention} のスローモードを解除しました。")
        else:
            await interaction.response.send_message(
                f"{channel.mention} のスローモードを{seconds}秒に設定しました。"
            )

    # ---------- コマンドのON/OFF切り替え ----------
    @app_commands.command(name="commandtoggle", description="モデレーションコマンドの有効/無効を切り替えます")
    @app_commands.default_permissions(moderate_members=True)
    @app_commands.describe(command_name="対象のコマンド", enabled="Trueで有効化、Falseで無効化")
    @app_commands.choices(
        command_name=[
            app_commands.Choice(name=name, value=name)
            for name in command_settings.TOGGLEABLE_COMMANDS
        ]
    )
    @mod_or_owner_check()
    async def commandtoggle(
        self,
        interaction: discord.Interaction,
        command_name: app_commands.Choice[str],
        enabled: bool,
    ):
        command_settings.set_command_enabled(interaction.guild_id, command_name.value, enabled)
        status = "有効化" if enabled else "無効化"
        message = f"「/{command_name.value}」を{status}しました。"
        if enabled and not command_settings.COMMAND_ENABLED.get(command_name.value, True):
            message += (
                "\n※ ただしこのコマンドは config.py 側で無効化されているため、"
                "この設定だけでは実際には有効になりません。"
            )
        await interaction.response.send_message(
            message, ephemeral=True
        )

    @app_commands.command(name="commandstatus", description="モデレーションコマンドの有効/無効状態を一覧表示します")
    @app_commands.default_permissions(moderate_members=True)
    @mod_or_owner_check()
    async def commandstatus(self, interaction: discord.Interaction):
        settings = command_settings.get_all_settings(interaction.guild_id)
        lines = [
            f"{'有効' if enabled else '無効'}: /{name}"
            for name, enabled in settings.items()
        ]
        await interaction.response.send_message("\n".join(lines), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
