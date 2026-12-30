import random
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

# 特定ユーザーがこのコマンドを使った時、ランダムな数字の代わりに表示する文章。
# ユーザーIDをキーにして、下に追加してください(Discordの開発者モードを有効にし、
# 対象ユーザーを右クリック→「IDをコピー」で取得できます)。
# 例: 123456789012345678: "お前には見せてやらない",
SPECIAL_MESSAGES: dict[int, str] = {
       
}


class Fun(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="crime", description="Calc Num")
    @app_commands.describe(member="対象を指定する場合(省略時は自分の数字になります)")
    async def random_number(
        self, interaction: discord.Interaction, member: Optional[discord.Member] = None
    ):
        target = member or interaction.user
        mention_prefix = f"{target.mention} " if member is not None else ""

        special_message = SPECIAL_MESSAGES.get(target.id)
        if special_message is not None:
            await interaction.response.send_message(f"{mention_prefix}{special_message}")
            return

        number = random.randint(0, 500)
        if 0 <= number and number < 100:
            await interaction.response.send_message(f"{mention_prefix}数字、"+str(number)+"だって。良かったね")

        elif 100 <= number and number < 300:
            await interaction.response.send_message(f"{mention_prefix}"+str(number)+"だって。")

        else:
            await interaction.response.send_message(f"{mention_prefix}すごいね、"+str(number)+"だって。300オーバー大変だね")



async def setup(bot: commands.Bot):
    await bot.add_cog(Fun(bot))
