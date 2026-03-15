"""
Discord Bot – Dezernat III Einstellungs-Bot
/einstellen @User Fachbereich → vergibt alle Rollen des Fachbereichs auf einmal
"""

import discord
from discord import app_commands
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# ══════════════════════════════════════════════════════════════
#  ROLLEN-KONFIGURATION
#  Schlüssel = Anzeigename im /einstellen-Command
#  Werte     = exakte Discord-Rollennamen (Groß-/Kleinschreibung!)
# ══════════════════════════════════════════════════════════════

# Rollen die JEDER bekommt (egal welcher Fachbereich)
BASIS_ROLLEN = [
    "Bürger:innen",
    "Gerichtstermine",
    "Pressebenachrichtigungen",
]

# Rollen pro Fachbereich (nur die fachspezifischen)
FACHBEREICH_ROLLEN = {

    "Richterschaft": [
        ".: Ref. 1 | RICHTERSCHAFT :.",
        # "HIER_UNLESBARE_ROLLE_EINTRAGEN",     ← eine Rolle war unscharf, bitte ergänzen
        "Richter:in in Ausbildung",
        "............:::: Juristische Staatsexamina ::::......",
        "............:::: : UNIVERSITÄT :::::..............",
        "U | Student",
        "............:::: EXTRAS ::::..............",
        ".: JUSTIZ :.",
        "----------",
        "A 7",
    ],

    "Staatsanwaltschaft": [
        ".: Ref. 2 | STAATSANWALTSCHAFT :.",
        "Staatsanwalt:in in Ausbildung",
        "............:::: Juristische Staatsexamina ::::......",
        "............:::: : UNIVERSITÄT :::::..............",
        "U | Student",
        ".: JUSTIZ :.",
    ],

    "Geschäftsstelle": [
        ".: Ref. 3.1 | Geschäftsstelle :.",
        "GSt | Auszubildener",
        ".: JUSTIZ :.",
    ],

    "Justizvollzug / JVA": [
        ".: Ref. 4 | Justizvollzug / JVA :.",
        "............:::: Mittlerer Dienst ::::..............",
        "JV | A4 – Justizhelfer",
        "JV-P | Vollzugsbeamter in Ausbildung",
        "............:::: Ausbildungen SICHERHEIT ::::......",
        "............:::: EXTRAS ::::..............",
        ".: JUSTIZ :.",
        "A 4",
    ],

    # ── Noch nicht konfiguriert – Rollennamen bitte ergänzen ──
    "Sicherheit": [
        # "Rolle 1",
        # "Rolle 2",
    ],

    "Personalstelle": [
        # "Rolle 1",
        # "Rolle 2",
    ],
}

# ══════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree


@bot.event
async def on_ready():
    print(f"✅ Bot online als {bot.user}")
    try:
        synced = await tree.sync()
        print(f"⚡ {len(synced)} Command(s) synchronisiert.")
    except Exception as e:
        print(f"❌ Sync-Fehler: {e}")


@tree.command(
    name="einstellen",
    description="Stellt einen Mitarbeiter ein und vergibt alle Rollen des Fachbereichs."
)
@app_commands.describe(
    mitarbeiter="Der Nutzer, der eingestellt wird",
    fachbereich="Fachbereich des Mitarbeiters"
)
@app_commands.choices(fachbereich=[
    app_commands.Choice(name=name, value=name)
    for name in FACHBEREICH_ROLLEN.keys()
])
@app_commands.checks.has_permissions(manage_roles=True)
async def einstellen(
    interaction: discord.Interaction,
    mitarbeiter: discord.Member,
    fachbereich: app_commands.Choice[str]
):
    await interaction.response.defer()

    guild        = interaction.guild
    vergeben     = []
    nicht_gefunden = []

    alle_rollen = BASIS_ROLLEN + FACHBEREICH_ROLLEN[fachbereich.value]

    for rollenname in alle_rollen:
        if not rollenname.strip():
            continue
        rolle = discord.utils.get(guild.roles, name=rollenname)
        if not rolle:
            nicht_gefunden.append(f"`{rollenname}`")
            continue
        if rolle in mitarbeiter.roles:
            continue  # Bereits vorhanden – überspringen
        try:
            await mitarbeiter.add_roles(rolle, reason=f"Einstellung [{fachbereich.value}] durch {interaction.user}")
            vergeben.append(rolle.mention)
        except discord.Forbidden:
            nicht_gefunden.append(f"`{rollenname}` (keine Berechtigung)")

    # ── Embed ────────────────────────────────────────────────
    color = discord.Color.green() if not nicht_gefunden else discord.Color.orange()
    embed = discord.Embed(
        title="✅ Einstellung erfolgreich" if not nicht_gefunden else "⚠️ Einstellung mit Warnungen",
        color=color
    )
    embed.set_thumbnail(url=mitarbeiter.display_avatar.url)
    embed.add_field(name="👤 Mitarbeiter",  value=mitarbeiter.mention,         inline=True)
    embed.add_field(name="🏛️ Fachbereich", value=f"**{fachbereich.value}**",  inline=True)

    if vergeben:
        # Discord-Felder max 1024 Zeichen – ggf. aufteilen
        chunk, chunks = [], []
        for r in vergeben:
            if sum(len(x)+1 for x in chunk) + len(r) > 1000:
                chunks.append("\n".join(chunk))
                chunk = []
            chunk.append(r)
        if chunk:
            chunks.append("\n".join(chunk))

        for i, c in enumerate(chunks):
            embed.add_field(
                name="🎖️ Vergebene Rollen" if i == 0 else "​",
                value=c, inline=False
            )

    if nicht_gefunden:
        embed.add_field(
            name="❌ Nicht gefunden / kein Zugriff",
            value="\n".join(f"• {r}" for r in nicht_gefunden),
            inline=False
        )

    embed.set_footer(text=f"Eingestellt von {interaction.user.display_name}")
    await interaction.followup.send(embed=embed)

    # Willkommens-DM
    try:
        dm = discord.Embed(
            title="🎉 Willkommen im Dezernat III – Recht & Justiz!",
            description=(
                f"Du wurdest eingestellt und dem Fachbereich "
                f"**{fachbereich.value}** zugewiesen.\n"
                f"Alle deine Rollen wurden automatisch vergeben."
            ),
            color=discord.Color.gold()
        )
        dm.set_footer(text="Dezernat III – Recht & Justiz · roleplay:nrw")
        await mitarbeiter.send(embed=dm)
    except discord.Forbidden:
        pass  # DMs deaktiviert


@einstellen.error
async def einstellen_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.MissingPermissions):
        await interaction.response.send_message(
            "❌ Du benötigst die Berechtigung **Rollen verwalten**.", ephemeral=True
        )
    else:
        await interaction.response.send_message(f"❌ Fehler: {error}", ephemeral=True)


if __name__ == "__main__":
    if not TOKEN:
        print("❌ DISCORD_TOKEN fehlt in der .env Datei!")
    else:
        bot.run(TOKEN)
