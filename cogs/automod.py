import discord
from discord import app_commands
from discord.ext import commands
from collections import defaultdict
import time
import re
from database.db import get_db
from utils.embed_builder import success_embed, error_embed


class AutoMod(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._spam_tracker: dict[int, list[float]] = defaultdict(list)

    async def _get_settings(self, guild_id: int):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT automod_enabled, automod_antispam, automod_antilink FROM guild_settings WHERE guild_id = ?",
                (guild_id,)
            )
            return await cursor.fetchone()

    async def _get_badwords(self, guild_id: int) -> list[str]:
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT word FROM automod_badwords WHERE guild_id = ?", (guild_id,)
            )
            return [r[0] for r in rows]

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if message.author.guild_permissions.manage_messages:
            return

        settings = await self._get_settings(message.guild.id)
        if not settings or not settings[0]:
            return

        if settings[1]:
            key = message.author.id
            now = time.time()
            self._spam_tracker[key] = [t for t in self._spam_tracker[key] if now - t < 5]
            self._spam_tracker[key].append(now)
            if len(self._spam_tracker[key]) >= 5:
                self._spam_tracker[key] = []
                try:
                    await message.author.timeout(discord.utils.utcnow() + __import__("datetime").timedelta(minutes=5),
                                                  reason="AutoMod: Spam detectie")
                    await message.channel.send(
                        embed=error_embed("AutoMod", f"{message.author.mention} is gemute voor spam."),
                        delete_after=10
                    )
                except discord.Forbidden:
                    pass
                return

        if settings[2]:
            url_pattern = re.compile(r'https?://\S+|discord\.gg/\S+|www\.\S+')
            if url_pattern.search(message.content):
                try:
                    await message.delete()
                    await message.channel.send(
                        embed=error_embed("AutoMod", f"{message.author.mention}, links zijn niet toegestaan!"),
                        delete_after=5
                    )
                except discord.Forbidden:
                    pass
                return

        badwords = await self._get_badwords(message.guild.id)
        if badwords:
            content_lower = message.content.lower()
            for word in badwords:
                if word.lower() in content_lower:
                    try:
                        await message.delete()
                        await message.channel.send(
                            embed=error_embed("AutoMod", f"{message.author.mention}, dat woord is niet toegestaan!"),
                            delete_after=5
                        )
                    except discord.Forbidden:
                        pass
                    return

    @app_commands.command(name="automod", description="Schakel automod aan/uit")
    @app_commands.default_permissions(administrator=True)
    async def automod_toggle(self, interaction: discord.Interaction):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            cursor = await db.execute("SELECT automod_enabled FROM guild_settings WHERE guild_id = ?", (interaction.guild.id,))
            row = await cursor.fetchone()
            new_val = 0 if (row and row[0]) else 1
            await db.execute("UPDATE guild_settings SET automod_enabled = ? WHERE guild_id = ?", (new_val, interaction.guild.id))
            await db.commit()
        status = "ingeschakeld" if new_val else "uitgeschakeld"
        await interaction.response.send_message(embed=success_embed("AutoMod", f"AutoMod is nu **{status}**."))

    @app_commands.command(name="antispam", description="Schakel anti-spam aan/uit")
    @app_commands.default_permissions(administrator=True)
    async def antispam(self, interaction: discord.Interaction):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            cursor = await db.execute("SELECT automod_antispam FROM guild_settings WHERE guild_id = ?", (interaction.guild.id,))
            row = await cursor.fetchone()
            new_val = 0 if (row and row[0]) else 1
            await db.execute("UPDATE guild_settings SET automod_antispam = ? WHERE guild_id = ?", (new_val, interaction.guild.id))
            await db.commit()
        status = "ingeschakeld" if new_val else "uitgeschakeld"
        await interaction.response.send_message(embed=success_embed("Anti-Spam", f"Anti-spam is nu **{status}**."))

    @app_commands.command(name="antilink", description="Schakel anti-link aan/uit")
    @app_commands.default_permissions(administrator=True)
    async def antilink(self, interaction: discord.Interaction):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            cursor = await db.execute("SELECT automod_antilink FROM guild_settings WHERE guild_id = ?", (interaction.guild.id,))
            row = await cursor.fetchone()
            new_val = 0 if (row and row[0]) else 1
            await db.execute("UPDATE guild_settings SET automod_antilink = ? WHERE guild_id = ?", (new_val, interaction.guild.id))
            await db.commit()
        status = "ingeschakeld" if new_val else "uitgeschakeld"
        await interaction.response.send_message(embed=success_embed("Anti-Link", f"Anti-link is nu **{status}**."))

    @app_commands.command(name="addbadword", description="Voeg een verboden woord toe")
    @app_commands.describe(word="Het woord")
    @app_commands.default_permissions(administrator=True)
    async def addbadword(self, interaction: discord.Interaction, word: str):
        async with await get_db() as db:
            await db.execute(
                "INSERT OR IGNORE INTO automod_badwords (guild_id, word) VALUES (?, ?)",
                (interaction.guild.id, word.lower())
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Badword", f"**{word}** toegevoegd aan de filter."), ephemeral=True)

    @app_commands.command(name="removebadword", description="Verwijder een verboden woord")
    @app_commands.describe(word="Het woord")
    @app_commands.default_permissions(administrator=True)
    async def removebadword(self, interaction: discord.Interaction, word: str):
        async with await get_db() as db:
            await db.execute(
                "DELETE FROM automod_badwords WHERE guild_id = ? AND word = ?",
                (interaction.guild.id, word.lower())
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Badword", f"**{word}** verwijderd uit de filter."), ephemeral=True)

    @app_commands.command(name="badwords", description="Bekijk alle verboden woorden")
    @app_commands.default_permissions(administrator=True)
    async def badwords(self, interaction: discord.Interaction):
        words = await self._get_badwords(interaction.guild.id)
        if not words:
            return await interaction.response.send_message(embed=success_embed("Badwords", "Geen verboden woorden ingesteld."), ephemeral=True)
        await interaction.response.send_message(
            embed=success_embed("Badwords", "||" + ", ".join(words) + "||"), ephemeral=True
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AutoMod(bot))
