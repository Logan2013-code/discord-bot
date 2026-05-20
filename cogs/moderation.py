import discord
from discord import app_commands
from discord.ext import commands, tasks
from datetime import datetime, timedelta, timezone
from database.db import get_db
from utils.embed_builder import success_embed, error_embed, info_embed
from utils.permissions import is_mod, is_admin


class Moderation(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.check_temp_punishments.start()

    def cog_unload(self):
        self.check_temp_punishments.cancel()

    @tasks.loop(minutes=1)
    async def check_temp_punishments(self):
        now = datetime.now(timezone.utc).isoformat()
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT guild_id, user_id FROM temp_bans WHERE unban_at <= ?", (now,)
            )
            for guild_id, user_id in rows:
                guild = self.bot.get_guild(guild_id)
                if guild:
                    try:
                        await guild.unban(discord.Object(id=user_id), reason="Temp ban expired")
                    except discord.NotFound:
                        pass
            await db.execute("DELETE FROM temp_bans WHERE unban_at <= ?", (now,))

            rows = await db.execute_fetchall(
                "SELECT guild_id, user_id FROM temp_mutes WHERE unmute_at <= ?", (now,)
            )
            for guild_id, user_id in rows:
                guild = self.bot.get_guild(guild_id)
                if guild:
                    member = guild.get_member(user_id)
                    if member:
                        try:
                            await member.timeout(None, reason="Temp mute expired")
                        except discord.Forbidden:
                            pass
            await db.execute("DELETE FROM temp_mutes WHERE unmute_at <= ?", (now,))
            await db.commit()

    @check_temp_punishments.before_loop
    async def before_check(self):
        await self.bot.wait_until_ready()

    @app_commands.command(name="kick", description="Kick een member van de server")
    @app_commands.describe(member="De gebruiker om te kicken", reason="Reden voor de kick")
    @app_commands.default_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Geen reden"):
        if member.top_role >= interaction.user.top_role:
            return await interaction.response.send_message(embed=error_embed("Fout", "Je kunt deze gebruiker niet kicken."), ephemeral=True)
        await member.kick(reason=f"{interaction.user}: {reason}")
        await interaction.response.send_message(embed=success_embed("Gekickt", f"**{member}** is gekickt.\nReden: {reason}"))

    @app_commands.command(name="ban", description="Ban een member van de server")
    @app_commands.describe(member="De gebruiker om te bannen", reason="Reden voor de ban", duration="Duur (bijv. 1d, 2h, 30m)")
    @app_commands.default_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Geen reden", duration: str = None):
        if member.top_role >= interaction.user.top_role:
            return await interaction.response.send_message(embed=error_embed("Fout", "Je kunt deze gebruiker niet bannen."), ephemeral=True)

        if duration:
            seconds = self._parse_duration(duration)
            if not seconds:
                return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldige duur. Gebruik bijv. 1d, 2h, 30m"), ephemeral=True)
            unban_at = datetime.now(timezone.utc) + timedelta(seconds=seconds)
            async with await get_db() as db:
                await db.execute(
                    "INSERT OR REPLACE INTO temp_bans (guild_id, user_id, unban_at) VALUES (?, ?, ?)",
                    (interaction.guild.id, member.id, unban_at.isoformat())
                )
                await db.commit()

        await member.ban(reason=f"{interaction.user}: {reason}", delete_message_days=0)
        dur_text = f" voor {duration}" if duration else ""
        await interaction.response.send_message(embed=success_embed("Geband", f"**{member}** is geband{dur_text}.\nReden: {reason}"))

    @app_commands.command(name="unban", description="Unban een gebruiker")
    @app_commands.describe(user_id="Het ID van de gebruiker")
    @app_commands.default_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str):
        try:
            user = await self.bot.fetch_user(int(user_id))
            await interaction.guild.unban(user, reason=f"Unban door {interaction.user}")
            async with await get_db() as db:
                await db.execute("DELETE FROM temp_bans WHERE guild_id = ? AND user_id = ?", (interaction.guild.id, user.id))
                await db.commit()
            await interaction.response.send_message(embed=success_embed("Ungeband", f"**{user}** is ungeband."))
        except (ValueError, discord.NotFound):
            await interaction.response.send_message(embed=error_embed("Fout", "Gebruiker niet gevonden of niet geband."), ephemeral=True)

    @app_commands.command(name="mute", description="Mute een member (timeout)")
    @app_commands.describe(member="De gebruiker om te muten", duration="Duur (bijv. 1d, 2h, 30m)", reason="Reden")
    @app_commands.default_permissions(moderate_members=True)
    async def mute(self, interaction: discord.Interaction, member: discord.Member, duration: str = "1h", reason: str = "Geen reden"):
        seconds = self._parse_duration(duration)
        if not seconds:
            return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldige duur."), ephemeral=True)
        if seconds > 2419200:
            return await interaction.response.send_message(embed=error_embed("Fout", "Maximale mute duur is 28 dagen."), ephemeral=True)

        await member.timeout(timedelta(seconds=seconds), reason=f"{interaction.user}: {reason}")
        async with await get_db() as db:
            unmute_at = datetime.now(timezone.utc) + timedelta(seconds=seconds)
            await db.execute(
                "INSERT OR REPLACE INTO temp_mutes (guild_id, user_id, unmute_at) VALUES (?, ?, ?)",
                (interaction.guild.id, member.id, unmute_at.isoformat())
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Gemute", f"**{member}** is gemute voor {duration}.\nReden: {reason}"))

    @app_commands.command(name="unmute", description="Unmute een member")
    @app_commands.describe(member="De gebruiker om te unmuten")
    @app_commands.default_permissions(moderate_members=True)
    async def unmute(self, interaction: discord.Interaction, member: discord.Member):
        await member.timeout(None, reason=f"Unmute door {interaction.user}")
        async with await get_db() as db:
            await db.execute("DELETE FROM temp_mutes WHERE guild_id = ? AND user_id = ?", (interaction.guild.id, member.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Unmute", f"**{member}** is unmute."))

    @app_commands.command(name="warn", description="Geef een waarschuwing aan een member")
    @app_commands.describe(member="De gebruiker", reason="Reden voor de waarschuwing")
    @app_commands.default_permissions(manage_messages=True)
    async def warn(self, interaction: discord.Interaction, member: discord.Member, reason: str = "Geen reden"):
        async with await get_db() as db:
            await db.execute(
                "INSERT INTO warnings (guild_id, user_id, moderator_id, reason) VALUES (?, ?, ?, ?)",
                (interaction.guild.id, member.id, interaction.user.id, reason)
            )
            await db.commit()
            cursor = await db.execute(
                "SELECT COUNT(*) FROM warnings WHERE guild_id = ? AND user_id = ?",
                (interaction.guild.id, member.id)
            )
            row = await cursor.fetchone()
            count = row[0]

        embed = success_embed("Waarschuwing", f"**{member}** heeft een waarschuwing gekregen.")
        embed.add_field(name="Reden", value=reason, inline=False)
        embed.add_field(name="Totaal waarschuwingen", value=str(count))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="warnings", description="Bekijk waarschuwingen van een member")
    @app_commands.describe(member="De gebruiker")
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, moderator_id, reason, created_at FROM warnings WHERE guild_id = ? AND user_id = ? ORDER BY created_at DESC LIMIT 10",
                (interaction.guild.id, member.id)
            )
        if not rows:
            return await interaction.response.send_message(embed=info_embed("Waarschuwingen", f"**{member}** heeft geen waarschuwingen."))

        embed = info_embed("Waarschuwingen", f"Waarschuwingen van **{member}**")
        for warn_id, mod_id, reason, created_at in rows:
            embed.add_field(name=f"#{warn_id} — <@{mod_id}>", value=f"{reason}\n{created_at}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="clearwarns", description="Verwijder alle waarschuwingen van een member")
    @app_commands.describe(member="De gebruiker")
    @app_commands.default_permissions(manage_messages=True)
    async def clearwarns(self, interaction: discord.Interaction, member: discord.Member):
        async with await get_db() as db:
            await db.execute("DELETE FROM warnings WHERE guild_id = ? AND user_id = ?", (interaction.guild.id, member.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Gewist", f"Alle waarschuwingen van **{member}** zijn verwijderd."))

    @app_commands.command(name="delwarn", description="Verwijder een specifieke waarschuwing")
    @app_commands.describe(warn_id="Het ID van de waarschuwing")
    @app_commands.default_permissions(manage_messages=True)
    async def delwarn(self, interaction: discord.Interaction, warn_id: int):
        async with await get_db() as db:
            cursor = await db.execute("DELETE FROM warnings WHERE id = ? AND guild_id = ?", (warn_id, interaction.guild.id))
            await db.commit()
            if cursor.rowcount == 0:
                return await interaction.response.send_message(embed=error_embed("Fout", "Waarschuwing niet gevonden."), ephemeral=True)
        await interaction.response.send_message(embed=success_embed("Verwijderd", f"Waarschuwing #{warn_id} is verwijderd."))

    @app_commands.command(name="clear", description="Verwijder berichten in een kanaal")
    @app_commands.describe(amount="Aantal berichten (1-100)", member="Alleen berichten van deze gebruiker")
    @app_commands.default_permissions(manage_messages=True)
    async def clear(self, interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100], member: discord.Member = None):
        await interaction.response.defer(ephemeral=True)
        if member:
            deleted = await interaction.channel.purge(limit=amount, check=lambda m: m.author == member)
        else:
            deleted = await interaction.channel.purge(limit=amount)
        await interaction.followup.send(embed=success_embed("Opgeschoond", f"{len(deleted)} berichten verwijderd."), ephemeral=True)

    @app_commands.command(name="slowmode", description="Stel slowmode in voor een kanaal")
    @app_commands.describe(seconds="Slowmode in seconden (0 = uit)")
    @app_commands.default_permissions(manage_channels=True)
    async def slowmode(self, interaction: discord.Interaction, seconds: app_commands.Range[int, 0, 21600]):
        await interaction.channel.edit(slowmode_delay=seconds)
        if seconds == 0:
            await interaction.response.send_message(embed=success_embed("Slowmode", "Slowmode is uitgeschakeld."))
        else:
            await interaction.response.send_message(embed=success_embed("Slowmode", f"Slowmode ingesteld op {seconds} seconden."))

    @app_commands.command(name="lock", description="Vergrendel een kanaal")
    @app_commands.default_permissions(manage_channels=True)
    async def lock(self, interaction: discord.Interaction):
        await interaction.channel.set_permissions(interaction.guild.default_role, send_messages=False)
        await interaction.response.send_message(embed=success_embed("Vergrendeld", "Dit kanaal is vergrendeld."))

    @app_commands.command(name="unlock", description="Ontgrendel een kanaal")
    @app_commands.default_permissions(manage_channels=True)
    async def unlock(self, interaction: discord.Interaction):
        await interaction.channel.set_permissions(interaction.guild.default_role, send_messages=None)
        await interaction.response.send_message(embed=success_embed("Ontgrendeld", "Dit kanaal is ontgrendeld."))

    @app_commands.command(name="nuke", description="Verwijder en hermaak een kanaal (wist alle berichten)")
    @app_commands.default_permissions(administrator=True)
    async def nuke(self, interaction: discord.Interaction):
        confirm = NukeConfirm(interaction.user)
        await interaction.response.send_message("Weet je zeker dat je dit kanaal wilt nuken? Alle berichten worden gewist!", view=confirm, ephemeral=True)

    @app_commands.command(name="role", description="Geef of verwijder een rol van een member")
    @app_commands.describe(member="De gebruiker", role="De rol")
    @app_commands.default_permissions(manage_roles=True)
    async def role(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        if role >= interaction.user.top_role:
            return await interaction.response.send_message(embed=error_embed("Fout", "Die rol is hoger dan of gelijk aan jouw hoogste rol."), ephemeral=True)
        if role in member.roles:
            await member.remove_roles(role)
            await interaction.response.send_message(embed=success_embed("Rol verwijderd", f"{role.mention} is verwijderd van **{member}**."))
        else:
            await member.add_roles(role)
            await interaction.response.send_message(embed=success_embed("Rol gegeven", f"{role.mention} is gegeven aan **{member}**."))

    @app_commands.command(name="nick", description="Wijzig de nickname van een member")
    @app_commands.describe(member="De gebruiker", nickname="Nieuwe nickname (leeg = reset)")
    @app_commands.default_permissions(manage_nicknames=True)
    async def nick(self, interaction: discord.Interaction, member: discord.Member, nickname: str = None):
        await member.edit(nick=nickname)
        name = nickname or member.name
        await interaction.response.send_message(embed=success_embed("Nickname", f"Nickname van **{member}** gewijzigd naar **{name}**."))

    def _parse_duration(self, duration: str) -> int | None:
        units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
        try:
            unit = duration[-1].lower()
            if unit not in units:
                return None
            return int(duration[:-1]) * units[unit]
        except (ValueError, IndexError):
            return None


class NukeConfirm(discord.ui.View):
    def __init__(self, author: discord.Member):
        super().__init__(timeout=30)
        self.author = author

    @discord.ui.button(label="Ja, nuke dit kanaal", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.author:
            return
        channel = interaction.channel
        new_channel = await channel.clone(reason=f"Nuke door {self.author}")
        await new_channel.edit(position=channel.position)
        await channel.delete(reason=f"Nuke door {self.author}")
        await new_channel.send(embed=success_embed("Nuke", "Dit kanaal is genuked! \U0001f4a5"))

    @discord.ui.button(label="Annuleer", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user != self.author:
            return
        await interaction.response.edit_message(content="Geannuleerd.", view=None)


async def setup(bot: commands.Bot):
    await bot.add_cog(Moderation(bot))
