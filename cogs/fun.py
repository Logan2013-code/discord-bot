import discord
from discord import app_commands
from discord.ext import commands
import random
import aiohttp
from utils.embed_builder import primary_embed


class Fun(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="8ball", description="Stel een vraag aan de magische 8-ball")
    @app_commands.describe(question="Je vraag")
    async def eightball(self, interaction: discord.Interaction, question: str):
        responses = [
            "Ja, absoluut!", "Zonder twijfel.", "Ja!", "Zeker weten.",
            "Daar kun je op rekenen.", "Hoogstwaarschijnlijk.", "De vooruitzichten zijn goed.",
            "Tekenen wijzen op ja.", "Vraag het later nog eens.", "Kan ik nu niet voorspellen.",
            "Concentreer je en vraag opnieuw.", "Beter om dat nu niet te zeggen.",
            "Reken er maar niet op.", "Mijn antwoord is nee.", "Mijn bronnen zeggen nee.",
            "De vooruitzichten zijn niet zo goed.", "Zeer twijfelachtig.", "Nee!"
        ]
        embed = primary_embed("\U0001f3b1 Magic 8-Ball")
        embed.add_field(name="Vraag", value=question, inline=False)
        embed.add_field(name="Antwoord", value=random.choice(responses), inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="coinflip", description="Gooi een munt")
    async def coinflip(self, interaction: discord.Interaction):
        result = random.choice(["Kop", "Munt"])
        emoji = "\U0001fa99"
        await interaction.response.send_message(embed=primary_embed(f"{emoji} Coinflip", f"Het is... **{result}**!"))

    @app_commands.command(name="dice", description="Gooi een dobbelsteen")
    @app_commands.describe(sides="Aantal zijden (standaard 6)", count="Aantal dobbelstenen (standaard 1)")
    async def dice(self, interaction: discord.Interaction, sides: int = 6, count: app_commands.Range[int, 1, 20] = 1):
        rolls = [random.randint(1, sides) for _ in range(count)]
        results = ", ".join(str(r) for r in rolls)
        total = sum(rolls)
        embed = primary_embed("\U0001f3b2 Dobbelstenen")
        embed.add_field(name="Resultaat", value=results)
        if count > 1:
            embed.add_field(name="Totaal", value=str(total))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="choose", description="Laat de bot kiezen uit opties")
    @app_commands.describe(options="Opties gescheiden door komma's")
    async def choose(self, interaction: discord.Interaction, options: str):
        choices = [c.strip() for c in options.split(",") if c.strip()]
        if len(choices) < 2:
            return await interaction.response.send_message("Geef minstens 2 opties gescheiden door komma's!", ephemeral=True)
        choice = random.choice(choices)
        await interaction.response.send_message(embed=primary_embed("\U0001f914 Keuze", f"Ik kies... **{choice}**!"))

    @app_commands.command(name="rps", description="Steen, papier, schaar!")
    @app_commands.describe(choice="Je keuze")
    @app_commands.choices(choice=[
        app_commands.Choice(name="Steen \U0001faa8", value="steen"),
        app_commands.Choice(name="Papier \U0001f4c4", value="papier"),
        app_commands.Choice(name="Schaar ✂️", value="schaar"),
    ])
    async def rps(self, interaction: discord.Interaction, choice: str):
        bot_choice = random.choice(["steen", "papier", "schaar"])
        wins = {"steen": "schaar", "papier": "steen", "schaar": "papier"}

        if choice == bot_choice:
            result = "Gelijkspel! \U0001f91d"
        elif wins[choice] == bot_choice:
            result = "Jij wint! \U0001f389"
        else:
            result = "Ik win! \U0001f60f"

        embed = primary_embed("⚔️ Steen Papier Schaar")
        embed.add_field(name="Jouw keuze", value=choice.capitalize())
        embed.add_field(name="Mijn keuze", value=bot_choice.capitalize())
        embed.add_field(name="Resultaat", value=result, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="meme", description="Krijg een willekeurige meme")
    async def meme(self, interaction: discord.Interaction):
        await interaction.response.defer()
        async with aiohttp.ClientSession() as session:
            async with session.get("https://meme-api.com/gimme") as resp:
                if resp.status != 200:
                    return await interaction.followup.send("Kon geen meme ophalen!", ephemeral=True)
                data = await resp.json()
        embed = primary_embed(data.get("title", "Meme"))
        embed.set_image(url=data.get("url", ""))
        embed.set_footer(text=f"r/{data.get('subreddit', 'memes')} | ⬆️ {data.get('ups', 0)}")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="rate", description="Laat de bot iets beoordelen")
    @app_commands.describe(thing="Wat moet ik beoordelen?")
    async def rate(self, interaction: discord.Interaction, thing: str):
        rating = random.randint(0, 10)
        stars = "⭐" * rating + "☆" * (10 - rating)
        await interaction.response.send_message(embed=primary_embed("Beoordeling", f"Ik geef **{thing}** een **{rating}/10**!\n{stars}"))

    @app_commands.command(name="hack", description="'Hack' iemand (fake, voor de lol)")
    @app_commands.describe(member="Wie wil je 'hacken'?")
    async def hack(self, interaction: discord.Interaction, member: discord.Member):
        steps = [
            f"Hacken van **{member.display_name}**...",
            "Wachtwoord gevonden: `||hunter2||`",
            f"Email: `{member.display_name.lower().replace(' ', '')}@gmail.com`",
            "IP-adres: `127.0.0.1`",
            f"DM's aan het lezen... \U0001f440",
            "Creditcard gevonden: `||4111-XXXX-XXXX-XXXX||`",
            f"**{member.display_name}** is gehackt! \U0001f608"
        ]
        embed = primary_embed("\U0001f4bb Hack", "\n".join(steps))
        embed.set_footer(text="Dit is nep, voor de lol!")
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="roast", description="Roast iemand (vriendelijk)")
    @app_commands.describe(member="Wie wil je roasten?")
    async def roast(self, interaction: discord.Interaction, member: discord.Member):
        roasts = [
            f"{member.mention}, je bent zo traag dat je internet zelfs sneller is dan jij.",
            f"{member.mention}, als jij een specerij was, zou je bloem zijn.",
            f"{member.mention}, je WiFi-wachtwoord is waarschijnlijk 'wachtwoord'.",
            f"{member.mention}, zelfs mijn ping is beter dan jouw humor.",
            f"{member.mention}, je bent als een software update: als ik je zie, denk ik 'niet nu'.",
            f"{member.mention}, je lacht als een dolfijn die op het droge ligt.",
            f"{member.mention}, als domheid kon vliegen, was jij een straaljager.",
        ]
        await interaction.response.send_message(embed=primary_embed("\U0001f525 Roast", random.choice(roasts)))

    @app_commands.command(name="ship", description="Ship twee personen")
    @app_commands.describe(person1="Persoon 1", person2="Persoon 2")
    async def ship(self, interaction: discord.Interaction, person1: discord.Member, person2: discord.Member):
        percentage = random.randint(0, 100)
        hearts = "❤️" * (percentage // 10) + "\U0001f5a4" * (10 - percentage // 10)
        if percentage >= 80:
            comment = "Perfect match! \U0001f60d"
        elif percentage >= 50:
            comment = "Er is potentie! \U0001f60a"
        elif percentage >= 30:
            comment = "Misschien als vrienden? \U0001f914"
        else:
            comment = "Niet echt een match... \U0001f625"
        embed = primary_embed("\U0001f495 Love Calculator")
        embed.add_field(name="Ship", value=f"{person1.mention} x {person2.mention}", inline=False)
        embed.add_field(name="Percentage", value=f"**{percentage}%**\n{hearts}", inline=False)
        embed.add_field(name="Oordeel", value=comment, inline=False)
        await interaction.response.send_message(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(Fun(bot))
