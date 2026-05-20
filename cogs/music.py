import discord
from discord import app_commands
from discord.ext import commands
from utils.embed_builder import primary_embed, success_embed, error_embed, info_embed
from config import LAVALINK_HOST, LAVALINK_PORT, LAVALINK_PASSWORD, EMOJIS

try:
    import wavelink
    HAS_WAVELINK = True
except ImportError:
    HAS_WAVELINK = False


class Music(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def cog_load(self):
        if not HAS_WAVELINK:
            print("  [WARN] wavelink not installed, music commands limited")
            return
        try:
            node = wavelink.Node(uri=f"http://{LAVALINK_HOST}:{LAVALINK_PORT}", password=LAVALINK_PASSWORD)
            await wavelink.Pool.connect(nodes=[node], client=self.bot)
            print("  [OK] Connected to Lavalink")
        except Exception as e:
            print(f"  [WARN] Could not connect to Lavalink: {e}")

    @commands.Cog.listener()
    async def on_wavelink_track_end(self, payload):
        if not HAS_WAVELINK:
            return
        player = payload.player
        if not player:
            return
        if not player.queue.is_empty:
            next_track = player.queue.get()
            await player.play(next_track)

    def _get_player(self, interaction: discord.Interaction):
        if not HAS_WAVELINK:
            return None
        return interaction.guild.voice_client

    @app_commands.command(name="play", description="Speel een nummer af")
    @app_commands.describe(query="Zoekterm of URL")
    async def play(self, interaction: discord.Interaction, query: str):
        if not HAS_WAVELINK:
            return await interaction.response.send_message(
                embed=error_embed("Muziek", "Muziek is niet beschikbaar. Lavalink is niet geconfigureerd."), ephemeral=True
            )

        if not interaction.user.voice:
            return await interaction.response.send_message(
                embed=error_embed("Fout", "Je moet in een voice kanaal zitten!"), ephemeral=True
            )

        await interaction.response.defer()

        player = self._get_player(interaction)
        if not player:
            player = await interaction.user.voice.channel.connect(cls=wavelink.Player)
            player.autoplay = wavelink.AutoPlayMode.disabled

        tracks = await wavelink.Playable.search(query)
        if not tracks:
            return await interaction.followup.send(embed=error_embed("Fout", "Geen resultaten gevonden."))

        track = tracks[0]

        if player.playing:
            player.queue.put(track)
            embed = success_embed(f"{EMOJIS['music']} Toegevoegd aan wachtrij", f"**{track.title}**\nDuur: {self._format_duration(track.length)}")
        else:
            await player.play(track)
            embed = success_embed(f"{EMOJIS['music']} Nu aan het spelen", f"**{track.title}**\nDuur: {self._format_duration(track.length)}")

        if track.artwork:
            embed.set_thumbnail(url=track.artwork)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="skip", description="Skip het huidige nummer")
    async def skip(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player or not player.playing:
            return await interaction.response.send_message(embed=error_embed("Fout", "Er speelt niets."), ephemeral=True)
        await player.skip()
        await interaction.response.send_message(embed=success_embed("Geskipt", "Nummer overgeslagen!"))

    @app_commands.command(name="stop", description="Stop de muziek en verlaat het kanaal")
    async def stop(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player:
            return await interaction.response.send_message(embed=error_embed("Fout", "Bot zit niet in een voice kanaal."), ephemeral=True)
        player.queue.clear()
        await player.disconnect()
        await interaction.response.send_message(embed=success_embed("Gestopt", "Muziek gestopt en kanaal verlaten."))

    @app_commands.command(name="pause", description="Pauzeer de muziek")
    async def pause(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player or not player.playing:
            return await interaction.response.send_message(embed=error_embed("Fout", "Er speelt niets."), ephemeral=True)
        await player.pause(True)
        await interaction.response.send_message(embed=success_embed("Gepauzeerd", "Muziek gepauzeerd. Gebruik /resume om verder te gaan."))

    @app_commands.command(name="resume", description="Hervat de muziek")
    async def resume(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player:
            return await interaction.response.send_message(embed=error_embed("Fout", "Er speelt niets."), ephemeral=True)
        await player.pause(False)
        await interaction.response.send_message(embed=success_embed("Hervat", "Muziek hervat!"))

    @app_commands.command(name="queue", description="Bekijk de wachtrij")
    async def queue(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player:
            return await interaction.response.send_message(embed=error_embed("Fout", "Bot speelt niets."), ephemeral=True)

        if not player.queue and not player.current:
            return await interaction.response.send_message(embed=info_embed("Wachtrij", "De wachtrij is leeg."))

        desc = []
        if player.current:
            desc.append(f"**Nu spelend:** {player.current.title} ({self._format_duration(player.current.length)})")

        for i, track in enumerate(player.queue[:10]):
            desc.append(f"`{i+1}.` {track.title} ({self._format_duration(track.length)})")

        if len(player.queue) > 10:
            desc.append(f"\n*...en nog {len(player.queue) - 10} nummers*")

        embed = primary_embed(f"{EMOJIS['music']} Wachtrij", "\n".join(desc))
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="volume", description="Stel het volume in")
    @app_commands.describe(volume="Volume (0-100)")
    async def volume(self, interaction: discord.Interaction, volume: app_commands.Range[int, 0, 100]):
        player = self._get_player(interaction)
        if not player:
            return await interaction.response.send_message(embed=error_embed("Fout", "Bot speelt niets."), ephemeral=True)
        await player.set_volume(volume)
        await interaction.response.send_message(embed=success_embed("Volume", f"Volume ingesteld op **{volume}%**."))

    @app_commands.command(name="nowplaying", description="Bekijk wat er nu speelt")
    async def nowplaying(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player or not player.current:
            return await interaction.response.send_message(embed=error_embed("Fout", "Er speelt niets."), ephemeral=True)

        track = player.current
        embed = primary_embed(f"{EMOJIS['music']} Nu aan het spelen")
        embed.add_field(name="Titel", value=track.title, inline=False)
        embed.add_field(name="Duur", value=self._format_duration(track.length))
        embed.add_field(name="Volume", value=f"{player.volume}%")
        if track.artwork:
            embed.set_thumbnail(url=track.artwork)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="shuffle", description="Shuffle de wachtrij")
    async def shuffle(self, interaction: discord.Interaction):
        player = self._get_player(interaction)
        if not player or player.queue.is_empty:
            return await interaction.response.send_message(embed=error_embed("Fout", "De wachtrij is leeg."), ephemeral=True)
        player.queue.shuffle()
        await interaction.response.send_message(embed=success_embed("Geshuffled", "De wachtrij is geshuffled!"))

    def _format_duration(self, ms: int) -> str:
        seconds = ms // 1000
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"


async def setup(bot: commands.Bot):
    await bot.add_cog(Music(bot))
