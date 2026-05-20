import discord
from discord import app_commands
from config import OWNER_ID


def is_owner():
    def predicate(interaction: discord.Interaction) -> bool:
        return interaction.user.id == OWNER_ID
    return app_commands.check(predicate)


def is_admin():
    def predicate(interaction: discord.Interaction) -> bool:
        return interaction.user.guild_permissions.administrator
    return app_commands.check(predicate)


def is_mod():
    def predicate(interaction: discord.Interaction) -> bool:
        perms = interaction.user.guild_permissions
        return perms.manage_messages or perms.kick_members or perms.ban_members or perms.administrator
    return app_commands.check(predicate)
