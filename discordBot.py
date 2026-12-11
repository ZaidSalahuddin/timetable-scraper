# TODO implement helpmore
# TODO implement pasting in the login key
# TODO try to make the key refresh automatic, or as laptopless as possible
# TODO implement html saving when error happens, make the bot send that as an image or something
import os

from scraper import InvalidCookies
import discord
from discord.ext import commands
from discord.ext import tasks
from dotenv import load_dotenv
from TimetableManager import TimetableManager
from datetime import datetime
import asyncio
import io
import json
import logging # take care of logging later i guess
load_dotenv()

TOKEN = os.getenv('DISCORD_TOKEN')
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID"))
MAIN_CHANNEL_ID = int(os.getenv("MAIN_CHANNEL_ID"))

REFRESH_RATE = 60
PAUSED = False
LAST_LOOP_TIME = 0

# the bot intents
intents = discord.Intents.default()
intents.message_content = True 

bot = commands.Bot(intents=intents, command_prefix='please ', help_command=None) # because we are polite around here type shit
tt = TimetableManager() # tt

runtimeStart = datetime.now()

@bot.event
async def on_ready():
    print(f'{bot.user.name} has connected to Discord!')
    
    channel = bot.get_channel(MAIN_CHANNEL_ID)
    await channel.send("dispenser goin up")
    tt.read_data()
    updateCourses.start()
    
@bot.command(name="help", help = "default help message")
async def help_command(ctx):
    await ctx.send(
        "**Available Commands**\n"
        "```\n"
        "please track <CRN> - Track a course"
        "\nplease remove <CRN> - Stop tracking\n"
        "please list - Show tracked courses\n"
        "please helpmore - show a more verbose help menu\n"
        "```"
    )

"""
this also for funzies ish, just to notify when the bot is up/down
"""
@bot.command(name='shutdown', help='shuts the bot down')
async def shutdown(ctx):
    if ctx.author.id != ADMIN_USER_ID: 
        await ctx.send("nope")
        return
    tt.save_data()
    tt.scraper.quit_browser()
    channel = bot.get_channel(MAIN_CHANNEL_ID) 
    await channel.send("dispenser down")
    await bot.close()
    exit()
    
"""
pauses bot refresh operation
"""
@bot.command(name='pause', help='pauses bot refresh operation')
async def pause(ctx):
    global PAUSED
    if ctx.author.id != ADMIN_USER_ID: 
        await ctx.send("nope")
        return
    print("Dispenser paused")
    tt.scraper.quit_browser()
    PAUSED = True
    channel = bot.get_channel(MAIN_CHANNEL_ID)
    await channel.send("dispenser paused")

"""
resumes bot refresh operation
"""
@bot.command(name='resume', help='resumes bot refresh operation')
async def resume(ctx):
    global PAUSED
    if ctx.author.id != ADMIN_USER_ID: 
        await ctx.send("nope")
        return
    print("dispenser resumed")
    PAUSED = False
    channel = bot.get_channel(MAIN_CHANNEL_ID)
    await channel.send("buildin a dispenser")

        
"""
this one for funzies icl
"""
@bot.event
async def on_message(message):
    if message.author == bot.user:
        return
    
    if message.content.lower() == 'yo':
        print(f"Recived message {message.content} from {message.author.name}, hitting them with the classic gurt")
        await message.channel.send("gurt")
        return
    
    if message.content.lower() == 'gurt':
        print(f"Recived message {message.content} from {message.author.name}, hitting them with the classic yo")
        await message.channel.send("yo")
        return
    
    if message.content.lower() == 'ay':
        print(f"Recived message {message.content} from {message.author.name}, hitting them with the classic oli")
        await message.channel.send("oli")
        return
    
    if message.content.lower() == 'thank you' or message.content.lower() == "thanks":
        print(f"Recived message {message.content} from {message.author.name}, being polite")
        await message.channel.send("much obliged")
        return
    
    if message.content.lower() == "thank":
        print(f"Recived message {message.content} from {message.author.name}, being pol")
        await message.channel.send("welc")
        return
    
    if message.content.lower() == 'sybau' or message.content.lower() == 'sygau':
        print(f"Recived message {message.content} from {message.author.name}, ts pmo bruh")
        await message.channel.send('🥀🥀🥀')
        return
    
    await bot.process_commands(message)

"""
this also for funzies ish, just to notify when the bot is up/down
"""
@bot.command(help='Ping the bot!')
async def ping(ctx):
    print(f"recieved ping from {ctx.author.name} (userid: {ctx.author.id}), returining pong!")
    await ctx.send("pong!")

"""
adds a class to be tracked
"""
@bot.command(name='track', help='Track a class with the crn (please track <crn>)')
async def track(ctx, crn):
    print(f"recieved track request from {ctx.author.name} (userid: {ctx.author.id}), validating crn ({crn})")
    # validate the crn
    if len(crn) != 5 or not crn.isdigit():
        print(f"invalid crn")
        await ctx.send(f'"{crn}" is not a valid crn man')
        return
    
    id = ctx.author.id
    print(f"crn {crn} validated, searching for user {id}")
    # check if the user exists in the manager
    user = tt.contains_user(id)
    if not user:
        # if it doesnt then create a new user to fit and then get that user
        tt.new_user(username=ctx.author.name, id=id)
        user = tt.contains_user(id)
        print(f"User doesnt exist, creating new user {id}")

    # check if the course exists 
    print(f"Searching for course in watchlist")
    course = tt.contains_course(crn)
    if not course:
        print(f"Course doesnt exist in watchlist, scraping for course")
        # if it dont exits call up the scraper to create that course object
        # repeat this like multiple times becasue sometimes it fails for somereason
        for i in range(5):
            course = await tt.add_course(crn)
            # IF that doesnt work, then the course dont exist gang 🥀🥀🥀
            if course is None or not course.crn:
                if i <= 3:
                    print(f"failed to find course on attempt {i}, trying again")
                    continue
                await ctx.send(f"failed to find crn {crn} for the {TimetableManager.TERM_YEAR_NAME} term; either there is an issue with the timetable, or it doesnt exist. if {crn} is valid, try running the command again a couple times")
                await tt.save_screenshot(f"crn_{crn}") # save debug screenshot
                await tt.save_html(f"crn_{crn}") # debug html
                return 
            else:
                break
    # now that we have the course, add the course to the user
    print(f"Course found, adding user to course")
    print(course)
    user.add_course(course)
    await ctx.send(f"Now tracking {course.course}, {course.title} (crn: {course.crn}) for <@{id}>")

"""
adds a class to be tracked by a user
"""
@bot.command(name='tracku', help='Track a class with the crn (please track <crn>)')
async def tracku(ctx, crn, userid):
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("nope")
        return
    
    print(f"recieved track request from admin for {userid}, validating crn ({crn})")
    # validate the crn
    if len(crn) != 5 or not crn.isdigit():
        print(f"invalid crn")
        await ctx.send(f'"{crn}" is not a valid crn man')
        return
    
    id = userid
    print(f"crn {crn} validated, searching for user {id}")
    # check if the user exists in the manager
    user = tt.contains_user(id)
    if user is None or not user:
        # if it doesnt then create a new user to fit and then get that user
        tt.new_user(username=bot.get_user(id), id=id)
        user = tt.contains_user(id)
        print(f"User doesnt exist, creating new user {id}")

    # check if the course exists 
    print(f"Searching for course in watchlist")
    course = tt.contains_course(crn)
    if not course:
        print(f"Course doesnt exist in watchlist, scraping for course")
        # if it dont exits call up the scraper to create that course object
        # repeat this like multiple times becasue sometimes it fails for somereason
        for i in range(5):
            course = await tt.add_course(crn)
            # IF that doesnt work, then the course dont exist gang 🥀🥀🥀
            if not course.crn:
                if i <= 3:
                    print(f"failed to find course on attempt {i}, trying again")
                    continue
                await ctx.send(f"failed to find crn {crn} for the {TimetableManager.TERM_YEAR_NAME} term; either there is an issue with the timetable, or it doesnt exist. if {crn} is valid, try running the command again a couple times")
                return 
            else:
                break
    # now that we have the course, add the course to the user
    print(f"Course found, adding user to course")
    print(course)
    user.add_course(course)
    await ctx.send(f"Now tracking {course.course}, {course.title} (crn: {course.crn}) for <@{id}>")   

"""
removes a class from a users watchlist
"""
@bot.command(name='remove', help='Stop tracking a class (please remove <crn>)')
async def remove(ctx, crn):
    id = ctx.author.id
    if len(crn) > 5 or len(crn) < 5 or not crn.isdigit():
        print(f"invalid crn")
        await ctx.send(f'"{crn}" is not a valid crn man')
        return
    
    # check if the user exists in the manager
    user = tt.contains_user(id)
    if not user:
        # if it doesnt then tell them that
        await ctx.send("you arnt tracking any coruses")
        return
    
    course = user.remove_course(crn)
    if not course:
        await ctx.send("you wernt tracking that course in the first place")
        return
    
    # message the user that the course was sucessfully removed
    await ctx.send(f"<@{id}> sucessfully stopped tracking {course.course}, {course.title} (crn: {course.crn})")

"""
removes a class from a users watchlist
"""
@bot.command(name='removeu', help='Stop tracking a class (please remove <crn>)')
async def remove(ctx, crn, userid):
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("nope")
        return
    
    id = userid
    if len(crn) > 5 or len(crn) < 5 or not crn.isdigit():
        print(f"invalid crn")
        await ctx.send(f'"{crn}" is not a valid crn man')
        return
    
    # check if the user exists in the manager
    user = tt.contains_user(id)
    if not user:
        # if it doesnt then tell them that
        await ctx.send(f"user {id} isnt tracking any coruses")
        return
    
    course = user.remove_course(crn)
    if not course:
        await ctx.send(f"user {id} wasnt tracking that course in the first place")
        return
    
    # message the user that the course was sucessfully removed
    await ctx.send(f"<@{id}> sucessfully stopped tracking {course.course}, {course.title} (crn: {course.crn})")
    
"""
list all the classes a person is tracking
"""
@bot.command(name='list', help='List all the classes you are tracking')
async def list(ctx):
    id = ctx.author.id
    # check if the user exists in the manager
    user = tt.contains_user(id)
    if not user:
        # if it doesnt then tell them that
        await ctx.send("you arnt tracking any coruses")
        return
    message = ""
    for course in user.watchlist:
        message += f"{course.crn} - {course.course} | Days: {course.days}, {course.begin} - {course.end} | {course.title}, Instructor: {course.instructor}, Capacity: {course.capacity}, Seats Open:{course.seatsLeft} \n\n"
    
    await ctx.send(f"yo <@{id}> you are tracking {len(user.watchlist)} classes: \n```{message}```")

"""
similar to the list function, but helps track other users
"""
@bot.command(name='listu', help='List all the classes a user is tracking (please listuser <userid>)')
async def listuser(ctx, userid):
    # check if the user exists in the manager
    user = tt.contains_user(userid)
    if not user:
        # if it doesnt then tell them that
        await ctx.send(f"user {userid} arnt tracking any coruses")
        return
    message = ""
    for course in user.watchlist:
        message += f"{course.crn} - {course.course} | Days: {course.days}, {course.begin} - {course.end} | {course.title}, Instructor: {course.instructor}, Capacity: {course.capacity}, Seats Open:{course.seatsLeft} \n\n"

    await ctx.send(f"user {userid} is tracking {len(user.watchlist)} classes: \n```{message}```")

"""
user messages to change how they get notified (channels, dms, both)
"""
@bot.command(name='toggle', help='toggles the dm/channel function (please toggle <dm/channel> <on/off>)')
async def toggle(ctx, arg, mode=None):
    id = ctx.author.id
    user = tt.contains_user(id)
    # validate the args and shit
    if not user:
        await ctx.send("you arnt tracking any courses")
        return
    if arg.lower() not in ("dm", "channel"):
        await ctx.send("invalid argument: please input either dm or channel")
        return
    # for the mode argument, if it isnt on or off, then just make it toggle
    if mode == None or mode.lower() not in ("on", "off"):
        if arg.lower() == "dm":
            user.notifDM = not user.notifDM
            if user.notifDM:
                await ctx.send(f"Notifications through DMs toggled ON")
            else:
                await ctx.send(f"Notifications thhrough DMs toggled OFF")
            return
        else:
            user.notifChannel = not user.notifChannel
            if user.notifDM:
                await ctx.send(f"Notifications through the channel toggled ON")
            else:
                await ctx.send(f"Notifications through the channel toggled OFF")
            return
    
    # now if the argument is on or off, then switch it to that
    if arg.lower() == "dm":
        if mode.lower() == "on":
            user.notifDM = True
            await ctx.send(f"Notifications through DMs turned ON")
        else:
            user.notifDM = False
            await ctx.send(f"Notifications through DMs turned OFF")
        return
    else:
        if mode.lower() == "on":
            user.notifChannel = True
            await ctx.send(f"Notifications through the channel turned ON")
        else:
            user.notifChannel = False
            await ctx.send(f"Notifications through the channel turned OFF")
        return
    
"""
change the refresh time of the updated courses
"""
@bot.command(name='refresh', help='set the bot refresh rate')
async def refresh(ctx, refreshRate):
    if ctx.author.id != ADMIN_USER_ID: 
        await ctx.send("nope")
        return
    refreshRate = int(refreshRate)
    if refreshRate < 15:
        await ctx.send("Refresh rate too fast! please try a higher number")
        return
    
    global REFRESH_RATE
    REFRESH_RATE = refreshRate
    updateCourses.change_interval(seconds=REFRESH_RATE)
    await ctx.send(f"Refresh rate set to {refreshRate} seconds!")
    print(f"refresh rate updated to {refreshRate}")

@bot.command(name='relogin', help='toggles the dm/channel function (please toggle <dm/channel> <on/off>)')
async def relogin(ctx):
    await ctx.send("Starting relogin process...")
    if ctx.author.id != ADMIN_USER_ID:
        return
    # check if we even need to relogin, ie if bot is paused
    if not PAUSED:
        return
    # call auto login function from timetable
    passed = await tt.scraper.relogin(message_admin)
    # tt.auto_login()
    # recieve code from timetable
    # send verification message to admin user
    
    # resume operation
    if passed: 
        await message_admin("Auto-relogin passed, resuming operation")
        print("loop restart requestied")
        await tt.scraper.quit_browser()
        await restart_update_loop(ctx=ctx)
    else:
        await message_admin("Auto-relogin failed, please fix errors")
    
async def message_admin(message):
    user = await bot.fetch_user(ADMIN_USER_ID)
    await user.send(f"{message}")

@bot.command(name="status", help="Shows the scraper status")
async def status(ctx):
    scraper = tt.scraper

    browser_active = (
        scraper.browser is not None
        and scraper.browser.is_connected()
    )

    page_active = (
        scraper.page is not None
        and not scraper.page.is_closed()
    )

    runtime = datetime.now() - runtimeStart

    await ctx.send(
        "**Scraper Status**\n"
        "```\n"
        f"Status: {'PAUSED' if PAUSED else 'RUNNING'}\n"
        f"Browser active: {browser_active}\n"
        f"Page active: {page_active}\n"
        f"Logged in (flag): {scraper.isLoggedIn}\n"
        f"Scraper busy: {scraper.lock.locked()}\n"
        f"Term: {tt.TERM_YEAR_NAME}\n"
        f"Term code: {scraper.termYear}\n"
        f"Refresh rate: {REFRESH_RATE} seconds\n"
        f"Tracked courses: {len(tt.watchlist)}\n"
        f"Tracking users: {len(tt.users)}\n"
        f"Failed refreshes: {scraper.dataFetchFailCount}\n"
        f"Last refresh: {LAST_LOOP_TIME or 'Not yet'}\n"
        f"Runtime: {str(runtime).split('.')[0]}\n"
        "```"
    )

@tasks.loop(seconds=REFRESH_RATE)
async def updateCourses():
    global PAUSED
    global LAST_LOOP_TIME
    try:
        start = datetime.now()
        if PAUSED:
            # print(f"Bot status paused at {start}; no-op")
            return
        
        print(f"{REFRESH_RATE} seconds passed, running refresh sequence at {start}")
        channel = bot.get_channel(MAIN_CHANNEL_ID)
        # TODO add a thing to catch a timeout error
        try:
            notifyList = await tt.refresh_data()
        except InvalidCookies as e:
            print("invalid cookies error")
            await channel.send(f"Cookies invalid, plese manually refresh the cookies.")
            await channel.send(f"<@{ADMIN_USER_ID}> NEED A DISPENSER HERE")
            PAUSED = True
            return

        endRefreshData = datetime.now() - start

        print(notifyList)
        if notifyList:
            print("Notify list exists, continue with notifying")
            # notify all of the users
            for id, notifChannel, notifDM, course, title, crn in notifyList:
                if notifChannel:
                    await channel.send(f"yo <@{id}>, a spot has opened in {course}, {title} (crn {crn})!")
                if notifDM:
                    try:
                        user = await bot.fetch_user(id)
                        await user.send(f"yo <@{id}>, a spot has opened in {course}, {title} (crn {crn})!")
                    except:
                        print("Could not send DM, probably got DMs off")
        else:
            print("Notify list does not exist")
        end = datetime.now()
        change = end - start
        totalRuntime = end - runtimeStart
        LAST_LOOP_TIME = end
        
        if len(tt.watchlist) != 0:
            print(f"refresh process took around {endRefreshData.total_seconds()/len(tt.watchlist)} seconds per course")
        print(f"Refresh sequence finished at {end.strftime('%Y-%m-%d %H:%M:%S')}, took {change.total_seconds()} seconds, bot running for {totalRuntime}")
    except Exception as e:
        print("update courses crashes, fix later, expetion:", e)
        tt.save_html()
        await channel.send(f"<@{ADMIN_USER_ID}> NEED A DISPENSER HERE")
        PAUSED = True
        return


# THIS STUFF NEEDS TO GET FIXED LATER LOWK ALL JUST QUICK CHATGPT FIXES
async def restart_update_loop(ctx):
    global PAUSED

    # Optional: unpause on restart (you can remove this if you want restart to keep pause state)
    # PAUSED = False
    await ctx.send("restarting update loop...")
    
    if updateCourses.is_running():
        updateCourses.cancel()
        await ctx.send("update loop stopped")
        print("loop stopped")
        # let the cancellation propagate
        await asyncio.sleep(0.1)

    # (Re)start if not already running
    if not updateCourses.is_running():
        updateCourses.start()
        print("loop resumed")
        await ctx.send("update loop resumed")

"""
restart the looop for testing stuff
"""
@bot.command(name='restartloop', help='Stops and restarts the refresh loop (admin only)')
async def restart_loop(ctx):
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("nope")
        return
    
    print("loop restart requestied")
    tt.scraper.quit_browser()
    await restart_update_loop(ctx=ctx)
    await ctx.send("refresh loop restarted")

"""
dumps all current bot data
"""
@bot.command(name='dump', help='dumps all bot data')
async def dump(ctx):
    if ctx.author.id != ADMIN_USER_ID:
        await ctx.send("nope")
        return
    
    print("data dump requested")
    data = tt.dump()
    payload = json.dumps(data, indent=2)
    
    # Inline if small enough
    if len(payload) < 1800:
        await ctx.send(f"```json\n{payload}\n```")
        return

    # Otherwise send as file
    buf = io.BytesIO(payload.encode("utf-8"))
    
    await ctx.send(f"bot is paused: {PAUSED}")
    await ctx.send(content=f"Data dump requested — users: {len(data['users'])}, courses: {len(data['courses'])}",file=discord.File(fp=buf, filename="timetableData.json"))
    

bot.run(TOKEN)