import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import discord
import numpy as np
from discord.ext import (
    commands,
    tasks,
)  # Commands for bot listening, tasks TODO outside of commands

# Import Spotify functions
# SPOTIFY DISABLED: the refresh token was revoked and Spotify only issues a new one
# through the interactive authorization flow (see get_refresh_token.py). To turn
# Spotify back on, put a fresh REFRESH_TOKEN in .env and uncomment this import
# along with every other block marked "SPOTIFY DISABLED".
# from spotifyFunction import create_playlist, removePlaylist, AddSong, getURI, get_userplaylist, refreshAuthorization, playlist_songs
# Import Krillion leaderboard functions
import krillion

DEFAULT_GAME = "the decided heckin game"

# initialize dictionaries and lists for later
people = {}
timersKey = {}
pollCreator = ""
pollStep = 0
pollPrompt = None
charResp = "a"
pollDict = {}
fullResponse = ""
emojiResponse = []

# SPOTIFY DISABLED
# playList = ""
# playListOnTime = 0

# Krillion scores live on disk so a restart mid day keeps the leaderboard
krillionStore = krillion.KrillionStore()
krillionWindow = None

# Streak setup and the weekly rollup read channel history, so they are kept well clear
# of the one second loop: never two at once, and a failed attempt waits before retrying.
KRILLION_HISTORY_RETRY_SECONDS = 300
krillionHistoryChecked = 0.0
krillionHistoryRunning = False

emojiLetters = [
    "\N{REGIONAL INDICATOR SYMBOL LETTER A}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER B}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER C}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER D}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER E}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER F}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER G}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER H}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER I}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER J}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER K}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER L}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER M}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER N}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER O}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER P}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER Q}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER R}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER S}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER T}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER U}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER V}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER W}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER X}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER Y}",
    "\N{REGIONAL INDICATOR SYMBOL LETTER Z}",
]

# get tokens
TOKEN = os.getenv("DISCORD_SECRET")
# SPOTIFY DISABLED
# USER_ID = os.getenv("USER_ID")
# CLIENT_ID = os.getenv("CLIENT_ID")
# REFRESH_TOKEN = os.getenv("REFRESH_TOKEN")
# CLIENT_SECRET = os.getenv("CLIENT_SECRET")


# get spotify token
# SPOTIFY DISABLED
# resp = refreshAuthorization(REFRESH_TOKEN,CLIENT_ID,CLIENT_SECRET)
# STOKEN = resp['access_token']
# refreshTimer = time.time()
# print("Token Refreshed")
print("Spotify is disabled; skipping token refresh")

STARTED_AT = datetime.now(timezone.utc)


def read_git_version():
    try:
        text = Path(__file__).with_name("GIT_VERSION").read_text().strip()
    except OSError:
        return "unknown", "unknown"

    sha, _, message = text.partition("\n")
    sha = sha.strip()
    message = message.strip() or "unknown"
    return sha, message


GIT_SHA, GIT_MESSAGE = read_git_version()

# start bot
intents = discord.Intents.all()
# set bot prefix and give intents
bot = commands.Bot(command_prefix="/", intents=intents)  # bot will listen for "/"


@bot.event  # print when connected and start a spotify playlist is not created already
async def on_ready():
    print(f"{bot.user.name} has connected to Discord!")
    global krillionWindow
    # SPOTIFY DISABLED
    # global playList
    # global playListOnTime

    # catch up on any reset that was missed while the bot was down
    try:
        krillionStore.load()
        resetKrillionScores()
        krillionWindow = krillion.current_window_key()
    except Exception as error:
        print(f"Krillion: startup cleanup failed: {error}")

    # SPOTIFY DISABLED
    # # read playlists
    # playlistResponse = get_userplaylist(STOKEN, USER_ID)
    # items = playlistResponse['items']
    # # Check if playlist already created
    # playlistNames = []
    #
    # for keys in items:
    #     playlistNames.append(keys['name'])
    #     name = keys['name']
    #     if name == 'Weenie Bot Playlist':
    #         print(keys['id'])
    #         playList = keys['id']
    #
    # print(playlistNames)
    #
    # if 'Weenie Bot Playlist' in playlistNames:
    #     print('There is already a Play List')
    #     print(playList)
    #
    # else:
    #     playList = create_playlist(STOKEN, USER_ID)
    #     print(playList)
    #
    # playListOnTime = time.time()/60

    # Rolling d100
    @bot.command(name="roll")  # look for prefix+'roll'
    async def rolling(ctx):
        number = str(np.random.randint(1, 100))  # find random number
        author = str(ctx.message.author)  # get author
        author = author[:-5]  # delete author number

        response = "**" + author + " rolls a " + number + "**"  # Create response
        await ctx.send(response)  # Send response


@bot.command(name="nug")  # look for prefix + 'nug'
async def rolling(ctx):
    me = ctx.message.content
    nugNumber = me.replace("/nug", "")
    nugNumber = nugNumber.strip()
    if nugNumber == "":
        await ctx.send("<:nugget:724445623906205756>")
    else:
        nugNumber = int(nugNumber)
        response = "<:nugget:724445623906205756>" * nugNumber  # Create emoji response
        if len(response) < 2000:
            await ctx.send(response)  # send
        else:
            await ctx.send("That's too many nugs")


@bot.command(name="rollforgold")  # look for prefix+'roll'
async def rolling(ctx):
    print("Rolling for Gold")
    print(ctx.guild.members)
    for user in ctx.guild.members:
        if user.status == discord.Status.online:
            if user.name != "Weenie Bot General":
                number = str(np.random.randint(1, 100))
                ask = "*" + user.name + " rolls a " + number + "*"
                print(ask)
                await ctx.send(ask)


# Reset Shot Counter
@bot.command(name="clearShot")
async def clear(ctx):
    await ctx.send("Clearing shots")
    global people
    people = {}


# /shot "name" keeps track of shots for "name"
@bot.command(name="shot")
async def shots(ctx):
    global people
    me = ctx.message.content  # read message
    me = me.lower()  # set to lower case
    # take out the bot command from text
    me = me.replace("/shot ", "")
    me = me.replace("/shot", "")

    print(me)
    while me == "":
        await ctx.send("Please give a name")  # send response
        break
    if me in people:  # if the person in message is in the dictionary
        people[me] += 1  # add one to their value
        shotSay = me + " has taken " + str(people[me]) + " shots!"  # type out response
        await ctx.send(shotSay)  # send response
        print(people)
        print("if")

    else:
        people.update({me: 1})  # add them to dictionary with a value of 1
        shotSay = (
            me + " has taken " + str(people[me]) + " shots!"
        )  # Type out the message
        await ctx.send(shotSay)  # send response
        print(people)
        print("else")


# prints how many shots have been taken
@bot.command(name="howmany")
async def count(ctx):
    for keys in people:
        print(keys)
        message = keys + " has taken " + str(people.get(keys)) + " shots!"
        await ctx.send(message)


# finds a random madlib from website
@bot.command(name="lib")
async def lib(ctx):
    number1 = str(np.random.randint(0, 1))
    number2 = str(np.random.randint(0, 9))
    number3 = str(np.random.randint(0, 9))

    link = "https://www.madtakes.com/libs/" + number1 + number2 + number3 + "" + ".html"
    await ctx.send(link)


# sets up timer for when someone has to get on whatever game we're playing
@bot.command(name="giveme")
async def lib(ctx):
    global timersKey
    author = ctx.message.author
    me = str(ctx.message.content)  # read message
    me = me.lower()  # set to lower case
    # take out the bot command from text
    min = int(str(me.replace("/giveme", "")))

    minStr = str(min)
    await ctx.send(
        f"{author.name} has {minStr} minutes to start playing {DEFAULT_GAME}"
    )

    start = (time.time()) / 60  # set start time
    chn = ctx  # save the message context. Used to send the message back to the same guild it came from
    timersKey.update(
        {author: [min, start, chn]}
    )  # update timer dictionary with list of values
    print("timersKey")
    print(timersKey)
    print(f"timersKey - {author.name}: {author.mention}")


# print out timer for message author
@bot.command(name="timer")
async def lib(ctx):
    global timersKey
    author = ctx.message.author

    if author in timersKey:  # if the author is in
        list = timersKey.get(author)
        timeLeft = int(list[0] - ((time.time() / 60) - list[1]))

        await ctx.send(
            f"{author.name} has {timeLeft} minutes to start playing {DEFAULT_GAME}"
        )
    else:
        await ctx.send("You do not have a timer")


# RESTART FUNCTION
@bot.command(aliases=["restartFun", "restartfun", "restartfunc", "restartFunc"])
async def restart_fun(ctx):
    await ctx.send("function restarted")
    fun.start()


# Print out all active timers
@bot.command(name="alltimers")
async def lib(ctx):
    global timersKey
    for keys in timersKey:  # loop through all the timers and send message
        print(keys)
        list = timersKey.get(keys)
        timeLeft = int(list[0] - ((time.time() / 60) - list[1]))  # calculate time left
        await ctx.send(
            f"{keys.name} has {timeLeft} minutes to start playing {DEFAULT_GAME}"
        )
    # send message if there are no timers
    if timersKey == {}:
        await ctx.send("There are no timers")


# Create a task to check for timer end and send message (loops once a second)
@tasks.loop(seconds=1)
async def fun():
    global timersKey
    # SPOTIFY DISABLED
    # global playList
    # global playListOnTime
    # global STOKEN
    # global USER_ID
    # global refreshTimer
    global krillionWindow
    global krillionHistoryChecked
    global krillionHistoryRunning

    # Wipe Krillion scores when the 10PM Mountain window rolls over. Guarded on the
    # window key so this only touches the store once per day.
    if bot.is_ready():
        try:
            currentWindow = krillion.current_window_key()
            if currentWindow != krillionWindow:
                krillionWindow = currentWindow
                resetKrillionScores()
        except Exception as error:
            print(f"Krillion: daily reset failed: {error}")

    # Set up streaks on first start, and post the weekly rollup once Monday 10PM
    # Mountain has passed. Reading history takes seconds, so it runs off to the side
    # instead of holding up the timers below, and the flag keeps a slow run from
    # being started twice.
    if (
        bot.is_ready()
        and not krillionHistoryRunning
        and time.time() - krillionHistoryChecked > KRILLION_HISTORY_RETRY_SECONDS
    ):
        krillionHistoryChecked = time.time()
        krillionHistoryRunning = True
        bot.loop.create_task(krillionHistoryTasks())

    # Check all timers for end time
    # First pass: identify expired timers
    expired_timers = []
    for keys in timersKey:
        list = timersKey.get(keys)
        readyCheck = (time.time() / 60) - list[1]

        # if the timer is up, add to expired list
        if readyCheck >= list[0]:
            expired_timers.append(keys)
        else:
            print(readyCheck)

    # Second pass: process and remove expired timers
    for keys in expired_timers:
        list = timersKey.get(keys)
        print(keys.name + " is ready")
        timersKey.pop(keys)  # delete the dictionary value
        print(timersKey)
        channel = list[2]  # get context from dictionary
        await channel.send(
            f"{keys.mention} needs to start playing {DEFAULT_GAME} right fucking now"
        )  # send message

    # SPOTIFY DISABLED
    # #refresh access token every 50 minutes
    # if time.time() - refreshTimer > 3000:
    #     resp = refreshAuthorization(REFRESH_TOKEN,CLIENT_ID,CLIENT_SECRET)
    #     STOKEN = resp['access_token']
    #     refreshTimer = time.time()
    #     print("Token Refreshed")
    #
    # #check if spotify playlist should be restarted
    # playListOffTime = playListOnTime + 360
    # if (playListOffTime - (time.time()/60)) < 0:
    #     #remove playlist
    #     removePlaylist(STOKEN,playList)
    #
    #     #creat new
    #     # read playlists
    #     playlistResponse = get_userplaylist(STOKEN, USER_ID)
    #     items = playlistResponse['items']
    #     # Check if playlist already created
    #     playlistNames = []
    #     for keys in items:
    #         playlistNames.append(keys['name'])
    #         name = keys['name']
    #         if name == 'Weenie Bot Playlist':
    #             print(keys['id'])
    #             playList = keys['id']
    #
    #     print(playlistNames)
    #
    #     if 'Weenie Bot Playlist' in playlistNames:
    #         print('There is already a Play List')
    #         print(playList)
    #
    #     else:
    #         playList = create_playlist(STOKEN, USER_ID)
    #         print(playList)
    #
    #     playListOnTime = time.time() / 60


# Check playlist timer
# SPOTIFY DISABLED
# @bot.command(name='playlisttime')
# async def lib(ctx):
#     global playListOnTime
#
#     playListOffTime = playListOnTime + 360
#     timer = str((int(playListOffTime - time.time()/60)))
#     message = "The playlist has **" + timer + "** minutes before it self destructs"
#     await ctx.send(message)

# delete playlist restart timer
# SPOTIFY DISABLED
# @bot.command(name='restartPlaylistEverything')
# async def lib(ctx):
#     global playList
#     global STOKEN
#     global playListOnTime
#
#     #delete playlist
#     removePlaylist(STOKEN,playList)
#
#     #creat new
#     # read playlists
#     playlistResponse = get_userplaylist(STOKEN, USER_ID)
#     items = playlistResponse['items']
#     # Check if playlist already created
#     playlistNames = []
#
#     #check if there is already a playlist
#     for keys in items:
#         playlistNames.append(keys['name'])
#         name = keys['name']
#         if name == 'Weenie Bot Playlist':
#             print(keys['id'])
#             playList = keys['id']
#
#     print(playlistNames)
#
#     #make play list or not depending if there is a playlist already
#     if 'Weenie Bot Playlist' in playlistNames:
#         print('There is already a Play List')
#         print(playList)
#
#     else:
#         playList = create_playlist(STOKEN, USER_ID)
#         print(playList)
#
#     #reset the on time
#     playListOnTime = time.time() / 60
#     await ctx.send("Playlist Restarted")


# get playlist item details
# SPOTIFY DISABLED
# @bot.command(name = "songs")
# async def lib(ctx):
#     global playList
#     global STOKEN
#
#     #read playlist songs and artist and send on_message
#     response = playlist_songs(playList,STOKEN)
#     playlist_item = response['items']
#
#     #if items is empty then don't check for songs
#     if playlist_item == []:
#         await ctx.send("No Songs")
#     else:
#         for items in playlist_item:
#             artist = items['track']['album']['artists'][0]['name']
#             track = items['track']['name']
#
#             message = "**Track: **" + track + " **Artist: **" + artist
#             await ctx.send(message)
#             i +=1


# get playlist URL and send it in message
# SPOTIFY DISABLED
# @bot.command(name = 'playlist')
# async def lib(ctx):
#     global playList
#
#     #send the current playlist
#     message = "The current playlist is:  " + "https://open.spotify.com/playlist/" + playList
#     await ctx.send(message)


# Start poll command
@bot.command(name="poll")
async def lib(ctx):
    global pollCreator
    global pollStep
    global pollDict
    global pollPrompt

    if pollStep != 0:
        await ctx.send("Someone is already making a poll")
        return

    pollStep = 1  # Change the step of poll creation
    pollCreator = str(ctx.message.author)  # write who is creating poll
    pollStart = time.time() / 60
    pollEnd = pollStart + 60
    pollDict.update({pollCreator: [pollStart, pollEnd, ctx]})
    pollPrompt = await ctx.send(pollCreator + " please type a question")


# add song to spotify
# SPOTIFY DISABLED
# @bot.command(name='addsong')
# async def lib(ctx):
#     global STOKEN
#     global playList
#
#     me = ctx.message.content  # read message
#     me = me.lower()  # set to lower case
#
#     noCommand = str(me.replace('/addsong ', '')) #take off the command from the message
#     both = noCommand.split(', ') #plit the message into song and artist
#
#     print("song to search: " + both[0] + " " + both[1])
#
#     songToAdd = 0
#     if len(both) > 1: #check whether there is an song and an artist
#         print("Both the artist and song name we input")
#         song_name = both[0]
#         artist = both[1]
#         songToAdd = getURI(STOKEN,USER_ID,song_name,artist)
#
#         print("song to add: " + str(songToAdd))
#
#
#
#     else:
#         await ctx.send("Put a comma between the artist and the song")
#
#
#     if songToAdd == 0: #get song function outputs 0 if the song is not recognized ---> Check that
#         await ctx.send('This is not a song')
#     else:
#         print("adding song")
#         await ctx.send('Song Added: ')
#         AddSong(STOKEN,songToAdd,playList)


# paths would be better as relative and are dependent on box info - not robust but I'm lazy
@bot.command(aliases=["changegame", "changeGame", "switchgame", "switchGame"])
async def change_game(ctx, *args):
    valid_games = ["minecraft", "valheim"]

    invalid_game_message = f"invalid game; choose from one of {tuple(valid_games)}"
    if len(args) != 1:
        await ctx.send(invalid_game_message)
    chosen_game_name = args[0].lower()
    if chosen_game_name not in valid_games:
        await ctx.send(invalid_game_message)
        return

    await ctx.send("terminating running containers for other games")
    for game_name in valid_games:
        if game_name != chosen_game_name:
            subprocess.run(
                ["docker", "compose", "-f", f"/{game_name}/compose.yml", "down"]
            )
    await ctx.send(
        f"starting {chosen_game_name} container (give me like 5 minutes before trying to login...)"
    )
    subprocess.run(
        ["docker", "compose", "-f", f"/{chosen_game_name}/compose.yml", "up", "-d"]
    )


@bot.command(name="version")
async def version(ctx):
    started = STARTED_AT.astimezone(krillion.MOUNTAIN).strftime("%Y-%m-%d %H:%M:%S %Z")
    uptime = datetime.now(timezone.utc) - STARTED_AT
    hours, rem = divmod(int(uptime.total_seconds()), 3600)
    minutes, seconds = divmod(rem, 60)
    await ctx.send(
        f"Git: `{GIT_SHA}`\n"
        f"Commit: {GIT_MESSAGE}\n"
        f"Started: **{started}**\n"
        f"Uptime: **{hours}h {minutes}m {seconds}s**"
    )


# Remove a leaderboard the bot posted earlier, if it is still there
async def deleteKrillionBoard(board):
    if not board:
        return

    channel = bot.get_channel(board.get("channel_id"))
    if channel is None:
        return

    try:
        oldBoard = await channel.fetch_message(board.get("message_id"))
        await oldBoard.delete()
    except discord.HTTPException as error:
        print(f"Krillion: could not remove the previous leaderboard: {error}")


# Start a new day of scores. Yesterday's final leaderboard is deliberately left in
# the channel so the history of past scores survives.
def resetKrillionScores():
    if krillionStore.run_retention():
        print("Krillion: starting a new day of scores")


# Replace the running leaderboard with a freshly ranked one at the bottom of the channel
async def postKrillionBoard(channel, guildId, puzzle):
    entries = krillionStore.get_entries(guildId, puzzle)
    title, description, footer = krillion.build_leaderboard_content(puzzle, entries)

    board = discord.Embed(
        title=title, description=description, colour=discord.Colour(0x1B4F72)
    )
    board.set_footer(text=footer)

    await deleteKrillionBoard(krillionStore.get_board(guildId, puzzle))
    krillionStore.clear_board(guildId, puzzle)

    posted = await channel.send(
        embed=board, allowed_mentions=discord.AllowedMentions.none()
    )
    krillionStore.set_board(guildId, puzzle, channel.id, posted.id)


# Call out a new score. A failure here must not stop the leaderboard from updating.
async def announceKrillionScore(channel, name, score, streak):
    try:
        await channel.send(
            krillion.build_score_announcement(name, score, streak),
            allowed_mentions=discord.AllowedMentions.none(),
        )
    except discord.HTTPException as error:
        print(f"Krillion: could not announce the score: {error}")


# Take the score out of a shared result, announce it, refresh the board, then remove
# the original share so the channel only keeps the announcements and the scorecard.
async def handleKrillionScore(message, result):
    resetKrillionScores()

    author = message.author
    krillionStore.record_score(
        message.guild.id,
        author.id,
        author.display_name,
        result["puzzle"],
        result["score"],
        result["emojis"],
    )

    # Announced before the board goes up so the leaderboard stays at the bottom
    streak = krillionStore.record_streak(message.guild.id, author.id, result["puzzle"])
    if streak is not None:
        await announceKrillionScore(
            message.channel, author.display_name, result["score"], streak
        )

    await postKrillionBoard(message.channel, message.guild.id, result["puzzle"])

    try:
        await message.delete()
    except discord.HTTPException as error:
        print(f"Krillion: could not remove the shared result: {error}")


# Weekly leaderboards go wherever the daily ones went
def resolveKrillionChannel(guild):
    channelId = krillionStore.get_meta(guild.id, "last_board_channel_id")
    if channelId is None:
        return None

    channel = guild.get_channel(channelId)
    if channel is None:
        return None

    allowed = channel.permissions_for(guild.me)
    if not (allowed.read_message_history and allowed.send_messages):
        return None

    return channel


def readableKrillionChannels(guild):
    return [
        channel
        for channel in guild.text_channels
        if channel.permissions_for(guild.me).read_message_history
    ]


# Names on an old board are plain text, so match them back to members where we can
# and let anyone ambiguous stay keyed by the name itself
def krillionNameLookup(guild):
    lookup = {}
    for member in guild.members:
        for name in {member.display_name, member.name}:
            key = name.casefold()
            lookup[key] = None if key in lookup and lookup[key] != member.id else member.id
    return lookup


# Read leaderboards back out of a channel. The shares themselves were deleted as they
# were counted, so these embeds are the only surviving scores.
async def readKrillionBoards(channel, lookup, after=None, before=None):
    async for message in channel.history(limit=None, after=after, before=before):
        if message.author.id != bot.user.id or not message.embeds:
            continue

        embed = message.embeds[0]
        title = embed.title if embed.title is not discord.Embed.Empty else None
        description = (
            embed.description
            if embed.description is not discord.Embed.Empty
            else None
        )

        board = krillion.parse_board_embed(title, description)
        if board is None:
            continue

        for entry in board["entries"]:
            entry["user_id"] = lookup.get(entry["name"].casefold())

        board["posted_at"] = message.created_at.replace(tzinfo=timezone.utc).timestamp()
        yield board


async def collectKrillionWeek(guild, start, end):
    channel = resolveKrillionChannel(guild)
    channels = [channel] if channel else readableKrillionChannels(guild)

    # discord.py 1.x hands back naive UTC timestamps and wants them for the bounds,
    # which also keeps the fetch paging over just this week instead of all history
    after = start.astimezone(timezone.utc).replace(tzinfo=None)
    before = end.astimezone(timezone.utc).replace(tzinfo=None)

    lookup = krillionNameLookup(guild)
    boards = []

    for target in channels:
        try:
            async for board in readKrillionBoards(target, lookup, after, before):
                boards.append(board)
        except discord.HTTPException as error:
            print(f"Krillion: could not read #{target.name} history: {error}")

    return boards


async def postKrillionWeekly(guild, weekKey, channel=None, skipEmpty=False):
    start, end, label = krillion.week_bounds(weekKey)

    channel = channel or resolveKrillionChannel(guild)
    if channel is None:
        print(f"Krillion: no channel to post the weekly rollup in for {guild.name}")
        return False

    boards = await collectKrillionWeek(guild, start, end)
    stats, puzzles, truncated = krillion.aggregate_week(boards)
    rows = krillion.weekly_leaderboard(stats, puzzles)

    if skipEmpty and not rows:
        print(f"Krillion: no scores in {label} for {guild.name}, skipping the rollup")
        return True

    title, description, footer = krillion.build_weekly_content(
        label, rows, puzzles, truncated
    )

    report = discord.Embed(
        title=title, description=description, colour=discord.Colour(0x1B4F72)
    )
    report.set_footer(text=footer)

    await channel.send(embed=report, allowed_mentions=discord.AllowedMentions.none())
    return True


# Post each guild's rollup once the Monday 10PM Mountain boundary passes. The week
# is recorded on disk rather than in memory, so a bot that was down at 10PM still
# posts when it comes back and never posts the same week twice.
async def krillionWeekly():
    try:
        weekKey = krillion.weekly_window_key()

        for guild in bot.guilds:
            seen = krillionStore.get_meta(guild.id, "weekly_last_posted")
            if seen == weekKey:
                continue

            # A guild we have never tracked starts caught up, so a fresh or replaced
            # store cannot replay a rollup that already went out
            if seen is None:
                krillionStore.set_meta(guild.id, "weekly_last_posted", weekKey)
                print(f"Krillion: weekly rollup for {guild.name} starts after {weekKey}")
                continue

            # Without a remembered board channel the bot has never posted a
            # leaderboard here, so there is nothing to total up
            if resolveKrillionChannel(guild) is None:
                krillionStore.set_meta(guild.id, "weekly_last_posted", weekKey)
                continue

            if await postKrillionWeekly(guild, weekKey, skipEmpty=True):
                krillionStore.set_meta(guild.id, "weekly_last_posted", weekKey)
    except Exception as error:
        print(f"Krillion: weekly rollup failed: {error}")


# Seed a guild's streaks from its old leaderboards and introduce them, once ever. The
# guild is only marked done after the message goes out, so any failure is retried.
async def setUpKrillionStreaks(guild):
    if krillionStore.get_meta(guild.id, "streaks_introduced"):
        return

    # No leaderboard has been posted here yet, so there is nowhere to introduce streaks
    channel = resolveKrillionChannel(guild)
    if channel is None:
        return

    lookup = krillionNameLookup(guild)
    boards = [board async for board in readKrillionBoards(channel, lookup)]
    krillionStore.merge_streak_history(guild.id, krillion.puzzles_by_player(boards))

    rows = []
    today = krillion.expected_puzzle(boards)
    for userId, length in krillionStore.active_streaks(guild.id, today).items():
        member = guild.get_member(int(userId))
        if member is not None:
            rows.append({"name": member.display_name, "length": length})

    title, description, footer = krillion.build_streaks_content(rows)
    intro = discord.Embed(
        title=title, description=description, colour=discord.Colour(0x1B4F72)
    )
    intro.set_footer(text=footer)

    await channel.send(embed=intro, allowed_mentions=discord.AllowedMentions.none())
    krillionStore.set_meta(guild.id, "streaks_introduced", True)


async def krillionHistoryTasks():
    global krillionHistoryRunning

    try:
        for guild in bot.guilds:
            try:
                await setUpKrillionStreaks(guild)
            except Exception as error:
                print(f"Krillion: streak setup failed for {guild.name}: {error}")

        await krillionWeekly()
    finally:
        krillionHistoryRunning = False


# Post a weekly rollup on demand, counting back whole weeks from the current one
@bot.command(name="krillionweek")
async def krillionweek(ctx, weeksBack: int = 0):
    if ctx.guild is None:
        await ctx.send("Krillion rollups only work in a server")
        return

    if weeksBack < 0:
        await ctx.send("That week has not happened yet")
        return

    weekKey = krillion.shift_week(krillion.weekly_window_key(), weeksBack)

    async with ctx.typing():
        posted = await postKrillionWeekly(ctx.guild, weekKey, channel=ctx.channel)

    if not posted:
        await ctx.send("Could not build that weekly Krillion rollup")


@bot.event
async def on_message(message):
    global pollCreator
    global pollDict
    global pollStep
    global pollPrompt
    global charResp
    global fullResponse
    global emojiResponse

    # Krillion scores are claimed before the poll flow so a shared result is never
    # mistaken for a poll question
    if not message.author.bot and message.guild is not None:
        krillionResult = krillion.parse_krillion_message(message.content)
        if krillionResult is not None:
            await handleKrillionScore(message, krillionResult)
            return

    if str(message.author) == pollCreator:
        if pollStep == 1:
            (pollDict[pollCreator]).append(str(message.content))
            await message.delete()
            if pollPrompt:
                await pollPrompt.delete()
            pollPrompt = await message.channel.send(
                "Type the responses separated by commas (up to 20)"
            )
            pollStep = 2
            await bot.process_commands(message)
            return
        if pollStep == 2:
            splitResponse = str(message.content).split(",")
            if len(splitResponse) > 20:
                await message.delete()
                if pollPrompt:
                    await pollPrompt.delete()
                pollPrompt = await message.channel.send(
                    "Polls can have at most 20 options. Type the responses separated by commas (up to 20)"
                )
                await bot.process_commands(message)
                return

            (pollDict[pollCreator]).append(str(message.content))
            list = pollDict.get(pollCreator)
            # send the poll message
            print(list)
            question = list[3]
            print(splitResponse)

            fullResponse = "**" + question + "** \n"
            n = 0

            for i in splitResponse:
                emojiResponse.append(":regional_indicator_" + charResp + ":")

                charResp = ord(charResp[0]) + 1
                charResp = str(chr(charResp))
                fullResponse = (
                    fullResponse + splitResponse[n] + ": " + emojiResponse[n] + "\n"
                )
                n += 1

            await message.delete()
            if pollPrompt:
                await pollPrompt.delete()
                pollPrompt = None
            msg = await message.channel.send(fullResponse)
            y = 0
            for i in splitResponse:
                await msg.add_reaction(
                    emojiLetters[y]
                )  # need to figure out this unicode thing
                y += 1

            pollStep = 0

    else:
        await bot.process_commands(message)
        return

    await bot.process_commands(message)


# Start bot Start functions
fun.start()  # start looping the timer function
bot.run(TOKEN)  # run bot
