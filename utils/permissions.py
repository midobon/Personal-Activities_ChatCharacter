import discord
from discord import app_commands

from utils.command_settings import is_command_enabled


def is_owner_or_moderator(interaction: discord.Interaction) -> bool:
    """サーバー主、または「メンバーをタイムアウト」権限を持つモデレーターのみ許可する。"""
    if interaction.guild is None:
        return False
    if interaction.user.id == interaction.guild.owner_id:
        return True
    perms = interaction.user.guild_permissions
    return perms.moderate_members or perms.administrator


def mod_or_owner_check():
    return app_commands.check(is_owner_or_moderator)


class CommandDisabledError(app_commands.CheckFailure):
    """サーバー管理者がこのコマンドを無効化している場合に送出される。"""


def _is_command_toggle_enabled(interaction: discord.Interaction) -> bool:
    if interaction.guild is None or interaction.command is None:
        return True
    if not is_command_enabled(interaction.guild_id, interaction.command.name):
        raise CommandDisabledError(
            f"「/{interaction.command.name}」はこのサーバーで無効化されています。"
        )
    return True


def command_toggle_check():
    return app_commands.check(_is_command_toggle_enabled)
