import discord
from config import COLORS


def success_embed(title: str, description: str = "") -> discord.Embed:
    return discord.Embed(title=f"✅ {title}", description=description, color=COLORS["success"])


def error_embed(title: str, description: str = "") -> discord.Embed:
    return discord.Embed(title=f"❌ {title}", description=description, color=COLORS["danger"])


def warning_embed(title: str, description: str = "") -> discord.Embed:
    return discord.Embed(title=f"⚠️ {title}", description=description, color=COLORS["warning"])


def info_embed(title: str, description: str = "") -> discord.Embed:
    return discord.Embed(title=f"ℹ️ {title}", description=description, color=COLORS["info"])


def primary_embed(title: str, description: str = "") -> discord.Embed:
    return discord.Embed(title=title, description=description, color=COLORS["primary"])
