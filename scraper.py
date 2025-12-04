import os
from dotenv import load_dotenv
from datetime import datetime
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from course import Course

class Scraper:
    def __init__(self):
        self.page = None
        self.browser = None
    
    # TIMETABLE NAVIGATION FUNCTIONS
    
    # need a function to find a course in the first place
    # this one should take extra parameters
    """
    Finds and creates a course with the given crn number, assumed to be valid
    """
    async def findCourse(self, crn):
        async with async_playwright() as p:
            # bottom lines have been replaced by a function and a loop?
            #browser = await p.chromium.launch(headless=True, slow_mo=50)
            #context = await browser.new_context(storage_state=os.getenv("LOGIN_STATE")) # load up the logged in state
            #self.page = await context.new_page()
            #await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
            counter = 0
            while(counter < 3):
                await self.setUpBrowser(counter, p)
                print("preparing to resolve login")
                try:
                    await self.resolveLogin() # make sure we are on the timetable
                    break # we are done
                except InvalidCookies as e:
                    if (counter < 2):
                        print(f"login failed on attempt {counter}")
                        counter += 1
                    else:
                        await self.browser.close()
                    raise
            
            # finds the course details
            await self.submitClassForm(crn, "202601") # TODO MAKE THE TERM YEAR AN ENV VARIABLE
            data = await self.extractClassInfo()
            # get the class info from said page, then idk
            
            # if no class was found then damn

            #if data["crn"] == None:
            #    return None
            print("HEEEEEEEEEEEERRRRRE IS THE DAATAAAA_________________________________")
            print(data)
            newCourse = Course(*data)
            print(newCourse)
            
            # TODO Make sure this works
            # WE ARE TRYING THIS INSTEAD
            # if the new course type is none then we return none as that
            # instead of validating the dictionary
            
            # await page.screenshot(path="test.png")
            
            await self.browser.close()
            
            return newCourse
    
    """
    Runs the scraper on the given list of Courses, as well as updating the seats left in those courses
    """
    async def runScraper(self, courseList, termyear="202601"):
        async with async_playwright() as p:
            
            # bottom lines have been replaced by a function and a loop?
            #browser = await p.chromium.launch(headless=True, slow_mo=50)
            #context = await browser.new_context(storage_state=os.getenv("LOGIN_STATE")) # load up the logged in state
            #self.page = await context.new_page()
            #await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
            counter = 0
            while(counter < 3):
                await self.setUpBrowser(counter, p)
                print("preparing to resolve login")
                try:
                    await self.resolveLogin() # make sure we are on the timetable
                    break # we are done
                except InvalidCookies as e:
                    if (counter < 2):
                        print(f"login failed on attempt {counter}")
                        counter += 1
                    else:
                        await self.browser.close()
                    raise
            
            # for loop that loops thru the list of classes that need to be updated
            for course in courseList:
                await self.submitClassForm(course.crn, termyear)
                data = await self.extractClassInfo()
                if data[0] == None: # this might not be needed but in the off chance like something doesnt work out
                    continue
                course.updateSeats(int(data[6]))
                # get the class info from said page, then idk
            
            # await page.screenshot(path="test.png")
            
            await self.browser.close()

    """
    another helper function to help make remote refreshing of cookies possible
    login state: 0 for normal local file path, 1 for backup onedrive path, 2 for pass
    p: just the playwright object, it kinda needs this i think i forgot 
    """
    async def setUpBrowser(self, loginState, p):
        print("setting up browser")
        if (loginState >= 2):
            print("tried both main and backup, both invalid need refresh")
            return
        
        print(f"using loginstate {loginState}")
        loginPath = os.getenv("LOGIN_STATE")
        if (loginState == 1):
            loginPath = os.getenv("BACKUP_LOGIN_STATE")
        
        self.browser = await p.chromium.launch(headless=True, slow_mo=50)
        context = await self.browser.new_context(storage_state=loginPath) # load up the logged in state
        self.page = await context.new_page()
        await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
        return

    """
    Helper function to resolve the instances where hokie spa tells you to return to login page
    """
    async def resolveLogin(self):
        tryCounter = 0
        # NEED AN EXTRA CHECK HERE TO ENSURE THAT IT IS ON THE TIMETABLE PAGE
        while not await self.headerContains("Virginia Tech Timetable of Classes"):
            if await self.headerContains("User Logout"): # checks if it is on the logout screen
                # wait for anchor to exist, then hit it
                await self.page.wait_for_selector('text=Return to Login', timeout=5000) 
                await self.page.click('text=Return to Login')
                await self.page.wait_for_load_state("load")
                # check if we are on the hokie spa main page
            elif await self.headerContains("Virginia Tech Information System"):
                # wait for anchor to exist, then hit the timetable button
                await self.page.wait_for_selector('text=Timetable of Classes', timeout=5000)
                await self.page.click('text=Timetable of Classes')
            elif await self.headerContains("Login to Virginia Tech"):
                # wait for anchor to exist, then hit the timetable button
                print("Cookie invalid; need to log back in")
                raise InvalidCookies("Cookies Invalid, please refresh the login state")
            else:
                print("Error: Not on the Log-out Page OR the hokie spa main page. not built for ts acc finna crash out")
                tryCounter += 1
                if tryCounter%100 == 0:
                    print("too many tries, refreshing page _______________________________________")
                    await self.page.goto("https://banweb.banner.vt.edu/ssb/prod/HZSKVTSC.P_ProcRequest")
                    await self.page.wait_for_load_state("load")
        # end of check
        
    """
    small helper function to check the headers for text
    """
    async def headerContains(self, target):
        try:
            for tag in ["h1", "h2"]:
                headers = await self.page.query_selector_all(tag)
                for header in headers:
                    text = await header.text_content()
                    if text and target.lower() in text.lower():
                        return True
        except Exception as e:        
            print(f"[headerContains] skipped due to Exception: {e}")    
        return False

    """
    Inputs the form data to get to a specific class on the page
    
    Args:
        page (playwright.async_api.Page): The Playwright page instance.
        crn (str): string of the class crn
        termYear (str): The term year of the class, 

    Returns:
    """
    async def submitClassForm(self, crn, termYear=None):
        # fill in the options
        # Validate term year data, then input the term year data
        if termYear == None:
            termYear = self._default_term_year()
        
        await self.page.select_option('select[name="TERMYEAR"]', termYear) # termyear
        
        # validate the crn, then input the crn data
        if len(crn) != 5: # not sure if i need to validate since i control the data but ehh
            return # also might need to check for cases where its letters being inputted, if i am going to validate
        
        await self.page.fill('input[name="crn"]', crn) # crn
        
        # TODO NEED A WAY TO TRACK ONLINE CLASSES AS WELL
        
        # submit the form data, then extract the class data from it
        await self.page.click('input[name="BTN_PRESSED"][value="FIND class sections"]') # submit the form
        
        html = await self.page.content()
        data = await self.extractClassInfo()
        return data

    """
    Extracts the class info from the HTML page
    
    Returns:
        Class values as a tuple
    """
    async def extractClassInfo(self):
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
    Function for default term year
    (shamlessly stolen from https://github.com/kevincianfarini/pyvt)
    """
    def _default_term_year(self):
        term_months = [1, 6, 7, 9]  # Spring, Summer I, Summer II, Fall
        current_year = datetime.today().year
        current_month = datetime.today().month
        term_month = max(key for key in term_months if key <= current_month)
        return '%d%s' % (current_year, str(term_month).zfill(2))
    

class InvalidCookies(Exception):
    def __init__(self, message):            
        # Call the base class constructor with the parameters it needs
        super().__init__(message)
