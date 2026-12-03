import asyncio
import os
from time import sleep
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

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

        username = 'zaidsalahuddin' #os.getenv("USERNAME")
        password = os.getenv("PASSWORD")
        print(f"username is {username}")
        print("Password loaded:", password is not None)
        
        await page.fill('input[name="j_username"]', username)
        await page.fill('input[name="j_password"]', password)
        
        await page.click('button[name="_eventId_proceed"]')
        
        # code = await page.inner_text('span.code-text')
        
        # print(f"code is: {code}")
        
        input()
        print("grabbing page...")
        html = await page.content()

        with open("page.html", "w", encoding="utf-8") as f:
            f.write(html)
        input()
        
        # check that we are on the right 2fa
        # multiple cases, cases we want are either duo code or duo push
        # case where it is not on duo code:
        
        # then do the yes this is my device
        
        # Save storage state (cookies, local storage, etc.)
        await context.storage_state(path="vt_login_state.json")
        print("Login session saved.")
        await browser.close()
        
# asyncio.run(auto_login())
asyncio.run(manual_login())