import discord
from discord.ext import commands
import asyncio
import os
import sys

from config import TOKEN, PREFIX
from database.db import init_db

intents = discord.Intents.all()

bot = commands.Bot(
    command_prefix=PREFIX,
    intents=intents,
    help_command=None,
    activity=discord.Activity(type=discord.ActivityType.watching, name="/help"),
)

COGS = [
    "cogs.moderation",
    "cogs.utility",
    "cogs.fun",
    "cogs.welcome",
    "cogs.leveling",
    "cogs.economy",
    "cogs.tickets",
    "cogs.logging_cog",
    "cogs.automod",
    "cogs.giveaway",
    "cogs.music",
    "cogs.reaction_roles",
    "cogs.starboard",
    "cogs.reminders",
    "cogs.afk",
    "cogs.custom_commands",
    "cogs.help",
]


@bot.event
async def on_ready():
    print(f"{'='*50}")
    print(f"  Bot is online: {bot.user} (ID: {bot.user.id})")
    print(f"  Servers: {len(bot.guilds)}")
    print(f"  Users: {len(bot.users)}")
    print(f"{'='*50}")
    try:
        synced = await bot.tree.sync()
        print(f"  Synced {len(synced)} slash commands")
    except Exception as e:
        print(f"  Failed to sync commands: {e}")


async def load_cogs():
    for cog in COGS:
        try:
            await bot.load_extension(cog)
            print(f"  [OK] {cog}")
        except Exception as e:
            print(f"  [FAIL] {cog}: {e}")


async def main():
    if not TOKEN:
        print("ERROR: No DISCORD_TOKEN found in .env file!")
        sys.exit(1)

    await init_db()
    print("Database initialized.")
    print("Loading cogs...")
    await load_cogs()
    print("Starting bot...")
    await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
