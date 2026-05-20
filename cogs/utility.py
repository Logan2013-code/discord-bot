import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timezone
import time
from utils.embed_builder import primary_embed, info_embed


class Utility(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.start_time = datetime.now(timezone.utc)

    @app_commands.command(name="userinfo", description="Bekijk informatie over een gebruiker")
    @app_commands.describe(member="De gebruiker")
    async def userinfo(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        roles = [r.mention for r in member.roles[1:]]
        embed = primary_embed(f"Gebruikersinfo — {member}")
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="ID", value=str(member.id))
        embed.add_field(name="Nickname", value=member.nick or "Geen")
        embed.add_field(name="Status", value=str(member.status).capitalize())
        embed.add_field(name="Account aangemaakt", value=discord.utils.format_dt(member.created_at, "R"))
        embed.add_field(name="Server gejoind", value=discord.utils.format_dt(member.joined_at, "R"))
        embed.add_field(name="Hoogste rol", value=member.top_role.mention)
        embed.add_field(name=f"Rollen ({len(roles)})", value=", ".join(roles[:10]) or "Geen", inline=False)
        if member.premium_since:
            embed.add_field(name="Boosting sinds", value=discord.utils.format_dt(member.premium_since, "R"))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="serverinfo", description="Bekijk server informatie")
    async def serverinfo(self, interaction: discord.Interaction):
        guild = interaction.guild
        embed = primary_embed(f"Serverinfo — {guild.name}")
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="ID", value=str(guild.id))
        embed.add_field(name="Eigenaar", value=guild.owner.mention if guild.owner else "Onbekend")
        embed.add_field(name="Aangemaakt", value=discord.utils.format_dt(guild.created_at, "R"))
        embed.add_field(name="Leden", value=str(guild.member_count))
        embed.add_field(name="Kanalen", value=f"{len(guild.text_channels)} tekst / {len(guild.voice_channels)} voice")
        embed.add_field(name="Rollen", value=str(len(guild.roles)))
        embed.add_field(name="Boosts", value=f"{guild.premium_subscription_count} (Level {guild.premium_tier})")
        embed.add_field(name="Emojis", value=f"{len(guild.emojis)}/{guild.emoji_limit}")
        embed.add_field(name="Verificatie", value=str(guild.verification_level).capitalize())
        if guild.banner:
            embed.set_image(url=guild.banner.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="avatar", description="Bekijk de avatar van een gebruiker")
    @app_commands.describe(member="De gebruiker")
    async def avatar(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        embed = primary_embed(f"Avatar — {member}")
        embed.set_image(url=member.display_avatar.url)
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="Open in browser", url=member.display_avatar.url))
        await interaction.response.send_message(embed=embed, view=view)

    @app_commands.command(name="banner", description="Bekijk de banner van een gebruiker")
    @app_commands.describe(member="De gebruiker")
    async def banner(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        user = await self.bot.fetch_user(member.id)
        if not user.banner:
            return await interaction.response.send_message(embed=info_embed("Banner", f"**{member}** heeft geen banner."), ephemeral=True)
        embed = primary_embed(f"Banner — {member}")
        embed.set_image(url=user.banner.url)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ping", description="Bekijk de latency van de bot")
    async def ping(self, interaction: discord.Interaction):
        start = time.perf_counter()
        await interaction.response.send_message("Pong! \U0001f3d3")
        end = time.perf_counter()
        api_latency = (end - start) * 1000
        embed = primary_embed("Pong! \U0001f3d3")
        embed.add_field(name="Websocket", value=f"{round(self.bot.latency * 1000)}ms")
        embed.add_field(name="API", value=f"{round(api_latency)}ms")
        await interaction.edit_original_response(content=None, embed=embed)

    @app_commands.command(name="uptime", description="Bekijk hoe lang de bot al draait")
    async def uptime(self, interaction: discord.Interaction):
        delta = datetime.now(timezone.utc) - self.start_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        days, hours = divmod(hours, 24)
        await interaction.response.send_message(
            embed=primary_embed("Uptime", f"**{days}d {hours}h {minutes}m {seconds}s**")
        )

    @app_commands.command(name="invite", description="Krijg de invite link van de bot")
    async def invite(self, interaction: discord.Interaction):
        perms = discord.Permissions(administrator=True)
        url = discord.utils.oauth_url(self.bot.user.id, permissions=perms)
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="Invite Bot", url=url))
        await interaction.response.send_message(embed=primary_embed("Invite", "Klik op de knop om de bot uit te nodigen!"), view=view)

    @app_commands.command(name="poll", description="Maak een poll")
    @app_commands.describe(
        question="De vraag",
        option1="Optie 1", option2="Optie 2", option3="Optie 3", option4="Optie 4", option5="Optie 5"
    )
    async def poll(self, interaction: discord.Interaction, question: str, option1: str, option2: str,
                   option3: str = None, option4: str = None, option5: str = None):
        options = [o for o in [option1, option2, option3, option4, option5] if o]
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣"]
        desc = "\n".join(f"{number_emojis[i]} {opt}" for i, opt in enumerate(options))
        embed = primary_embed(f"\U0001f4ca {question}", desc)
        embed.set_footer(text=f"Poll door {interaction.user}")
        await interaction.response.send_message(embed=embed)
        msg = await interaction.original_response()
        for i in range(len(options)):
            await msg.add_reaction(number_emojis[i])

    @app_commands.command(name="embed", description="Maak een custom embed")
    @app_commands.describe(title="Titel", description="Beschrijving", color="Hex kleur (bijv. ff0000)", image="Image URL", thumbnail="Thumbnail URL")
    async def embed_cmd(self, interaction: discord.Interaction, title: str, description: str = "",
                        color: str = "5865F2", image: str = None, thumbnail: str = None):
        try:
            c = int(color.replace("#", ""), 16)
        except ValueError:
            c = 0x5865F2
        embed = discord.Embed(title=title, description=description, color=c)
        if image:
            embed.set_image(url=image)
        if thumbnail:
            embed.set_thumbnail(url=thumbnail)
        embed.set_footer(text=f"Aangemaakt door {interaction.user}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="roleinfo", description="Bekijk informatie over een rol")
    @app_commands.describe(role="De rol")
    async def roleinfo(self, interaction: discord.Interaction, role: discord.Role):
        embed = primary_embed(f"Rolinfo — {role.name}")
        embed.colour = role.color
        embed.add_field(name="ID", value=str(role.id))
        embed.add_field(name="Kleur", value=str(role.color))
        embed.add_field(name="Leden", value=str(len(role.members)))
        embed.add_field(name="Mentionable", value="Ja" if role.mentionable else "Nee")
        embed.add_field(name="Hoisted", value="Ja" if role.hoist else "Nee")
        embed.add_field(name="Positie", value=str(role.position))
        embed.add_field(name="Aangemaakt", value=discord.utils.format_dt(role.created_at, "R"))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="channelinfo", description="Bekijk informatie over een kanaal")
    @app_commands.describe(channel="Het kanaal")
    async def channelinfo(self, interaction: discord.Interaction, channel: discord.TextChannel = None):
        channel = channel or interaction.channel
        embed = primary_embed(f"Kanaalinfo — #{channel.name}")
        embed.add_field(name="ID", value=str(channel.id))
        embed.add_field(name="Categorie", value=channel.category.name if channel.category else "Geen")
        embed.add_field(name="Topic", value=channel.topic or "Geen", inline=False)
        embed.add_field(name="Slowmode", value=f"{channel.slowmode_delay}s" if channel.slowmode_delay else "Uit")
        embed.add_field(name="NSFW", value="Ja" if channel.is_nsfw() else "Nee")
        embed.add_field(name="Aangemaakt", value=discord.utils.format_dt(channel.created_at, "R"))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="membercount", description="Bekijk het aantal leden")
    async def membercount(self, interaction: discord.Interaction):
        guild = interaction.guild
        total = guild.member_count
        online = sum(1 for m in guild.members if m.status != discord.Status.offline)
        bots = sum(1 for m in guild.members if m.bot)
        embed = primary_embed("Ledencount")
        embed.add_field(name="Totaal", value=str(total))
        embed.add_field(name="Online", value=str(online))
        embed.add_field(name="Bots", value=str(bots))
        embed.add_field(name="Mensen", value=str(total - bots))
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Utility(bot))
