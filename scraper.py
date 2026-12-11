import os
import asyncio
from dotenv import load_dotenv
from datetime import datetime
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from course import Course

DEBUG_PATH = "./debug"

class Scraper:
    # im finding that running it in not headless mode works better?? i am also confused
    # it basically avoids the issue where it updates from 0 to 150 seats
    # unless there is a proper fix, wehn acrually running, going in not headless is prolly the move
    def __init__(self, default_term_year = "202701", headless=True, slow_mo=50):
        self.page = None
        self.browser = None
        self.context = None
        self.playwright = None
        self.headless = headless
        self.slow_mo = slow_mo
        self.isLoggedIn = False # flag for if the browser has been logged into or not
        self.lock = asyncio.Lock()
        self.dataFetchFailCount = 0 # how many times the program failed to get data, ie unreasonable
        self.termYear = default_term_year
    
    # TIMETABLE NAVIGATION FUNCTIONS
    
    # need a function to find a course in the first place
    # this one should take extra parameters
    """
    Finds and creates a course with the given crn number, assumed to be valid
    """
    async def find_course(self, crn):
        async with self.lock:
            try:
                await self.login_to_browser()
            except InvalidCookies as e:
                raise
            
            # finds the course details
            data = await self.submit_class_form(crn) # TODO MAKE THE TERM YEAR AN ENV VARIABLE
            # get the class info from said page, then idk
            
            # if no class was found then damn

            #if data["crn"] == None:
            #    return None
            if data == None or data[0] == None:
                return None
            print("HEEEEEEEEEEEERRRRRE IS THE DAATAAAA_________________________________")
            print(data)
            newCourse = Course(*data)
            print(newCourse)
            
            # TODO Make sure this works
            # WE ARE TRYING THIS INSTEAD
            # if the new course type is none then we return none as that
            # instead of validating the dictionary
            
            # await page.screenshot(path="test.png")
            
            # await self.browser.close()
            
            return newCourse
    
    """
    Runs the scraper on the given list of Courses, as well as updating the seats left in those courses
    """
    async def run_scraper(self, courseList):
        async with self.lock:
            
            try:
                await self.login_to_browser()
            except InvalidCookies as e:
                raise
                
            # for loop that loops thru the list of classes that need to be updated
            # i dont know why this keeps happening
            didMisreadHappen = 0
            for course in courseList:
                data = await self.submit_class_form(course.crn)
                if data == None or data[0] == None: # this might not be needed but in the off chance like something doesnt work out
                    continue
                oldSeats = course.seatsLeft
                newSeats = int(data[6])

                misread = course.updateSeats(newSeats)
                didMisreadHappen += misread

                if misread > 0:
                    print(f"Unreasonable: {course.crn}, {oldSeats} -> {newSeats}")
                    await self.save_html(f"unreasonable_{course.crn}")
                
                # get the class info from said page, then idk
            print(f"numer of unreasonables: {didMisreadHappen}")
            # if the data did get misread, check and increment it
            if didMisreadHappen > 0:
                self.dataFetchFailCount += 1
            else:
                self.dataFetchFailCount = 0

            if self.dataFetchFailCount >= 1:
                print("Too many misreads, restarting browser")
                # await self.restart_browser()
                self.dataFetchFailCount = 0
                raise InvalidCookies("Cookies Invalid, please refresh the login state")
                
            # await page.screenshot(path="test.png")
            
            # await self.browser.close()
            
    """
    Function that logs into the browser
    """
    async def login_to_browser(self):
        # check if the browser is alreaddy logged into/ needs logging in
        print("login check started")
        if self.isLoggedIn == True:
            browser_ready = self.browser is not None and self.browser.is_connected()
            page_ready = self.page is not None and not self.page.is_closed()
            if browser_ready and page_ready:
                timetable_header = await self.page.locator("h1, h2").filter(
                    has_text="Virginia Tech Timetable of Classes"
                ).count()
                if timetable_header:
                    print("still logged into browser")
                    return
            else:
                print("---- login check failed, need to log in again ----")
                await self.quit_browser()
            self.isLoggedIn = False
        # bottom lines have been replaced by a function and a loop?
        #browser = await p.chromium.launch(headless=True, slow_mo=50)
        #context = await browser.new_context(storage_state=os.getenv("LOGIN_STATE")) # load up the logged in state
        #self.page = await context.new_page()
        #await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
        counter = 0
        while(counter < 2):
            await self.set_up_browser(counter)
            print("preparing to go to the timetable page...")
            try:
                await self.resolve_login() # make sure we are on the timetable
                self.isLoggedIn = True
                break # we are done
            except InvalidCookies as e:
                await self.quit_browser()
                if (counter < 1):
                    print(f"login failed on attempt {counter}")
                    counter += 1
                else:
                    # await self.browser.close()
                    print("failed to get to timetable, probably invalid cookies, raising error")
                    raise
    
    """
    another helper function to help make remote refreshing of cookies possible
    login state: 0 for normal local file path, 1 for backup onedrive path, 2 for pass
    p: just the playwright object, it kinda needs this i think i forgot 
    """
    async def set_up_browser(self, loginState):
        print("setting up browser")
        if (loginState >= 2):
            print("tried both main and backup, both invalid need refresh")
            return
        
        # if the browser instance already exists, just use that one
        browser_ready = self.browser is not None and self.browser.is_connected()
        page_ready = self.page is not None and not self.page.is_closed()
        if (browser_ready and page_ready):
            return
        if (self.browser is not None):
            await self.quit_browser()
        
        print(f"using loginstate {loginState}")
        loginPath = os.getenv("LOGIN_STATE")
        if (loginState == 1):
            loginPath = os.getenv("BACKUP_LOGIN_STATE")
        
        if self.playwright is None:
            self.playwright = await async_playwright().start()
        
        self.browser = await self.playwright.chromium.launch(headless=self.headless, slow_mo=self.slow_mo)
        self.context = await self.browser.new_context(storage_state=loginPath) # load up the logged in state
        self.page = await self.context.new_page()
        await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
        return

    """
    Helper function to resolve the instances where hokie spa tells you to return to login page
    """
    async def resolve_login(self):
        tryCounter = 0
        # NEED AN EXTRA CHECK HERE TO ENSURE THAT IT IS ON THE TIMETABLE PAGE
        while not await self.header_contains("Virginia Tech Timetable of Classes"):
            if await self.header_contains("User Logout"): # checks if it is on the logout screen
                # wait for anchor to exist, then hit it
                await self.page.wait_for_selector('text=Return to Login', timeout=90000) 
                await self.page.click('text=Return to Login')
                await self.page.wait_for_load_state("load")
                # check if we are on the hokie spa main page
            elif await self.header_contains("Virginia Tech Information System"):
                # wait for anchor to exist, then hit the timetable button
                await self.page.wait_for_selector('text=Timetable of Classes', timeout=90000)
                await self.page.click('text=Timetable of Classes')
            elif await self.header_contains("Login to Virginia Tech"):
                # wait for anchor to exist, then hit the timetable button
                print("Cookie invalid; need to log back in")
                # call outo login here
                raise InvalidCookies("Cookies Invalid, please refresh the login state")
            else:
                if (tryCounter%10==0):
                    print("Not on the Log-out Page OR the hokie spa main page yet")
                tryCounter += 1
                if tryCounter%100 == 0:
                    print("too many tries, refreshing page _______________________________________")
                    await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
                    await self.page.wait_for_load_state("load")
        # end of check
        
    """
    Function to log into the hokie spa page, given the user is logged out
    assumes that the page is on the login page
    """
    async def auto_login(self):
        username = os.getenv("USERNAME")
        password = os.getenv("PASSWORD")
        await self.page.fill('input[name="j_username"]', username)
        await self.page.fill('input[name="j_password"]', password)
        
        await self.page.click('button[name="_eventId_proceed"]')
        
        # now wait for the 2fa
        
        # could be multiple cases, either its just a button or it gives a code
        # make bot read both of those
        
    
    """
    small helper function to check the headers for text
    """
    async def header_contains(self, target):
        tryCounter = 0
        try:
            for tag in ["h1", "h2"]:
                headers = await self.page.query_selector_all(tag)
                for header in headers:
                    text = await header.text_content()
                    if text and target.lower() in text.lower():
                        return True
        except Exception as e:        
            print(f"header_contains skipped due to Exception")    
            tryCounter += 1
            if tryCounter > 250:
                await self.restart_browser()
        return False

    """
    Inputs the form data to get to a specific class on the page
    
    Args:
        page (playwright.async_api.Page): The Playwright page instance.
        crn (str): string of the class crn
        termYear (str): The term year of the class, 

    Returns:
    """
    async def submit_class_form(self, crn):
        # fill in the options
        # Validate term year data, then input the term year data
        # if termYear == None:
        #     termYear = self._default_term_year()
        
        await self.page.select_option('select[name="TERMYEAR"]', self.termYear) # termyear
        
        # validate the crn, then input the crn data
        if len(crn) != 5: # not sure if i need to validate since i control the data but ehh
            return # also might need to check for cases where its letters being inputted, if i am going to validate
        
        await self.page.fill('input[name="crn"]', crn) # crn
        
        # TODO NEED A WAY TO TRACK ONLINE CLASSES AS WELL
        
        # submit the form data, then extract the class data from it
        await self.page.click('input[name="BTN_PRESSED"][value="FIND class sections"]') # submit the form
        
        html = await self.page.content()
        data = await self.extract_class_info()
        return data

    """
    Extracts the class info from the HTML page
    
    Returns:
        Class values as a tuple
    """
    async def extract_class_info(self):
        html = await self.page.content()        
        soup = BeautifulSoup(html, 'html.parser')
        
        try:
            table = soup.find('table', class_='dataentrytable')
            rows = table.find_all('tr')
            
            # extract headers
            #header_row = rows[0]
            #headers = [cell.get_text(strip=True).split("?")[0].strip() for cell in header_row.find_all('td')]
            # what if instead of extracting headers i js kinda forced it type shit
            headers = ['CRN', 'Course', 'Title', 'Schedule Type', 'Modality', 'Cr Hrs', 'Seats', 'Capacity', 'Instructor', 'Days', 'Begin', 'End', 'Location', 'Exam (Click on Exam Code)']
            
            # extract data
            data_row = rows[1]
            cells = data_row.find_all('td')
            values = [cell.get_text(strip=True) for cell in cells]
        except:
            # TODO add a fail counter here, that counts if things fail often enough, restart the browser
            headers = ['CRN', 'Course', 'Title', 'Schedule Type', 'Modality', 'Cr Hrs', 'Seats', 'Capacity', 'Instructor', 'Days', 'Begin', 'End', 'Location', 'Exam (Click on Exam Code)']
            values = [None] * 10
        finally:
            # lets make it a tuple
            # because when its full it has some extra text with it
            try:
                if values[6].startswith("Full"):
                    values[6] = values[6][4:]
            except:
                values[6] = "0"
            #print(course_info)
            return tuple(values)
        
    """
    Function that basically just quits the browser, when possible
    """
    async def quit_browser(self):
        if self.page is not None and not self.page.is_closed():
            await self.page.close()
        
        if self.context is not None:
            await self.context.close()
        
        if self.browser is not None and self.browser.is_connected():
            await self.browser.close()
        
        self.page = None
        self.context = None
        self.browser = None
        self.isLoggedIn = False
        
    """
    Function that quits then reopens the browser
    """
    async def restart_browser(self):
        await self.quit_browser()
        await self.login_to_browser()
    
    """
    function that relogs into the browser when called
    takes in channel to notify
    """
    async def relogin(self, message_admin):
        await self.set_up_browser(0)
        await self.page.goto("https://hokiespa.vt.edu")  # or the URL where login is triggered
        
        username = os.getenv("VT_USERNAME")
        password = os.getenv("VT_PASSWORD")
        print(f"username is {username}")
        print("Password loaded:", password is not None)
        
        await self.page.fill('input[name="j_username"]', username)
        await self.page.fill('input[name="j_password"]', password)
        
        await self.page.click('button[name="_eventId_proceed"]')
        
        # code = await page.inner_text('span.code-text')
        
        # print(f"code is: {code}")
        
        passed = await self.resolve_duo(message_admin)
        
        if passed:
            await self.page.click('text=Timetable of Classes')
            
            await self.context.storage_state(path="vt_login_state.json")
            print("Login session saved.")
            return True
        else:
            return False
    
    """
    Helper function to resolve the instances where duo takes you through a bunch of options
    """
    async def resolve_duo(self, message_admin): # the temporarry discord object later on
        previous_state = None
        timeout = 180
        start = asyncio.get_running_loop().time()

        while True:
            if asyncio.get_running_loop().time() - start > timeout:
                raise TimeoutError("Duo authentication timed out")

            # Identify current state
            state = await self.get_duo_state()
            missCounter = 0
            
            # Only perform an action when the state changes
            if state != previous_state:
                print(f"Duo state: {state}")

                if state == "SECURITY_CHECK":
                    # fine to wait
                    pass

                elif state == "DUO_PUSH":
                    # Notify admin to manually approve
                    await message_admin("Duo push sent, check duo app")
                    
                elif state == "DUO_CODE":
                    # Prompt admin to complete verification
                    code = await self.page.locator("span.code-text").inner_text(timeout=5000)
                    # send a message to user about the code
                    await message_admin("Duo code is")
                    await message_admin(f"{code}")

                elif state == "SELECT_OPTION":
                    # Handle authentication method selection
                    await self.page.click('button:has-text("Duo")', timeout=5000)

                elif state == "DEVICE_CONFIRMATION":
                    # Request device trust confirmation
                    await self.page.click('button:has-text("Yes, this is my device")')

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
                    button = self.page.locator('button:has-text("Other options")')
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
    async def get_duo_state(self):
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
            if await self.page.locator(f'h1:has-text("{heading}")').is_visible():
                return state

        return "UNKNOWN"
        
    """
    Function for default term year
    (shamlessly stolen from https://github.com/kevincianfarini/pyvt)
    """
    def _default_term_year(self):
        term_months = [1, 6, 7, 9]
        current_year = datetime.today().year
        current_month = datetime.today().month  

        for month in term_months:
            if month > current_month:
                return f"{current_year}{month:02d}"

        return f"{current_year + 1}01"
    
    async def save_html(self, filename="debug"):
            os.makedirs(DEBUG_PATH, exist_ok=True)
    
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            path = os.path.join(DEBUG_PATH, f"{filename}_{timestamp}.html")
    
            html = await self.page.content()
    
            with open(path, "w", encoding="utf-8") as f:
                f.write(html)
    
            print(f"HTML saved to {path}")
    
    async def save_screenshot(self, filename="debug"):
            os.makedirs(DEBUG_PATH, exist_ok=True)
    
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            path = os.path.join(DEBUG_PATH, f"{filename}_{timestamp}.png")
    
            await self.page.screenshot(path=path, full_page=True)
    
            print(f"Screenshot saved to {path}")

class InvalidCookies(Exception):
    def __init__(self, message):            
        # Call the base class constructor with the parameters it needs
        super().__init__(message)
