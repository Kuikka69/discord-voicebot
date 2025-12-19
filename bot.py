import json, os, re
import feedparser
import discord
from discord.ext import commands, tasks

import os
TOKEN = os.getenv("DISCORD_TOKEN")


NEWS_CHANNEL_NAME = "well-thats-news"
VOICE_CATEGORY_NAME = "ÄÄNIKANAVAT"
VOICE_CHANNELS = ["🌿 Chill", "🔥 Bäfä", "💤 AFK"]

UPDATES_ROLE_ID = None  # voit lisätä myöhemmin

BIG_KEYWORDS = re.compile(r"\b(update|patch|hotfix|major|season|expansion|dlc)\b", re.I)

STEAM_APPS = {
    "Battlefield™ 6": 2807960,
    "The Lord of the Rings Online": 212500,
    "Ranch Simulator": 1119730,
}

STATE_FILE = "state.json"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def steam_rss(appid):
    return f"https://store.steampowered.com/feeds/news/app/{appid}/?l=english&cc=US&format=rss"

async def ensure_setup(guild):
    news = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
    if news is None:
        news = await guild.create_text_channel(NEWS_CHANNEL_NAME)

 

    cat = discord.utils.get(guild.categories, name=VOICE_CATEGORY_NAME)
    if cat is None:
        cat = await guild.create_category(VOICE_CATEGORY_NAME)

    for name in VOICE_CHANNELS:
        if discord.utils.get(guild.voice_channels, name=name) is None:
            await guild.create_voice_channel(name, category=cat)

    return news

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    for g in bot.guilds:
        await ensure_setup(g)
    check_updates.start()

@tasks.loop(minutes=5)
async def check_updates():
    state = load_state()

    for guild in bot.guilds:
        news_channel = discord.utils.get(guild.text_channels, name=NEWS_CHANNEL_NAME)
        if news_channel is None:
            news_channel = await ensure_setup(guild)

        for game, appid in STEAM_APPS.items():
            feed = feedparser.parse(steam_rss(appid))
            if not feed.entries:
                continue

            latest = feed.entries[0]
            latest_id = latest.get("id") or latest.get("guid") or latest.get("link")
            key = f"{guild.id}:{appid}"

            if state.get(key) == latest_id:
                continue

            state[key] = latest_id
            save_state(state)

            title = latest.get("title", "Update")
            link = latest.get("link", "")
            summary = re.sub(r"<[^>]+>", "", latest.get("summary", ""))

            embed = discord.Embed(title=f"{game} — {title}", url=link)
            if summary:
                embed.description = summary[:350]

            await news_channel.send(embed=embed)

@check_updates.before_loop
async def before_check():
    await bot.wait_until_ready()

bot.run(TOKEN)
