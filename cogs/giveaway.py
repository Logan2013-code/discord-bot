import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta, timezone
import random
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed, error_embed


class Giveaway(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.check_giveaways.start()

    def cog_unload(self):
        self.check_giveaways.cancel()

    @tasks.loop(seconds=30)
    async def check_giveaways(self):
        now = datetime.now(timezone.utc).isoformat()
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, guild_id, channel_id, message_id, prize, winners, host_id FROM giveaways WHERE ended = 0 AND ends_at <= ?",
                (now,)
            )
            for giveaway_id, guild_id, channel_id, message_id, prize, winner_count, host_id in rows:
                guild = self.bot.get_guild(guild_id)
                if not guild:
                    continue
                channel = guild.get_channel(channel_id)
                if not channel:
                    continue
                try:
                    message = await channel.fetch_message(message_id)
                except discord.NotFound:
                    continue

                reaction = discord.utils.get(message.reactions, emoji="\U0001f389")
                if not reaction:
                    continue

                users = [u async for u in reaction.users() if not u.bot and u.id != host_id]
                if not users:
                    embed = discord.Embed(title="\U0001f389 Giveaway Afgelopen", description=f"Prijs: **{prize}**\nGeen deelnemers!", color=0xED4245)
                    await message.edit(embed=embed, view=None)
                else:
                    winners = random.sample(users, min(winner_count, len(users)))
                    winner_text = ", ".join(w.mention for w in winners)
                    embed = discord.Embed(
                        title="\U0001f389 Giveaway Afgelopen!",
                        description=f"Prijs: **{prize}**\nWinnaar(s): {winner_text}",
                        color=0x57F287
                    )
                    await message.edit(embed=embed, view=None)
                    await channel.send(f"\U0001f389 Gefeliciteerd {winner_text}! Je hebt **{prize}** gewonnen!")

                await db.execute("UPDATE giveaways SET ended = 1 WHERE id = ?", (giveaway_id,))
            await db.commit()

    @check_giveaways.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="giveaway", description="Start een giveaway")
    @app_commands.describe(prize="De prijs", duration="Duur (bijv. 1d, 2h, 30m)", winners="Aantal winnaars")
    @app_commands.default_permissions(manage_guild=True)
    async def giveaway_start(self, interaction: discord.Interaction, prize: str, duration: str, winners: int = 1):
        units = {"s": 1, "m": 60, "h": 3600, "d": 86400}
        try:
            unit = duration[-1].lower()
            seconds = int(duration[:-1]) * units[unit]
        except (ValueError, KeyError, IndexError):
            return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldige duur."), ephemeral=True)

        ends_at = datetime.now(timezone.utc) + timedelta(seconds=seconds)
        embed = discord.Embed(
            title="\U0001f389 GIVEAWAY!",
            description=f"Prijs: **{prize}**\nHost: {interaction.user.mention}\nWinnaars: **{winners}**\nEindigt: {discord.utils.format_dt(ends_at, 'R')}",
            color=0xFEE75C,
            timestamp=ends_at
        )
        embed.set_footer(text="Reageer met \U0001f389 om mee te doen!")

        await interaction.response.send_message("\U0001f389 Giveaway gestart!", ephemeral=True)
        msg = await interaction.channel.send(embed=embed)
        await msg.add_reaction("\U0001f389")

        async with await get_db() as db:
            await db.execute(
                "INSERT INTO giveaways (guild_id, channel_id, message_id, prize, winners, host_id, ends_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (interaction.guild.id, interaction.channel.id, msg.id, prize, winners, interaction.user.id, ends_at.isoformat())
            )
            await db.commit()

    @app_commands.command(name="greroll", description="Herrol een giveaway")
    @app_commands.describe(message_id="Het bericht ID van de giveaway")
    @app_commands.default_permissions(manage_guild=True)
    async def giveaway_reroll(self, interaction: discord.Interaction, message_id: str):
        try:
            msg = await interaction.channel.fetch_message(int(message_id))
        except (ValueError, discord.NotFound):
            return await interaction.response.send_message(embed=error_embed("Fout", "Bericht niet gevonden."), ephemeral=True)

        reaction = discord.utils.get(msg.reactions, emoji="\U0001f389")
        if not reaction:
            return await interaction.response.send_message(embed=error_embed("Fout", "Geen reacties gevonden."), ephemeral=True)

        users = [u async for u in reaction.users() if not u.bot]
        if not users:
            return await interaction.response.send_message(embed=error_embed("Fout", "Geen deelnemers."), ephemeral=True)

        winner = random.choice(users)
        await interaction.response.send_message(f"\U0001f389 Nieuwe winnaar: {winner.mention}! Gefeliciteerd!")


async def setup(bot: commands.Bot):
    await bot.add_cog(Giveaway(bot))
