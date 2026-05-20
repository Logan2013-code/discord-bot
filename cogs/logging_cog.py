import discord
from discord.ext import commands
from discord import app_commands
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed
from datetime import datetime, timezone


class Logging(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _get_log_channel(self, guild: discord.Guild) -> discord.TextChannel | None:
        async with await get_db() as db:
            cursor = await db.execute("SELECT log_channel FROM guild_settings WHERE guild_id = ?", (guild.id,))
            row = await cursor.fetchone()
            if row and row[0]:
                return guild.get_channel(row[0])
        return None

    @app_commands.command(name="setlogchannel", description="Stel het log kanaal in")
    @app_commands.describe(channel="Het kanaal voor logs")
    @app_commands.default_permissions(administrator=True)
    async def setlogchannel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            await db.execute("UPDATE guild_settings SET log_channel = ? WHERE guild_id = ?", (channel.id, interaction.guild.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Log kanaal", f"Ingesteld op {channel.mention}"))

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        channel = await self._get_log_channel(message.guild)
        if not channel:
            return
        embed = discord.Embed(title="\U0001f5d1️ Bericht Verwijderd", color=0xED4245, timestamp=datetime.now(timezone.utc))
        embed.add_field(name="Auteur", value=message.author.mention)
        embed.add_field(name="Kanaal", value=message.channel.mention)
        content = message.content[:1000] if message.content else "*Geen tekst*"
        embed.add_field(name="Inhoud", value=content, inline=False)
        embed.set_footer(text=f"Bericht ID: {message.id}")
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot or not before.guild or before.content == after.content:
            return
        channel = await self._get_log_channel(before.guild)
        if not channel:
            return
        embed = discord.Embed(title="✏️ Bericht Bewerkt", color=0xFEE75C, timestamp=datetime.now(timezone.utc))
        embed.add_field(name="Auteur", value=before.author.mention)
        embed.add_field(name="Kanaal", value=before.channel.mention)
        embed.add_field(name="Voor", value=before.content[:500] or "*Leeg*", inline=False)
        embed.add_field(name="Na", value=after.content[:500] or "*Leeg*", inline=False)
        embed.set_footer(text=f"Bericht ID: {before.id}")
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        channel = await self._get_log_channel(member.guild)
        if not channel:
            return
        embed = discord.Embed(title="\U0001f4e5 Lid Gejoind", color=0x57F287, timestamp=datetime.now(timezone.utc))
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Gebruiker", value=f"{member.mention} ({member})")
        embed.add_field(name="Account aangemaakt", value=discord.utils.format_dt(member.created_at, "R"))
        embed.set_footer(text=f"ID: {member.id} | Totaal leden: {member.guild.member_count}")
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        channel = await self._get_log_channel(member.guild)
        if not channel:
            return
        roles = [r.mention for r in member.roles[1:]]
        embed = discord.Embed(title="\U0001f4e4 Lid Vertrokken", color=0xED4245, timestamp=datetime.now(timezone.utc))
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Gebruiker", value=f"{member.mention} ({member})")
        embed.add_field(name="Rollen", value=", ".join(roles[:10]) or "Geen", inline=False)
        embed.set_footer(text=f"ID: {member.id}")
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        channel = await self._get_log_channel(before.guild)
        if not channel:
            return

        if before.roles != after.roles:
            added = set(after.roles) - set(before.roles)
            removed = set(before.roles) - set(after.roles)
            if added or removed:
                embed = discord.Embed(title="🔄 Rollen Gewijzigd", color=0x5865F2, timestamp=datetime.now(timezone.utc))
                embed.add_field(name="Gebruiker", value=after.mention)
                if added:
                    embed.add_field(name="Toegevoegd", value=", ".join(r.mention for r in added))
                if removed:
                    embed.add_field(name="Verwijderd", value=", ".join(r.mention for r in removed))
                await channel.send(embed=embed)

        if before.nick != after.nick:
            embed = discord.Embed(title="✏️ Nickname Gewijzigd", color=0xFEE75C, timestamp=datetime.now(timezone.utc))
            embed.add_field(name="Gebruiker", value=after.mention)
            embed.add_field(name="Voor", value=before.nick or before.name)
            embed.add_field(name="Na", value=after.nick or after.name)
            await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel):
        log = await self._get_log_channel(channel.guild)
        if not log:
            return
        embed = discord.Embed(title="➕ Kanaal Aangemaakt", color=0x57F287, timestamp=datetime.now(timezone.utc))
        embed.add_field(name="Kanaal", value=f"{channel.mention} ({channel.name})")
        embed.add_field(name="Type", value=str(channel.type))
        await log.send(embed=embed)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        log = await self._get_log_channel(channel.guild)
        if not log:
            return
        embed = discord.Embed(title="➖ Kanaal Verwijderd", color=0xED4245, timestamp=datetime.now(timezone.utc))
        embed.add_field(name="Kanaal", value=channel.name)
        embed.add_field(name="Type", value=str(channel.type))
        await log.send(embed=embed)

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        channel = await self._get_log_channel(member.guild)
        if not channel:
            return

        if before.channel != after.channel:
            if before.channel is None:
                embed = discord.Embed(title="\U0001f50a Voice Join", color=0x57F287, timestamp=datetime.now(timezone.utc))
                embed.add_field(name="Gebruiker", value=member.mention)
                embed.add_field(name="Kanaal", value=after.channel.mention)
            elif after.channel is None:
                embed = discord.Embed(title="\U0001f507 Voice Leave", color=0xED4245, timestamp=datetime.now(timezone.utc))
                embed.add_field(name="Gebruiker", value=member.mention)
                embed.add_field(name="Kanaal", value=before.channel.mention)
            else:
                embed = discord.Embed(title="🔀 Voice Switch", color=0xFEE75C, timestamp=datetime.now(timezone.utc))
                embed.add_field(name="Gebruiker", value=member.mention)
                embed.add_field(name="Van", value=before.channel.mention)
                embed.add_field(name="Naar", value=after.channel.mention)
            await channel.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Logging(bot))
