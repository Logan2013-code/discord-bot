import discord
from discord import app_commands
from discord.ext import commands
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed, error_embed


class ReactionRoles(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="reactionrole", description="Maak een reaction role")
    @app_commands.describe(channel="Het kanaal", message_id="Het bericht ID", emoji="De emoji", role="De rol")
    @app_commands.default_permissions(administrator=True)
    async def reactionrole(self, interaction: discord.Interaction, channel: discord.TextChannel,
                           message_id: str, emoji: str, role: discord.Role):
        try:
            msg = await channel.fetch_message(int(message_id))
        except (ValueError, discord.NotFound):
            return await interaction.response.send_message(embed=error_embed("Fout", "Bericht niet gevonden."), ephemeral=True)

        await msg.add_reaction(emoji)

        async with await get_db() as db:
            await db.execute(
                "INSERT INTO reaction_roles (guild_id, channel_id, message_id, emoji, role_id) VALUES (?, ?, ?, ?, ?)",
                (interaction.guild.id, channel.id, int(message_id), emoji, role.id)
            )
            await db.commit()

        await interaction.response.send_message(
            embed=success_embed("Reaction Role", f"Reaction role aangemaakt!\n{emoji} → {role.mention}"), ephemeral=True
        )

    @app_commands.command(name="reactionrolesetup", description="Maak een reaction role embed met meerdere rollen")
    @app_commands.describe(
        channel="Het kanaal",
        title="Titel van de embed",
        role1="Rol 1", emoji1="Emoji 1",
        role2="Rol 2", emoji2="Emoji 2",
        role3="Rol 3", emoji3="Emoji 3",
        role4="Rol 4", emoji4="Emoji 4",
        role5="Rol 5", emoji5="Emoji 5",
    )
    @app_commands.default_permissions(administrator=True)
    async def reactionrolesetup(self, interaction: discord.Interaction, channel: discord.TextChannel, title: str,
                                role1: discord.Role, emoji1: str,
                                role2: discord.Role = None, emoji2: str = None,
                                role3: discord.Role = None, emoji3: str = None,
                                role4: discord.Role = None, emoji4: str = None,
                                role5: discord.Role = None, emoji5: str = None):
        pairs = [(emoji1, role1)]
        for e, r in [(emoji2, role2), (emoji3, role3), (emoji4, role4), (emoji5, role5)]:
            if e and r:
                pairs.append((e, r))

        desc = "\n".join(f"{emoji} — {role.mention}" for emoji, role in pairs)
        embed = primary_embed(title, desc)
        embed.set_footer(text="Reageer om een rol te krijgen!")

        msg = await channel.send(embed=embed)

        async with await get_db() as db:
            for emoji, role in pairs:
                await msg.add_reaction(emoji)
                await db.execute(
                    "INSERT INTO reaction_roles (guild_id, channel_id, message_id, emoji, role_id) VALUES (?, ?, ?, ?, ?)",
                    (interaction.guild.id, channel.id, msg.id, emoji, role.id)
                )
            await db.commit()

        await interaction.response.send_message(
            embed=success_embed("Reaction Roles", f"Setup compleet in {channel.mention} met {len(pairs)} rollen!"), ephemeral=True
        )

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.member and payload.member.bot:
            return
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT role_id FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                (payload.guild_id, payload.message_id, str(payload.emoji))
            )
            row = await cursor.fetchone()
            if not row:
                return

        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        role = guild.get_role(row[0])
        if not role:
            return
        member = guild.get_member(payload.user_id)
        if member:
            try:
                await member.add_roles(role, reason="Reaction Role")
            except discord.Forbidden:
                pass

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT role_id FROM reaction_roles WHERE guild_id = ? AND message_id = ? AND emoji = ?",
                (payload.guild_id, payload.message_id, str(payload.emoji))
            )
            row = await cursor.fetchone()
            if not row:
                return

        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        role = guild.get_role(row[0])
        if not role:
            return
        member = guild.get_member(payload.user_id)
        if member:
            try:
                await member.remove_roles(role, reason="Reaction Role")
            except discord.Forbidden:
                pass


async def setup(bot: commands.Bot):
    await bot.add_cog(ReactionRoles(bot))
