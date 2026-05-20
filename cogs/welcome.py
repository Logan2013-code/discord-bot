import discord
from discord import app_commands
from discord.ext import commands
from database.db import get_db
from utils.embed_builder import success_embed, primary_embed, info_embed
from utils.permissions import is_admin


class Welcome(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _get_settings(self, guild_id: int):
        async with await get_db() as db:
            cursor = await db.execute("SELECT * FROM guild_settings WHERE guild_id = ?", (guild_id,))
            return await cursor.fetchone()

    async def _ensure_settings(self, guild_id: int):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (guild_id,))
            await db.commit()

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        settings = await self._get_settings(member.guild.id)
        if not settings:
            return
        channel_id = settings[1]
        if not channel_id:
            return
        channel = member.guild.get_channel(channel_id)
        if not channel:
            return

        message = (settings[13] or "Welkom {user} in {server}!").replace(
            "{user}", member.mention
        ).replace(
            "{server}", member.guild.name
        ).replace(
            "{count}", str(member.guild.member_count)
        )

        embed = primary_embed(f"Welkom in {member.guild.name}! \U0001f389", message)
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"Lid #{member.guild.member_count}")
        await channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        settings = await self._get_settings(member.guild.id)
        if not settings:
            return
        channel_id = settings[2]
        if not channel_id:
            return
        channel = member.guild.get_channel(channel_id)
        if not channel:
            return

        message = (settings[14] or "{user} heeft de server verlaten.").replace(
            "{user}", str(member)
        ).replace(
            "{server}", member.guild.name
        )

        embed = discord.Embed(description=message, color=0xED4245)
        embed.set_thumbnail(url=member.display_avatar.url)
        await channel.send(embed=embed)

    @app_commands.command(name="setwelcome", description="Stel het welkomstkanaal in")
    @app_commands.describe(channel="Het kanaal voor welkomstberichten")
    @app_commands.default_permissions(administrator=True)
    async def setwelcome(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await self._ensure_settings(interaction.guild.id)
        async with await get_db() as db:
            await db.execute("UPDATE guild_settings SET welcome_channel = ? WHERE guild_id = ?", (channel.id, interaction.guild.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Welkomstkanaal", f"Ingesteld op {channel.mention}"))

    @app_commands.command(name="setleave", description="Stel het vertrekkanaal in")
    @app_commands.describe(channel="Het kanaal voor vertrekberichten")
    @app_commands.default_permissions(administrator=True)
    async def setleave(self, interaction: discord.Interaction, channel: discord.TextChannel):
        await self._ensure_settings(interaction.guild.id)
        async with await get_db() as db:
            await db.execute("UPDATE guild_settings SET leave_channel = ? WHERE guild_id = ?", (channel.id, interaction.guild.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Vertrekkanaal", f"Ingesteld op {channel.mention}"))

    @app_commands.command(name="setwelcomemsg", description="Stel het welkomstbericht in")
    @app_commands.describe(message="Het bericht ({user}, {server}, {count} worden vervangen)")
    @app_commands.default_permissions(administrator=True)
    async def setwelcomemsg(self, interaction: discord.Interaction, message: str):
        await self._ensure_settings(interaction.guild.id)
        async with await get_db() as db:
            await db.execute("UPDATE guild_settings SET welcome_message = ? WHERE guild_id = ?", (message, interaction.guild.id))
            await db.commit()
        preview = message.replace("{user}", interaction.user.mention).replace("{server}", interaction.guild.name).replace("{count}", str(interaction.guild.member_count))
        embed = success_embed("Welkomstbericht", "Bericht ingesteld!")
        embed.add_field(name="Preview", value=preview, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="setleavemsg", description="Stel het vertrekbericht in")
    @app_commands.describe(message="Het bericht ({user}, {server} worden vervangen)")
    @app_commands.default_permissions(administrator=True)
    async def setleavemsg(self, interaction: discord.Interaction, message: str):
        await self._ensure_settings(interaction.guild.id)
        async with await get_db() as db:
            await db.execute("UPDATE guild_settings SET leave_message = ? WHERE guild_id = ?", (message, interaction.guild.id))
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Vertrekbericht", f"Ingesteld op: {message}"))

    @app_commands.command(name="testwelcome", description="Test het welkomstbericht")
    @app_commands.default_permissions(administrator=True)
    async def testwelcome(self, interaction: discord.Interaction):
        await self.on_member_join(interaction.user)
        await interaction.response.send_message(embed=info_embed("Test", "Welkomstbericht verzonden!"), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Welcome(bot))
