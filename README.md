# VT Course Seat Tracker

A bot I made to watch full classes and VT and notify when seats open. 

Give it a CRN and it checks the Timetable of Classes on a timer. When a class goes from zero open seats to at least one, it notifies everyone tracking it. It only sends alerts; it does not register for classes. 

<sub>*uses discord since that was the easiest way to set up communication between users and the bot :/*</sub>

## How it works

| File | Purpose |
|---|---|
| `discordBot.py` | Discord commands, the update loop, and notifications |
| `TimetableManager.py` | Keeps track of users and classes, and saves them to disk |
| `scraper.py` | Drives a Chromium browser with Playwright and reads the timetable with Beautiful Soup |
| `loginStateCreator.py` | Logs in once and saves the session for the bot to use |
| `course.py`, `user.py` | Data classes |

## Setup

You need Python 3.11, a Virginia Tech account with Duo, and a [Discord bot](https://discord.com/developers/applications) with the **Message Content Intent** turned on.

**1. Install the dependencies**

```
git clone https://github.com/ZaidSalahuddin/WebScraping.git
cd WebScraping
pip install discord.py playwright beautifulsoup4 python-dotenv
playwright install chromium
```

**2. Create a `.env` file in the project folder**

```
DISCORD_TOKEN=your-bot-token
ADMIN_USER_ID=your-discord-user-id
MAIN_CHANNEL_ID=channel-id-for-alerts
LOGIN_STATE=vt_login_state.json

# Only needed for automatic login
VT_USERNAME=your-vt-username
VT_PASSWORD=your-vt-password
```

**3. Save a login session**
```
python loginStateCreator.py
```

By default this fills in your VT username and password, and you approve the Duo request yourself. To log in entirely by hand, swap which of the last two lines of `loginStateCreator.py` is commented out so that it runs `manual_login()`. You can then leave `VT_USERNAME` and `VT_PASSWORD` out of `.env`.

**4. Start the bot**

```
python discordBot.py
```

## Commands

Every command starts with `please`

| Command | What it does |
|---|---|
| `please track <CRN>` | Start tracking a class |
| `please remove <CRN>` | Stop tracking a class |
| `please list` | Show the classes you are tracking |
| `please ping` | Check that the bot is responding |
| `please status` | Show the bot's status |
| `please help` | Show the basic commands |

<details>
<summary>Admin commands</summary>

These only work for the user set in `ADMIN_USER_ID`.

| Command | What it does |
|---|---|
| `please pause` / `please resume` | Pause or resume checking |
| `please refresh <seconds>` | Change how often it checks (default 60, minimum 15) |
| `please relogin` | Log in again when the session has expired (only while paused) |
| `please restartloop` | Restart the update loop |
| `please tracku <CRN> <user ID>` | Track a class for someone else |
| `please removeu <CRN> <user ID>` | Stop tracking a class for someone else |
| `please dump` | Show all saved data |
| `please shutdown` | Save and shut down |

</details>

To prevent overloading the timetable, a refresh rate above 30 is reccomended, and usally enough for the purpose of class registration. Please set the refresh rate responisbly :))