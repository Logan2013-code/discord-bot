import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta, timezone
from database.db import get_db
from utils.embed_builder import success_embed, error_embed, primary_embed


class Reminders(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.check_reminders.start()

    def cog_unload(self):
        self.check_reminders.cancel()

    @tasks.loop(seconds=15)
    async def check_reminders(self):
        now = datetime.now(timezone.utc).isoformat()
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, user_id, channel_id, message FROM reminders WHERE remind_at <= ?", (now,)
            )
            for reminder_id, user_id, channel_id, message in rows:
                channel = self.bot.get_channel(channel_id)
                if channel:
                    embed = primary_embed("⏰ Herinnering!", message)
                    try:
                        await channel.send(f"<@{user_id}>", embed=embed)
                    except discord.Forbidden:
                        pass
                await db.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
            await db.commit()

    @check_reminders.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="remind", description="Stel een herinnering in")
    @app_commands.describe(time="Tijd (bijv. 1h, 30m, 2d)", message="Het bericht")
    async def remind(self, interaction: discord.Interaction, time: str, message: str):
        units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
        try:
            unit = time[-1].lower()
            if unit not in units:
                raise ValueError
            seconds = int(time[:-1]) * units[unit]
        except (ValueError, IndexError):
            return await interaction.response.send_message(
                embed=error_embed("Fout", "Ongeldige tijd. Gebruik bijv. 30m, 1h, 2d"), ephemeral=True
            )

        remind_at = datetime.now(timezone.utc) + timedelta(seconds=seconds)
        async with await get_db() as db:
            await db.execute(
                "INSERT INTO reminders (user_id, channel_id, message, remind_at) VALUES (?, ?, ?, ?)",
                (interaction.user.id, interaction.channel.id, message, remind_at.isoformat())
            )
            await db.commit()

        await interaction.response.send_message(
            embed=success_embed("Herinnering", f"Ik herinner je {discord.utils.format_dt(remind_at, 'R')}!\n**{message}**")
        )

    @app_commands.command(name="reminders", description="Bekijk je herinneringen")
    async def reminders_list(self, interaction: discord.Interaction):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, message, remind_at FROM reminders WHERE user_id = ? ORDER BY remind_at LIMIT 10",
                (interaction.user.id,)
            )
        if not rows:
            return await interaction.response.send_message(
                embed=primary_embed("Herinneringen", "Je hebt geen herinneringen."), ephemeral=True
            )

        desc = []
        for rid, msg, remind_at in rows:
            dt = datetime.fromisoformat(remind_at).replace(tzinfo=timezone.utc)
            desc.append(f"`#{rid}` {discord.utils.format_dt(dt, 'R')} — {msg[:50]}")

        embed = primary_embed("⏰ Jouw Herinneringen", "\n".join(desc))
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="cancelreminder", description="Annuleer een herinnering")
    @app_commands.describe(reminder_id="Het ID van de herinnering")
    async def cancelreminder(self, interaction: discord.Interaction, reminder_id: int):
        async with await get_db() as db:
            cursor = await db.execute(
                "DELETE FROM reminders WHERE id = ? AND user_id = ?",
                (reminder_id, interaction.user.id)
            )
            await db.commit()
            if cursor.rowcount == 0:
                return await interaction.response.send_message(
                    embed=error_embed("Fout", "Herinnering niet gevonden."), ephemeral=True
                )
        await interaction.response.send_message(embed=success_embed("Geannuleerd", f"Herinnering #{reminder_id} geannuleerd."))


async def setup(bot: commands.Bot):
    await bot.add_cog(Reminders(bot))
