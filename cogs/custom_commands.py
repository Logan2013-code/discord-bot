import discord
from discord import app_commands
from discord.ext import commands
from database.db import get_db
from utils.embed_builder import success_embed, error_embed, info_embed, primary_embed


class CustomCommands(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="addcmd", description="Voeg een custom command toe")
    @app_commands.describe(name="Naam van het command", response="Het antwoord")
    @app_commands.default_permissions(manage_guild=True)
    async def addcmd(self, interaction: discord.Interaction, name: str, response: str):
        name = name.lower().strip()
        async with await get_db() as db:
            await db.execute(
                "INSERT OR REPLACE INTO custom_commands (guild_id, name, response, created_by) VALUES (?, ?, ?, ?)",
                (interaction.guild.id, name, response, interaction.user.id)
            )
            await db.commit()
        await interaction.response.send_message(
            embed=success_embed("Custom Command", f"Command `{name}` aangemaakt!")
        )

    @app_commands.command(name="delcmd", description="Verwijder een custom command")
    @app_commands.describe(name="Naam van het command")
    @app_commands.default_permissions(manage_guild=True)
    async def delcmd(self, interaction: discord.Interaction, name: str):
        async with await get_db() as db:
            cursor = await db.execute(
                "DELETE FROM custom_commands WHERE guild_id = ? AND name = ?",
                (interaction.guild.id, name.lower().strip())
            )
            await db.commit()
            if cursor.rowcount == 0:
                return await interaction.response.send_message(
                    embed=error_embed("Fout", "Command niet gevonden."), ephemeral=True
                )
        await interaction.response.send_message(embed=success_embed("Custom Command", f"Command `{name}` verwijderd."))

    @app_commands.command(name="listcmds", description="Bekijk alle custom commands")
    async def listcmds(self, interaction: discord.Interaction):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT name FROM custom_commands WHERE guild_id = ? ORDER BY name",
                (interaction.guild.id,)
            )
        if not rows:
            return await interaction.response.send_message(
                embed=info_embed("Custom Commands", "Geen custom commands."), ephemeral=True
            )
        names = ", ".join(f"`{r[0]}`" for r in rows)
        await interaction.response.send_message(embed=primary_embed("Custom Commands", names))

    @app_commands.command(name="cmd", description="Gebruik een custom command")
    @app_commands.describe(name="Naam van het command")
    async def cmd(self, interaction: discord.Interaction, name: str):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT response FROM custom_commands WHERE guild_id = ? AND name = ?",
                (interaction.guild.id, name.lower().strip())
            )
            row = await cursor.fetchone()
        if not row:
            return await interaction.response.send_message(
                embed=error_embed("Fout", "Command niet gevonden."), ephemeral=True
            )
        response = row[0].replace("{user}", interaction.user.mention).replace("{server}", interaction.guild.name)
        await interaction.response.send_message(response)


async def setup(bot: commands.Bot):
    await bot.add_cog(CustomCommands(bot))
