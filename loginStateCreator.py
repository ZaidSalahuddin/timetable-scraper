import asyncio
import os
from time import sleep
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from datetime import datetime

DEBUG_PATH = "./debug/login_debugging"

"""
this creates a json file for the login
run the file, and then log in to save the cookies
"""
async def manual_login():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # headless=False to see the UI
        context = await browser.new_context()
        page = await context.new_page()

        # Go to the login page
        await page.goto("https://hokiespa.vt.edu")  # or the URL where login is triggered

        print("Please log in manually, then press Enter here...")
        input()

        # Save storage state (cookies, local storage, etc.)
        await context.storage_state(path="vt_login_state.json")
        print("Login session saved.")
        await browser.close()

async def auto_login():
    load_dotenv()
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False, slow_mo=1000, args=["--disable-features=WebAuthenticationUseNativeWinApi"])  # headless=False to see the UI
        context = await browser.new_context()
        page = await context.new_page()
        page.set_default_timeout(0)

        # Go to the login page
        await page.goto("https://hokiespa.vt.edu")  # or the URL where login is triggered

        username = os.getenv("VT_USERNAME")
        password = os.getenv("VT_PASSWORD")
        print(f"username is {username}")
        print("Password loaded:", password is not None)
        
        await page.fill('input[name="j_username"]', username)
        await page.fill('input[name="j_password"]', password)
        
        await page.click('button[name="_eventId_proceed"]')
        
        # code = await page.inner_text('span.code-text')
        
        # print(f"code is: {code}")
        
        await resolve_duo(page)
        
        # monitor_task = asyncio.create_task(monitor_html(page))

        # try:
        #     await asyncio.to_thread(input, "Press Enter when finished...")
        # finally:
        #     monitor_task.cancel()

        #     try:
        #         await monitor_task
        #     except asyncio.CancelledError:
        #         pass
        await page.click('text=Timetable of Classes')
        
        await context.storage_state(path="vt_login_state.json")
        print("Login session saved.")
        await browser.close()

"""
Helper function to resolve the instances where duo takes you through a bunch of options
"""
async def resolve_duo(page): # the temporarry discord object later on
    previous_state = None
    timeout = 180
    start = asyncio.get_running_loop().time()

    while True:
        if asyncio.get_running_loop().time() - start > timeout:
            raise TimeoutError("Duo authentication timed out")

        # Identify current state
        state = await get_duo_state(page)
        missCounter = 0
        
        # Only perform an action when the state changes
        if state != previous_state:
            print(f"Duo state: {state}")

            if state == "SECURITY_CHECK":
                # fine to wait
                pass

            elif state == "DUO_PUSH":
                # Notify admin to manually approve
                print("NOTIFYING ADMING")
                
            elif state == "DUO_CODE":
                # Prompt admin to complete verification
                code = await page.locator("span.code-text").inner_text(timeout=5000)
                # send a message to user about the code
                print(f"CODE IS {code}")

            elif state == "SELECT_OPTION":
                # Handle authentication method selection
                await page.click('button:has-text("Duo")', timeout=5000)

            elif state == "DEVICE_CONFIRMATION":
                # Request device trust confirmation
                await page.click('button:has-text("Yes, this is my device")')

            elif state == "SUCCESS":
                # wait, were alsmot there
                pass

            elif state == "HOKIE_SPA":
                # we good
                return True

            elif state == "UNKNOWN":
                print("Unrecognized Duo page")
                # check if another option can be selected, 
                # if yes, choose duo if not then we might be boned
                button = page.locator('button:has-text("Other options")')
                if await button.is_visible():
                    await button.click(timeout=5000)
                else:
                    missCounter += 1
                    if missCounter > 100:
                        return False
                # if no option to click, try a few more times and return fail, get the page to the previous page

            previous_state = state

        await asyncio.sleep(0.5)

"""
Helper function that takes in a page and checks which duo state it is in
"""
async def get_duo_state(page):
    states = {
        "SECURITY_CHECK": "Checking the security of your device",
        "DUO_PUSH": "Check for a Duo Push",
        "DUO_CODE": "Enter code in Duo Mobile",
        "SELECT_OPTION": "Select an option to log in",
        "DEVICE_CONFIRMATION": "Is this your device?",
        "SUCCESS": "Success!",
        "HOKIE_SPA": "Virginia Tech Information System"
    }

    for state, heading in states.items():
        if await page.locator(f'h1:has-text("{heading}")').is_visible():
            return state

    return "UNKNOWN"

async def save_html(page, filename="debug"):
    os.makedirs(DEBUG_PATH, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = os.path.join(DEBUG_PATH, f"{filename}_{timestamp}.html")

    html = await page.content()

    with open(path, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"HTML saved to {path}")

async def monitor_html(page):
    previous_html = None

    while not page.is_closed():
        try:
            current_html = await page.content()

            if current_html != previous_html:
                await save_html(page, "login")
                previous_html = current_html

        except Exception as e:
            print(f"Monitor error: {e}")

        await asyncio.sleep(0.5)


asyncio.run(auto_login())
#asyncio.run(manual_login())