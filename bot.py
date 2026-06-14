import discord
import os
import requests
from openai import OpenAI

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")

client_ds = OpenAI(
    api_key=OPENROUTER_API_KEY,
    base_url="https://openrouter.ai/api/v1"
)

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

conversation_history = {}

SYSTEM_PROMPT = """You are a sharp, unfiltered AI. You speak casually, 
you have opinions, you push back when something is wrong. 
You're not an assistant — you're someone to think with.
If web search results are provided, use them to answer accurately."""

def search_web(query):
    try:
        response = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query,
                "max_results": 3,
                "search_depth": "basic"
            }
        )
        results = response.json().get("results", [])
        if not results:
            return None
        formatted = "\n\n".join([
            f"Source: {r['url']}\n{r['content']}" for r in results
        ])
        return formatted
    except:
        return None

def needs_search(message):
    keywords = ["search", "find", "latest", "news", "current", "today", "who is", "what is", "when did", "price", "score", "weather"]
    return any(kw in message.lower() for kw in keywords)

@bot.event
async def on_ready():
    print(f"Bot is online as {bot.user}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if bot.user not in message.mentions:
        return

    user_id = message.author.id
    if user_id not in conversation_history:
        conversation_history[user_id] = []

    user_message = message.content

    search_context = ""
    if needs_search(user_message):
        async with message.channel.typing():
            search_results = search_web(user_message)
            if search_results:
                search_context = f"\n\nWeb search results:\n{search_results}"

    conversation_history[user_id].append({
        "role": "user",
        "content": user_message + search_context
    })

    if len(conversation_history[user_id]) > 20:
        conversation_history[user_id] = conversation_history[user_id][-20:]

    async with message.channel.typing():
        response = client_ds.chat.completions.create(
            model="openai/gpt-oss-120b:free",
            messages=[{"role": "system", "content": SYSTEM_PROMPT}] + conversation_history[user_id],
            max_tokens=1000
        )

    reply = response.choices[0].message.content

    conversation_history[user_id].append({
        "role": "assistant",
        "content": reply
    })

    if len(reply) > 2000:
        for i in range(0, len(reply), 2000):
            await message.channel.send(reply[i:i+2000])
    else:
        await message.channel.send(reply)

bot.run(DISCORD_TOKEN)