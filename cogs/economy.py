import discord
from discord import app_commands
from discord.ext import commands
import random
from datetime import datetime, timedelta, timezone
from database.db import get_db
from utils.embed_builder import primary_embed, success_embed, error_embed, info_embed
from config import EMOJIS


class Economy(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _get_account(self, guild_id: int, user_id: int):
        async with await get_db() as db:
            await db.execute(
                "INSERT OR IGNORE INTO economy (guild_id, user_id) VALUES (?, ?)",
                (guild_id, user_id)
            )
            await db.commit()
            cursor = await db.execute(
                "SELECT balance, bank, last_daily, last_work FROM economy WHERE guild_id = ? AND user_id = ?",
                (guild_id, user_id)
            )
            return await cursor.fetchone()

    @app_commands.command(name="balance", description="Bekijk je saldo")
    @app_commands.describe(member="De gebruiker")
    async def balance(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        account = await self._get_account(interaction.guild.id, member.id)
        balance, bank = account[0], account[1]
        embed = primary_embed(f"{EMOJIS['money']} Saldo — {member.display_name}")
        embed.set_thumbnail(url=member.display_avatar.url)
        embed.add_field(name="Portemonnee", value=f"${balance:,}")
        embed.add_field(name="Bank", value=f"${bank:,}")
        embed.add_field(name="Totaal", value=f"${balance + bank:,}")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="daily", description="Claim je dagelijkse beloning")
    async def daily(self, interaction: discord.Interaction):
        account = await self._get_account(interaction.guild.id, interaction.user.id)
        now = datetime.now(timezone.utc)

        if account[2]:
            last = datetime.fromisoformat(account[2]).replace(tzinfo=timezone.utc)
            if now - last < timedelta(hours=24):
                remaining = timedelta(hours=24) - (now - last)
                h, m = divmod(int(remaining.total_seconds()), 3600)
                mins = m // 60
                return await interaction.response.send_message(
                    embed=error_embed("Daily", f"Je kunt je daily weer claimen over **{h}u {mins}m**."), ephemeral=True
                )

        amount = random.randint(100, 500)
        streak_bonus = random.randint(0, 100)
        total = amount + streak_bonus

        async with await get_db() as db:
            await db.execute(
                "UPDATE economy SET balance = balance + ?, last_daily = ? WHERE guild_id = ? AND user_id = ?",
                (total, now.isoformat(), interaction.guild.id, interaction.user.id)
            )
            await db.commit()

        embed = success_embed(f"{EMOJIS['money']} Daily Reward!")
        embed.add_field(name="Basis", value=f"${amount:,}")
        embed.add_field(name="Bonus", value=f"${streak_bonus:,}")
        embed.add_field(name="Totaal", value=f"**${total:,}**")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="work", description="Ga werken voor geld")
    async def work(self, interaction: discord.Interaction):
        account = await self._get_account(interaction.guild.id, interaction.user.id)
        now = datetime.now(timezone.utc)

        if account[3]:
            last = datetime.fromisoformat(account[3]).replace(tzinfo=timezone.utc)
            if now - last < timedelta(hours=1):
                remaining = timedelta(hours=1) - (now - last)
                mins = int(remaining.total_seconds()) // 60
                return await interaction.response.send_message(
                    embed=error_embed("Werk", f"Je kunt weer werken over **{mins} minuten**."), ephemeral=True
                )

        jobs = [
            ("Programmeur", 150, 400),
            ("Chef-kok", 100, 350),
            ("Dokter", 200, 500),
            ("Leraar", 80, 250),
            ("Politieagent", 120, 350),
            ("Brandweerman", 130, 380),
            ("YouTuber", 50, 600),
            ("Artiest", 70, 450),
            ("Bezorger", 60, 200),
            ("DJ", 100, 400),
        ]
        job_name, min_pay, max_pay = random.choice(jobs)
        amount = random.randint(min_pay, max_pay)

        async with await get_db() as db:
            await db.execute(
                "UPDATE economy SET balance = balance + ?, last_work = ? WHERE guild_id = ? AND user_id = ?",
                (amount, now.isoformat(), interaction.guild.id, interaction.user.id)
            )
            await db.commit()

        await interaction.response.send_message(
            embed=success_embed("Werk", f"Je hebt gewerkt als **{job_name}** en **${amount:,}** verdiend!")
        )

    @app_commands.command(name="deposit", description="Stort geld op je bank")
    @app_commands.describe(amount="Bedrag (of 'all')")
    async def deposit(self, interaction: discord.Interaction, amount: str):
        account = await self._get_account(interaction.guild.id, interaction.user.id)
        balance = account[0]

        if amount.lower() == "all":
            amt = balance
        else:
            try:
                amt = int(amount)
            except ValueError:
                return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldig bedrag."), ephemeral=True)

        if amt <= 0 or amt > balance:
            return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldig bedrag."), ephemeral=True)

        async with await get_db() as db:
            await db.execute(
                "UPDATE economy SET balance = balance - ?, bank = bank + ? WHERE guild_id = ? AND user_id = ?",
                (amt, amt, interaction.guild.id, interaction.user.id)
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Gestort", f"**${amt:,}** gestort op je bank."))

    @app_commands.command(name="withdraw", description="Neem geld op van je bank")
    @app_commands.describe(amount="Bedrag (of 'all')")
    async def withdraw(self, interaction: discord.Interaction, amount: str):
        account = await self._get_account(interaction.guild.id, interaction.user.id)
        bank = account[1]

        if amount.lower() == "all":
            amt = bank
        else:
            try:
                amt = int(amount)
            except ValueError:
                return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldig bedrag."), ephemeral=True)

        if amt <= 0 or amt > bank:
            return await interaction.response.send_message(embed=error_embed("Fout", "Ongeldig bedrag."), ephemeral=True)

        async with await get_db() as db:
            await db.execute(
                "UPDATE economy SET balance = balance + ?, bank = bank - ? WHERE guild_id = ? AND user_id = ?",
                (amt, amt, interaction.guild.id, interaction.user.id)
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Opgenomen", f"**${amt:,}** opgenomen van je bank."))

    @app_commands.command(name="pay", description="Betaal iemand")
    @app_commands.describe(member="De ontvanger", amount="Bedrag")
    async def pay(self, interaction: discord.Interaction, member: discord.Member, amount: int):
        if member.id == interaction.user.id:
            return await interaction.response.send_message(embed=error_embed("Fout", "Je kunt jezelf niet betalen."), ephemeral=True)
        if amount <= 0:
            return await interaction.response.send_message(embed=error_embed("Fout", "Bedrag moet positief zijn."), ephemeral=True)

        account = await self._get_account(interaction.guild.id, interaction.user.id)
        if account[0] < amount:
            return await interaction.response.send_message(embed=error_embed("Fout", "Niet genoeg geld."), ephemeral=True)

        await self._get_account(interaction.guild.id, member.id)
        async with await get_db() as db:
            await db.execute(
                "UPDATE economy SET balance = balance - ? WHERE guild_id = ? AND user_id = ?",
                (amount, interaction.guild.id, interaction.user.id)
            )
            await db.execute(
                "UPDATE economy SET balance = balance + ? WHERE guild_id = ? AND user_id = ?",
                (amount, interaction.guild.id, member.id)
            )
            await db.commit()
        await interaction.response.send_message(
            embed=success_embed("Betaald", f"**${amount:,}** betaald aan {member.mention}.")
        )

    @app_commands.command(name="rob", description="Beroof iemand")
    @app_commands.describe(member="Het slachtoffer")
    async def rob(self, interaction: discord.Interaction, member: discord.Member):
        if member.id == interaction.user.id:
            return await interaction.response.send_message(embed=error_embed("Fout", "Je kunt jezelf niet beroven."), ephemeral=True)

        account = await self._get_account(interaction.guild.id, interaction.user.id)
        if account[0] < 100:
            return await interaction.response.send_message(embed=error_embed("Fout", "Je hebt minstens $100 nodig om te beroven."), ephemeral=True)

        target = await self._get_account(interaction.guild.id, member.id)
        if target[0] < 50:
            return await interaction.response.send_message(embed=error_embed("Fout", f"**{member}** heeft niet genoeg geld om te beroven."), ephemeral=True)

        if random.random() < 0.4:
            stolen = random.randint(1, min(target[0], 500))
            async with await get_db() as db:
                await db.execute("UPDATE economy SET balance = balance + ? WHERE guild_id = ? AND user_id = ?", (stolen, interaction.guild.id, interaction.user.id))
                await db.execute("UPDATE economy SET balance = balance - ? WHERE guild_id = ? AND user_id = ?", (stolen, interaction.guild.id, member.id))
                await db.commit()
            await interaction.response.send_message(embed=success_embed("Beroving", f"Je hebt **${stolen:,}** gestolen van {member.mention}!"))
        else:
            fine = random.randint(50, 200)
            async with await get_db() as db:
                await db.execute("UPDATE economy SET balance = balance - ? WHERE guild_id = ? AND user_id = ?", (fine, interaction.guild.id, interaction.user.id))
                await db.commit()
            await interaction.response.send_message(embed=error_embed("Gepakt!", f"Je bent gepakt en moet **${fine:,}** boete betalen!"))

    @app_commands.command(name="gamble", description="Gok met je geld")
    @app_commands.describe(amount="Bedrag om te gokken")
    async def gamble(self, interaction: discord.Interaction, amount: int):
        if amount <= 0:
            return await interaction.response.send_message(embed=error_embed("Fout", "Bedrag moet positief zijn."), ephemeral=True)

        account = await self._get_account(interaction.guild.id, interaction.user.id)
        if account[0] < amount:
            return await interaction.response.send_message(embed=error_embed("Fout", "Niet genoeg geld."), ephemeral=True)

        roll = random.randint(1, 100)
        if roll > 55:
            winnings = int(amount * (random.uniform(1.2, 2.5)))
            async with await get_db() as db:
                await db.execute("UPDATE economy SET balance = balance + ? WHERE guild_id = ? AND user_id = ?", (winnings, interaction.guild.id, interaction.user.id))
                await db.commit()
            await interaction.response.send_message(embed=success_embed("\U0001f3b0 Gewonnen!", f"Roll: **{roll}**\nJe hebt **${winnings:,}** gewonnen!"))
        else:
            async with await get_db() as db:
                await db.execute("UPDATE economy SET balance = balance - ? WHERE guild_id = ? AND user_id = ?", (amount, interaction.guild.id, interaction.user.id))
                await db.commit()
            await interaction.response.send_message(embed=error_embed("\U0001f3b0 Verloren!", f"Roll: **{roll}**\nJe hebt **${amount:,}** verloren!"))

    @app_commands.command(name="baltop", description="Bekijk de rijkste gebruikers")
    async def baltop(self, interaction: discord.Interaction):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT user_id, balance + bank as total FROM economy WHERE guild_id = ? ORDER BY total DESC LIMIT 10",
                (interaction.guild.id,)
            )
        if not rows:
            return await interaction.response.send_message(embed=info_embed("Baltop", "Nog geen data!"))

        medals = ["🥇", "🥈", "🥉"]
        desc = []
        for i, (user_id, total) in enumerate(rows):
            prefix = medals[i] if i < 3 else f"**{i+1}.**"
            desc.append(f"{prefix} <@{user_id}> — **${total:,}**")

        embed = primary_embed(f"{EMOJIS['money']} Rijkste Gebruikers", "\n".join(desc))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="addshopitem", description="Voeg een item toe aan de shop")
    @app_commands.describe(name="Itemnaam", price="Prijs", description="Beschrijving", role="Rol die het item geeft")
    @app_commands.default_permissions(administrator=True)
    async def addshopitem(self, interaction: discord.Interaction, name: str, price: int,
                          description: str = "Geen beschrijving", role: discord.Role = None):
        async with await get_db() as db:
            await db.execute(
                "INSERT INTO shop_items (guild_id, name, description, price, role_id) VALUES (?, ?, ?, ?, ?)",
                (interaction.guild.id, name, description, price, role.id if role else None)
            )
            await db.commit()
        await interaction.response.send_message(embed=success_embed("Shop", f"**{name}** toegevoegd voor **${price:,}**!"))

    @app_commands.command(name="shop", description="Bekijk de shop")
    async def shop(self, interaction: discord.Interaction):
        async with await get_db() as db:
            rows = await db.execute_fetchall(
                "SELECT id, name, description, price, role_id FROM shop_items WHERE guild_id = ?",
                (interaction.guild.id,)
            )
        if not rows:
            return await interaction.response.send_message(embed=info_embed("Shop", "De shop is leeg!"))

        embed = primary_embed("\U0001f6d2 Shop")
        for item_id, name, desc, price, role_id in rows:
            role_text = f" (Geeft: <@&{role_id}>)" if role_id else ""
            embed.add_field(name=f"#{item_id} — {name} (${price:,})", value=f"{desc}{role_text}", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="buy", description="Koop een item uit de shop")
    @app_commands.describe(item_id="Het item ID")
    async def buy(self, interaction: discord.Interaction, item_id: int):
        async with await get_db() as db:
            cursor = await db.execute(
                "SELECT name, price, role_id FROM shop_items WHERE id = ? AND guild_id = ?",
                (item_id, interaction.guild.id)
            )
            item = await cursor.fetchone()
            if not item:
                return await interaction.response.send_message(embed=error_embed("Fout", "Item niet gevonden."), ephemeral=True)

            account = await self._get_account(interaction.guild.id, interaction.user.id)
            if account[0] < item[1]:
                return await interaction.response.send_message(embed=error_embed("Fout", "Niet genoeg geld."), ephemeral=True)

            await db.execute(
                "UPDATE economy SET balance = balance - ? WHERE guild_id = ? AND user_id = ?",
                (item[1], interaction.guild.id, interaction.user.id)
            )
            await db.execute("""
                INSERT INTO inventory (guild_id, user_id, item_id) VALUES (?, ?, ?)
            """, (interaction.guild.id, interaction.user.id, item_id))
            await db.commit()

            if item[2]:
                role = interaction.guild.get_role(item[2])
                if role:
                    try:
                        await interaction.user.add_roles(role)
                    except discord.Forbidden:
                        pass

        await interaction.response.send_message(embed=success_embed("Gekocht", f"Je hebt **{item[0]}** gekocht voor **${item[1]:,}**!"))

    @app_commands.command(name="inventory", description="Bekijk je inventaris")
    @app_commands.describe(member="De gebruiker")
    async def inventory_cmd(self, interaction: discord.Interaction, member: discord.Member = None):
        member = member or interaction.user
        async with await get_db() as db:
            rows = await db.execute_fetchall("""
                SELECT s.name, COUNT(i.id) FROM inventory i
                JOIN shop_items s ON i.item_id = s.id
                WHERE i.guild_id = ? AND i.user_id = ?
                GROUP BY s.name
            """, (interaction.guild.id, member.id))

        if not rows:
            return await interaction.response.send_message(embed=info_embed("Inventaris", f"**{member}** heeft niets."))

        desc = "\n".join(f"• **{name}** x{count}" for name, count in rows)
        embed = primary_embed(f"\U0001f392 Inventaris — {member.display_name}", desc)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Economy(bot))
