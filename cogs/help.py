import discord
from discord import app_commands
from discord.ext import commands
from utils.embed_builder import primary_embed


class HelpSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Moderatie", description="Kick, ban, mute, warn, clear...", emoji="🛡️"),
            discord.SelectOption(label="Utility", description="Userinfo, serverinfo, poll, embed...", emoji="🔧"),
            discord.SelectOption(label="Fun", description="8ball, coinflip, meme, ship...", emoji="\U0001f3b2"),
            discord.SelectOption(label="Leveling", description="Rank, leaderboard, XP systeem", emoji="\U0001f3c6"),
            discord.SelectOption(label="Economy", description="Balance, daily, work, shop...", emoji="\U0001f4b0"),
            discord.SelectOption(label="Tickets", description="Ticket systeem", emoji="\U0001f3ab"),
            discord.SelectOption(label="Muziek", description="Play, skip, queue, volume...", emoji="\U0001f3b5"),
            discord.SelectOption(label="AutoMod", description="Anti-spam, anti-link, badwords", emoji="🤖"),
            discord.SelectOption(label="Giveaway", description="Giveaways maken en beheren", emoji="\U0001f389"),
            discord.SelectOption(label="Extra", description="Reaction roles, starboard, AFK...", emoji="⭐"),
        ]
        super().__init__(placeholder="Kies een categorie...", options=options)

    async def callback(self, interaction: discord.Interaction):
        categories = {
            "Moderatie": {
                "emoji": "🛡️",
                "commands": [
                    ("/kick", "Kick een member"),
                    ("/ban", "Ban een member (optioneel tijdelijk)"),
                    ("/unban", "Unban een gebruiker"),
                    ("/mute", "Mute een member (timeout)"),
                    ("/unmute", "Unmute een member"),
                    ("/warn", "Geef een waarschuwing"),
                    ("/warnings", "Bekijk waarschuwingen"),
                    ("/clearwarns", "Verwijder alle waarschuwingen"),
                    ("/delwarn", "Verwijder specifieke waarschuwing"),
                    ("/clear", "Verwijder berichten"),
                    ("/slowmode", "Stel slowmode in"),
                    ("/lock", "Vergrendel kanaal"),
                    ("/unlock", "Ontgrendel kanaal"),
                    ("/nuke", "Hermaak kanaal"),
                    ("/role", "Geef/verwijder rol"),
                    ("/nick", "Wijzig nickname"),
                ]
            },
            "Utility": {
                "emoji": "🔧",
                "commands": [
                    ("/userinfo", "Gebruikersinformatie"),
                    ("/serverinfo", "Serverinformatie"),
                    ("/avatar", "Bekijk avatar"),
                    ("/banner", "Bekijk banner"),
                    ("/ping", "Bot latency"),
                    ("/uptime", "Bot uptime"),
                    ("/invite", "Bot invite link"),
                    ("/poll", "Maak een poll"),
                    ("/embed", "Maak een custom embed"),
                    ("/roleinfo", "Rol informatie"),
                    ("/channelinfo", "Kanaal informatie"),
                    ("/membercount", "Ledencount"),
                ]
            },
            "Fun": {
                "emoji": "\U0001f3b2",
                "commands": [
                    ("/8ball", "Magische 8-ball"),
                    ("/coinflip", "Gooi een munt"),
                    ("/dice", "Gooi dobbelstenen"),
                    ("/choose", "Laat de bot kiezen"),
                    ("/rps", "Steen papier schaar"),
                    ("/meme", "Willekeurige meme"),
                    ("/rate", "Laat iets beoordelen"),
                    ("/hack", "'Hack' iemand (nep)"),
                    ("/roast", "Roast iemand"),
                    ("/ship", "Ship twee personen"),
                ]
            },
            "Leveling": {
                "emoji": "\U0001f3c6",
                "commands": [
                    ("/rank", "Bekijk je rank"),
                    ("/leaderboard", "Level leaderboard"),
                    ("/setlevelchannel", "Level-up kanaal instellen"),
                    ("/togglelevels", "Levels aan/uit"),
                    ("/addlevelrole", "Level-rol toevoegen"),
                    ("/removelevelrole", "Level-rol verwijderen"),
                    ("/setxp", "XP instellen"),
                    ("/setlevel", "Level instellen"),
                ]
            },
            "Economy": {
                "emoji": "\U0001f4b0",
                "commands": [
                    ("/balance", "Bekijk saldo"),
                    ("/daily", "Dagelijkse beloning"),
                    ("/work", "Ga werken"),
                    ("/deposit", "Stort op bank"),
                    ("/withdraw", "Neem op van bank"),
                    ("/pay", "Betaal iemand"),
                    ("/rob", "Beroof iemand"),
                    ("/gamble", "Gok met geld"),
                    ("/baltop", "Rijkste gebruikers"),
                    ("/shop", "Bekijk de shop"),
                    ("/buy", "Koop een item"),
                    ("/inventory", "Bekijk inventaris"),
                    ("/addshopitem", "Item aan shop toevoegen"),
                ]
            },
            "Tickets": {
                "emoji": "\U0001f3ab",
                "commands": [
                    ("/ticketsetup", "Setup ticket systeem"),
                ]
            },
            "Muziek": {
                "emoji": "\U0001f3b5",
                "commands": [
                    ("/play", "Speel een nummer"),
                    ("/skip", "Skip nummer"),
                    ("/stop", "Stop muziek"),
                    ("/pause", "Pauzeer"),
                    ("/resume", "Hervat"),
                    ("/queue", "Bekijk wachtrij"),
                    ("/volume", "Stel volume in"),
                    ("/nowplaying", "Wat speelt er?"),
                    ("/shuffle", "Shuffle wachtrij"),
                ]
            },
            "AutoMod": {
                "emoji": "🤖",
                "commands": [
                    ("/automod", "AutoMod aan/uit"),
                    ("/antispam", "Anti-spam aan/uit"),
                    ("/antilink", "Anti-link aan/uit"),
                    ("/addbadword", "Verboden woord toevoegen"),
                    ("/removebadword", "Verboden woord verwijderen"),
                    ("/badwords", "Bekijk verboden woorden"),
                ]
            },
            "Giveaway": {
                "emoji": "\U0001f389",
                "commands": [
                    ("/giveaway", "Start een giveaway"),
                    ("/greroll", "Herrol een giveaway"),
                ]
            },
            "Extra": {
                "emoji": "⭐",
                "commands": [
                    ("/reactionrole", "Maak reaction role"),
                    ("/reactionrolesetup", "Setup meerdere reaction roles"),
                    ("/setstarboard", "Starboard instellen"),
                    ("/remind", "Stel herinnering in"),
                    ("/reminders", "Bekijk herinneringen"),
                    ("/cancelreminder", "Annuleer herinnering"),
                    ("/afk", "Stel AFK in"),
                    ("/addcmd", "Custom command toevoegen"),
                    ("/delcmd", "Custom command verwijderen"),
                    ("/listcmds", "Custom commands bekijken"),
                    ("/cmd", "Custom command gebruiken"),
                    ("/setwelcome", "Welkomstkanaal instellen"),
                    ("/setleave", "Vertrekkanaal instellen"),
                    ("/setwelcomemsg", "Welkomstbericht instellen"),
                    ("/setleavemsg", "Vertrekbericht instellen"),
                    ("/testwelcome", "Test welkomstbericht"),
                    ("/setlogchannel", "Log kanaal instellen"),
                ]
            },
        }

        cat = categories.get(self.values[0])
        if not cat:
            return

        desc = "\n".join(f"`{cmd}` — {info}" for cmd, info in cat["commands"])
        embed = primary_embed(f"{cat['emoji']} {self.values[0]}", desc)
        await interaction.response.edit_message(embed=embed)


class HelpView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=120)
        self.add_item(HelpSelect())


class Help(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="help", description="Bekijk alle commands")
    async def help_cmd(self, interaction: discord.Interaction):
        embed = primary_embed(
            "📖 Help Menu",
            "Welkom! Kies een categorie uit het menu hieronder.\n\n"
            "🛡️ **Moderatie** — Kick, ban, mute, warn...\n"
            "🔧 **Utility** — Info, polls, embeds...\n"
            "\U0001f3b2 **Fun** — Games, memes, ship...\n"
            "\U0001f3c6 **Leveling** — XP, ranks, leaderboard\n"
            "\U0001f4b0 **Economy** — Geld, shop, gamble\n"
            "\U0001f3ab **Tickets** — Support tickets\n"
            "\U0001f3b5 **Muziek** — Muziek afspelen\n"
            "🤖 **AutoMod** — Automatische moderatie\n"
            "\U0001f389 **Giveaway** — Giveaways\n"
            "⭐ **Extra** — Reaction roles, starboard, AFK..."
        )
        embed.set_footer(text=f"Totaal: {len(self.bot.tree.get_commands())} slash commands")
        await interaction.response.send_message(embed=embed, view=HelpView())


async def setup(bot: commands.Bot):
    await bot.add_cog(Help(bot))
