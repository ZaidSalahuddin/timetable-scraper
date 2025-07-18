import asyncio
import os
from dotenv import load_dotenv
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

"""
this creates a json file for the login
run the file, and then log in to save the cookies
"""
async def manualLogin():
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
        
asyncio.run(manualLogin())