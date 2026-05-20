import discord
from discord import app_commands
from discord.ext import commands
from database.db import get_db
from utils.embed_builder import success_embed, info_embed


class AFK(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="afk", description="Stel jezelf als AFK in")
    @app_commands.describe(reason="Reden voor AFK")
    async def afk(self, interaction: discord.Interaction, reason: str = "AFK"):
        async with await get_db() as db:
            await db.execute(
                "INSERT OR REPLACE INTO afk (guild_id, user_id, reason) VALUES (?, ?, ?)",
                (interaction.guild.id, interaction.user.id, reason)
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("AFK", f"Je bent nu AFK: **{reason}**"))

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT reason FROM afk WHERE guild_id = ? AND user_id = ?",
                (message.guild.id, message.author.id)
            )
            row = await cursor.fetchone()
            if row:
                await db.execute(
                    "DELETE FROM afk WHERE guild_id = ? AND user_id = ?",
                    (message.guild.id, message.author.id)
                )
                await db.commit()
                await message.reply(embed=info_embed("Welkom terug!", "Je bent niet meer AFK."), delete_after=5)
                return

            for user in message.mentions:
                cursor = await db.execute(
                    "SELECT reason, since FROM afk WHERE guild_id = ? AND user_id = ?",
                    (message.guild.id, user.id)
                )
                row = await cursor.fetchone()
                if row:
                    await message.reply(
                        embed=info_embed("AFK", f"**{user.display_name}** is AFK: {row[0]}"),
                        delete_after=5
                    )


async def setup(bot: commands.Bot):
    await bot.add_cog(AFK(bot))
