import discord
from discord import app_commands
from discord.ext import commands
import random
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed, info_embed
from config import EMOJIS


class Leveling(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._cooldowns: dict[tuple[int, int], float] = {}

    def _xp_for_level(self, level: int) -> int:
        return 5 * (level ** 2) + 50 * level + 100

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        import time
        key = (message.guild.id, message.author.id)
        now = time.time()
        if key in self._cooldowns and now - self._cooldowns[key] < 60:
            return
        self._cooldowns[key] = now

        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT level_enabled FROM guild_settings WHERE guild_id = ?", (message.guild.id,)
            )
            row = await cursor.fetchone()
            if row and row[0] == 0:
                return

            xp_gain = random.randint(15, 25)
            await db.execute("""
                INSERT INTO levels (guild_id, user_id, xp, messages)
                VALUES (?, ?, ?, 1)
                ON CONFLICT(guild_id, user_id) DO UPDATE SET
                    xp = xp + ?,
                    messages = messages + 1
            """, (message.guild.id, message.author.id, xp_gain, xp_gain))
            await db.commit()

            cursor = await db.execute(
                "SELECT xp, level FROM levels WHERE guild_id = ? AND user_id = ?",
                (message.guild.id, message.author.id)
            )
            row = await cursor.fetchone()
            if not row:
                return

            xp, level = row
            needed = self._xp_for_level(level)

            if xp >= needed:
                new_level = level + 1
                await db.execute(
                    "UPDATE levels SET level = ?, xp = xp - ? WHERE guild_id = ? AND user_id = ?",
                    (new_level, needed, message.guild.id, message.author.id)
                )
                await db.commit()

                cursor = await db.execute(
                    "SELECT role_id FROM level_roles WHERE guild_id = ? AND level = ?",
                    (message.guild.id, new_level)
                )
                role_row = await cursor.fetchone()
                if role_row:
                    role = message.guild.get_role(role_row[0])
                    if role:
                        try:
                            await message.author.add_roles(role)
                        except discord.Forbidden:
                            pass

                cursor = await db.execute(
                    "SELECT level_channel FROM guild_settings WHERE guild_id = ?", (message.guild.id,)
                )
                settings = await cursor.fetchone()
                channel = None
                if settings and settings[0]:
                    channel = message.guild.get_channel(settings[0])
                channel = channel or message.channel

                embed = primary_embed(
                    f"{EMOJIS['level_up']} Level Up!",
                    f"{message.author.mention} is nu **level {new_level}**!"
                )
                await channel.send(embed=embed)

    @app_commands.command(name="rank", description="Bekijk je rank/level")
    @app_commands.describe(member="De gebruiker")
    async def rank(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT xp, level, messages FROM levels WHERE guild_id = ? AND user_id = ?",
                (interaction.guild.id, member.id)
            )
            row = await cursor.fetchone()
            if not row:
                return await interaction.response.send_message(
                    embed=info_embed("Rank", f"**{member}** heeft nog geen berichten gestuurd."), ephemeral=True
                )

            xp, level, messages = row
            needed = self._xp_for_level(level)
            progress = int((xp / needed) * 20)
            bar = "█" * progress + "░" * (20 - progress)

            cursor = await db.execute("""
                SELECT COUNT(*) + 1 FROM levels
                WHERE guild_id = ? AND (level > ? OR (level = ? AND xp > ?))
            """, (interaction.guild.id, level, level, xp))
            rank_row = await cursor.fetchone()
            rank = rank_row[0]

        embed = primary_embed(f"Rank — {member.display_name}")
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Rank", value=f"#{rank}")
        embed.add_field(name="Level", value=str(level))
        embed.add_field(name="XP", value=f"{xp}/{needed}")
        embed.add_field(name="Berichten", value=str(messages))
        embed.add_field(name="Voortgang", value=f"`{bar}` {xp}/{needed}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="leaderboard", description="Bekijk de level leaderboard")
    async def leaderboard(self, interaction: discord.Interaction):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT user_id, level, xp, messages FROM levels WHERE guild_id = ? ORDER BY level DESC, xp DESC LIMIT 10",
                (interaction.guild.id,)
            )
        if not rows:
            return await interaction.response.send_message(embed=info_embed("Leaderboard", "Nog geen data!"), ephemeral=True)

        medals = ["🥇", "🥈", "🥉"]
        desc = []
        for i, (user_id, level, xp, messages) in enumerate(rows):
            prefix = medals[i] if i < 3 else f"**{i+1}.**"
            desc.append(f"{prefix} <@{user_id}> — Level **{level}** ({xp} XP, {messages} berichten)")

        embed = primary_embed("\U0001f3c6 Leaderboard", "\n".join(desc))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="setlevelchannel", description="Stel het kanaal in voor level-up berichten")
    @app_commands.describe(channel="Het kanaal (leeg = huidig kanaal)")
    @app_commands.default_permissions(administrator=True)
    async def setlevelchannel(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            channel_id = channel.id if channel else None
            await db.execute("UPDATE guild_settings SET level_channel = ? WHERE guild_id = ?", (channel_id, interaction.guild.id))
            await db.commit()
        text = channel.mention if channel else "het kanaal waar het bericht is"
        await interaction.response.send_message(embed=success_embed("Level kanaal", f"Ingesteld op {text}"))

    @app_commands.command(name="togglelevels", description="Schakel het levelsysteem aan/uit")
    @app_commands.default_permissions(administrator=True)
    async def togglelevels(self, interaction: discord.Interaction):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            cursor = await db.execute("SELECT level_enabled FROM guild_settings WHERE guild_id = ?", (interaction.guild.id,))
            row = await cursor.fetchone()
            new_val = 0 if (row and row[0]) else 1
            await db.execute("UPDATE guild_settings SET level_enabled = ? WHERE guild_id = ?", (new_val, interaction.guild.id))
            await db.commit()
        status = "ingeschakeld" if new_val else "uitgeschakeld"
        await interaction.response.send_message(embed=success_embed("Levels", f"Levelsysteem is nu **{status}**."))

    @app_commands.command(name="addlevelrole", description="Voeg een rol toe die bij een bepaald level wordt gegeven")
    @app_commands.describe(level="Het level", role="De rol")
    @app_commands.default_permissions(administrator=True)
    async def addlevelrole(self, interaction: discord.Interaction, level: int, role: discord.Role):
        async with await get_db() as db:
            await db.execute(
                "INSERT OR REPLACE INTO level_roles (guild_id, level, role_id) VALUES (?, ?, ?)",
                (interaction.guild.id, level, role.id)
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Level rol", f"{role.mention} wordt nu gegeven bij level **{level}**."))

    @app_commands.command(name="removelevelrole", description="Verwijder een level-rol")
    @app_commands.describe(level="Het level")
    @app_commands.default_permissions(administrator=True)
    async def removelevelrole(self, interaction: discord.Interaction, level: int):
        async with await get_db() as db:
            await db.execute("DELETE FROM level_roles WHERE guild_id = ? AND level = ?", (interaction.guild.id, level))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Level rol", f"Level-rol voor level **{level}** verwijderd."))

    @app_commands.command(name="setxp", description="Stel de XP van een gebruiker in")
    @app_commands.describe(member="De gebruiker", xp="Nieuw XP bedrag")
    @app_commands.default_permissions(administrator=True)
    async def setxp(self, interaction: discord.Interaction, member: discord.Member, xp: int):
        async with await get_db() as db:
            await db.execute("""
                INSERT INTO levels (guild_id, user_id, xp) VALUES (?, ?, ?)
                ON CONFLICT(guild_id, user_id) DO UPDATE SET xp = ?
            """, (interaction.guild.id, member.id, xp, xp))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("XP", f"XP van **{member}** ingesteld op **{xp}**."))

    @app_commands.command(name="setlevel", description="Stel het level van een gebruiker in")
    @app_commands.describe(member="De gebruiker", level="Nieuw level")
    @app_commands.default_permissions(administrator=True)
    async def setlevel(self, interaction: discord.Interaction, member: discord.Member, level: int):
        async with await get_db() as db:
            await db.execute("""
                INSERT INTO levels (guild_id, user_id, level) VALUES (?, ?, ?)
                ON CONFLICT(guild_id, user_id) DO UPDATE SET level = ?
            """, (interaction.guild.id, member.id, level, level))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Level", f"Level van **{member}** ingesteld op **{level}**."))


async def setup(bot: commands.Bot):
    await bot.add_cog(Leveling(bot))
