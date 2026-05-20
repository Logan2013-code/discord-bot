import discord
from discord import app_commands
from discord.ext import commands
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed, error_embed, info_embed


class TicketButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Maak Ticket", style=discord.ButtonStyle.primary, emoji="\U0001f3ab", custom_id="create_ticket")
    async def create_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT ticket_category FROM guild_settings WHERE guild_id = ?", (interaction.guild.id,)
            )
            row = await cursor.fetchone()
            category_id = row[0] if row else None

            existing = await db.execute_fetchall(
                "SELECT channel_id FROM tickets WHERE guild_id = ? AND user_id = ? AND status = 'open'",
                (interaction.guild.id, interaction.user.id)
            )
            if existing:
                return await interaction.response.send_message(
                    embed=error_embed("Fout", "Je hebt al een open ticket!"), ephemeral=True
                )

        category = interaction.guild.get_channel(category_id) if category_id else None
        overwrites = {
            interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True),
            interaction.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True),
        }

        channel = await interaction.guild.create_text_channel(
            name=f"ticket-{interaction.user.name}",
            category=category,
            overwrites=overwrites,
            reason=f"Ticket door {interaction.user}"
        )

        async with await get_db() as db:
            await db.execute(
                "INSERT INTO tickets (guild_id, channel_id, user_id) VALUES (?, ?, ?)",
                (interaction.guild.id, channel.id, interaction.user.id)
            )
            await db.commit()

        embed = primary_embed(f"\U0001f3ab Ticket — {interaction.user.display_name}",
                              "Beschrijf je probleem hier. Een staff member zal je helpen.")
        embed.add_field(name="Aangemaakt door", value=interaction.user.mention)
        close_view = TicketControls()
        await channel.send(embed=embed, view=close_view)
        await interaction.response.send_message(
            embed=success_embed("Ticket", f"Je ticket is aangemaakt: {channel.mention}"), ephemeral=True
        )


class TicketControls(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Sluit Ticket", style=discord.ButtonStyle.danger, emoji="🔒", custom_id="close_ticket")
    async def close_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT user_id FROM tickets WHERE channel_id = ? AND status = 'open'",
                (interaction.channel.id,)
            )
            row = await cursor.fetchone()
            if not row:
                return await interaction.response.send_message(embed=error_embed("Fout", "Dit is geen ticket."), ephemeral=True)

            if not interaction.user.guild_permissions.manage_channels and interaction.user.id != row[0]:
                return await interaction.response.send_message(embed=error_embed("Fout", "Geen toestemming."), ephemeral=True)

            await db.execute("UPDATE tickets SET status = 'closed' WHERE channel_id = ?", (interaction.channel.id,))
            await db.commit()

        await interaction.response.send_message(embed=info_embed("Ticket", "Dit ticket wordt over 5 seconden gesloten..."))
        import asyncio
        await asyncio.sleep(5)
        await interaction.channel.delete(reason="Ticket gesloten")

    @discord.ui.button(label="Claim Ticket", style=discord.ButtonStyle.success, emoji="✋", custom_id="claim_ticket")
    async def claim_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.manage_channels:
            return await interaction.response.send_message(embed=error_embed("Fout", "Alleen staff kan tickets claimen."), ephemeral=True)

        async with await get_db() as db:
            await db.execute(
                "UPDATE tickets SET claimed_by = ? WHERE channel_id = ? AND status = 'open'",
                (interaction.user.id, interaction.channel.id)
            )
            await db.commit()

        await interaction.response.send_message(embed=success_embed("Geclaimd", f"Dit ticket is geclaimd door {interaction.user.mention}."))


class Tickets(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.add_view(TicketButton())
        bot.add_view(TicketControls())

    @app_commands.command(name="ticketsetup", description="Setup het ticket systeem")
    @app_commands.describe(channel="Kanaal voor de ticket knop", category="Categorie voor tickets")
    @app_commands.default_permissions(administrator=True)
    async def ticketsetup(self, interaction: discord.Interaction, channel: discord.TextChannel,
                          category: discord.CategoryChannel = None):
        async with await get_db() as db:
            await db.execute("INSERT OR IGNORE INTO guild_settings (guild_id) VALUES (?)", (interaction.guild.id,))
            await db.execute(
                "UPDATE guild_settings SET ticket_category = ? WHERE guild_id = ?",
                (category.id if category else None, interaction.guild.id)
            )
            await db.commit()

        embed = primary_embed("\U0001f3ab Ticket Systeem", "Klik op de knop hieronder om een ticket aan te maken!")
        embed.add_field(name="Hoe werkt het?", value="1. Klik op de knop\n2. Er wordt een privé kanaal aangemaakt\n3. Beschrijf je probleem\n4. Een staff member helpt je")
        await channel.send(embed=embed, view=TicketButton())
        await interaction.response.send_message(embed=success_embed("Setup", f"Ticket systeem ingesteld in {channel.mention}!"), ephemeral=True)


async def setup(bot: commands.Bot):
    await bot.add_cog(Tickets(bot))
