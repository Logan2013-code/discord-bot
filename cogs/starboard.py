import discord
from discord.ext import commands
from discord import app_commands
from database.db import get_db
from utils.embed_builder import success_embed


class Starboard(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="setstarboard", description="Stel het starboard kanaal in")
    @app_commands.describe(channel="Het kanaal", threshold="Minimum sterren (standaard 3)")
    @app_commands.default_permissions(administrator=True)
    async def setstarboard(self, interaction: discord.Interaction, channel: discord.TextChannel, threshold: int = 3):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            await db.execute(
                "UPDATE guild_settings SET starboard_channel = ?, starboard_threshold = ? WHERE guild_id = ?",
                (channel.id, threshold, interaction.guild.id)
            )
            await db.commit()
        await interaction.response.send_message(
            embed=success_embed("Starboard", f"Ingesteld op {channel.mention} (drempel: {threshold} ⭐)")
        )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if str(payload.emoji) != "⭐":
            return

        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT starboard_channel, starboard_threshold FROM guild_settings WHERE guild_id = ?",
                (payload.guild_id,)
            )
            row = await cursor.fetchone()
            if not row or not row[0]:
                return
            starboard_channel_id, threshold = row

        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        channel = guild.get_channel(payload.channel_id)
        starboard_channel = guild.get_channel(starboard_channel_id)
        if not channel or not starboard_channel:
            return
        if channel.id == starboard_channel_id:
            return

        try:
            message = await channel.fetch_message(payload.message_id)
        except discord.NotFound:
            return

        star_reaction = discord.utils.get(message.reactions, emoji="⭐")
        star_count = star_reaction.count if star_reaction else 0

        if star_count < threshold:
            return

        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT starboard_message_id FROM starboard WHERE guild_id = ? AND message_id = ?",
                (guild.id, message.id)
            )
            existing = await cursor.fetchone()

            embed = discord.Embed(description=message.content[:2000] if message.content else "", color=0xFFD700)
            embed.set_author(name=message.author.display_name, icon_url=message.author.display_avatar.url)
            embed.add_field(name="Bron", value=f"[Spring naar bericht]({message.jump_url})")
            embed.set_footer(text=f"⭐ {star_count} | #{channel.name}")

            if message.attachments:
                embed.set_image(url=message.attachments[0].url)

            if existing and existing[0]:
                try:
                    sb_msg = await starboard_channel.fetch_message(existing[0])
                    await sb_msg.edit(content=f"⭐ **{star_count}** | {channel.mention}", embed=embed)
                except discord.NotFound:
                    pass
            else:
                sb_msg = await starboard_channel.send(content=f"⭐ **{star_count}** | {channel.mention}", embed=embed)
                await db.execute(
                    "INSERT OR REPLACE INTO starboard (guild_id, message_id, starboard_message_id, star_count) VALUES (?, ?, ?, ?)",
                    (guild.id, message.id, sb_msg.id, star_count)
                )
                await db.commit()


async def setup(bot: commands.Bot):
    await bot.add_cog(Starboard(bot))
