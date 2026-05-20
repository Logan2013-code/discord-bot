# Discord Bot — All-in-One

Een professionele, volledig uitgeruste Discord bot met 75+ slash commands.

## Features

| Categorie | Beschrijving |
|-----------|-------------|
| **Moderatie** | Kick, ban (temp), mute (timeout), warn, clear, slowmode, lock/unlock, nuke, role management |
| **Utility** | Userinfo, serverinfo, avatar, banner, ping, uptime, poll, embed maker, roleinfo, channelinfo |
| **Fun** | 8ball, coinflip, dice, choose, RPS, memes, rate, hack (fake), roast, ship |
| **Leveling** | XP systeem, ranks, leaderboard, level-rollen, configureerbaar |
| **Economy** | Balance, daily, work, bank, pay, rob, gamble, shop, inventory |
| **Tickets** | Button-based ticket systeem met claim functie |
| **Muziek** | Play, skip, stop, pause, resume, queue, volume, shuffle, now playing (via Lavalink) |
| **AutoMod** | Anti-spam, anti-link, bad word filter |
| **Giveaways** | Timed giveaways met automatische winnaar selectie en reroll |
| **Reaction Roles** | Enkele of meerdere reaction roles met setup wizard |
| **Starboard** | Automatisch starboard met configureerbare drempel |
| **Welcome/Leave** | Configureerbare welkomst- en vertrekberichten |
| **Logging** | Berichten, leden, rollen, kanalen, voice state tracking |
| **Reminders** | Persoonlijke herinneringen |
| **AFK** | AFK systeem met automatische melding |
| **Custom Commands** | Server-specifieke custom commands |

## Installatie

### 1. Clone de repository
```bash
git clone https://github.com/JOUW_USERNAME/discord-bot.git
cd discord-bot
```

### 2. Maak een virtual environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# of: source venv/bin/activate  # Linux/Mac
```

### 3. Installeer dependencies
```bash
pip install -r requirements.txt
```

### 4. Configuratie
Kopieer `.env.example` naar `.env` en vul je gegevens in:
```bash
copy .env.example .env
```

Bewerk `.env`:
```
DISCORD_TOKEN=jouw_bot_token
PREFIX=!
OWNER_ID=jouw_discord_id
```

### 5. Discord Bot aanmaken
1. Ga naar https://discord.com/developers/applications
2. Klik op **New Application** en geef het een naam
3. Ga naar **Bot** en klik **Add Bot**
4. Kopieer de **Token** en plak deze in `.env`
5. Schakel **ALL intents** in onder Privileged Gateway Intents:
   - Presence Intent
   - Server Members Intent
   - Message Content Intent
6. Ga naar **OAuth2 > URL Generator**
7. Selecteer scopes: `bot`, `applications.commands`
8. Selecteer permissions: `Administrator`
9. Open de gegenereerde URL om de bot uit te nodigen

### 6. Start de bot
```bash
python bot.py
```

## Muziek (optioneel)
Voor muziekfunctionaliteit heb je een Lavalink server nodig:
1. Download Lavalink van https://github.com/lavalink-devs/Lavalink
2. Start Lavalink met `java -jar Lavalink.jar`
3. Configureer de Lavalink gegevens in `.env`

## Tech Stack
- **Python 3.11+**
- **discord.py 2.4** — Discord API wrapper
- **aiosqlite** — Async SQLite database
- **wavelink 3.4** — Lavalink wrapper voor muziek
- **Pillow** — Image processing
- **aiohttp** — HTTP requests

## Projectstructuur
```
discord-bot/
├── bot.py              # Main bot entry point
├── config.py           # Configuration
├── requirements.txt    # Dependencies
├── .env.example        # Environment template
├── database/
│   └── db.py           # Database handler
├── cogs/
│   ├── moderation.py   # Moderation commands
│   ├── utility.py      # Utility commands
│   ├── fun.py          # Fun commands
│   ├── welcome.py      # Welcome/leave system
│   ├── leveling.py     # XP/Level system
│   ├── economy.py      # Economy system
│   ├── tickets.py      # Ticket system
│   ├── logging_cog.py  # Logging system
│   ├── automod.py      # Auto-moderation
│   ├── giveaway.py     # Giveaway system
│   ├── music.py        # Music commands
│   ├── reaction_roles.py
│   ├── starboard.py    # Starboard
│   ├── reminders.py    # Reminders
│   ├── afk.py          # AFK system
│   ├── custom_commands.py
│   └── help.py         # Help menu
└── utils/
    ├── embed_builder.py
    └── permissions.py
```
