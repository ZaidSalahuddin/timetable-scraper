from scraper import Scraper, InvalidCookies
from user import User
from course import Course
import json
import os
from datetime import datetime

DEBUG_PATH = "./debug"

class TimetableManager:
    s = Scraper()
    TERM_YEAR = "202701" #TODO HARDCODED TERM YEAR FIX # s._default_term_year() # change this as needed
    TERM_YEAR_NAME = "Spring 2027" # change this as needed too # TODO make this automatic
    
    def __init__(self):
        self.scraper = Scraper()
        self.users = [] # list of current users
        self.watchlist = [] # list of courses being watched
    
    def main(self):
        # have a loop here that keeps the scraper open, but like loops or smth idk
        # TODO Remove this? I dont think it is needed anymore
        pass
    
    """
    General process that runs every interval
    
    Returns:
        list of people to notify, as well as the class that they are being notified for
    """
    async def refresh_data(self):
        # check if there is even anything to watch
        if len(self.watchlist) <= 0:
            return
        self.clean_data() # clean up information before running scraper
        try:
            await self.scraper.runScraper(self.watchlist, TimetableManager.TERM_YEAR) # run the scraper
            print("scraper run sucess")
        except InvalidCookies as e:
            print("issue running scraper, no data collected")
            raise

        # TODO now parse thru the watchlist, and find out what classes info has changed
        notifyList = []

        for course in self.watchlist:
            # if a spot didnt open then continue
            if course.spotOpened: # MAKE SURE THIS is course.spotOpened NOT if not course.spotopend
                # if it did, add it to a list of people that need to be notified, and what class 
                for user in self.users:
                    if course in user.watchlist:
                        dataTuple = (user.id, user.notifChannel, user.notifDM, course.course, course.title, course.crn)
                        notifyList.append(dataTuple)
                course.spotOpened = False # CHAT GPT BUG FIX; COULD BREAK
        # save the data rq then like idk
        self.save_data()
        return notifyList
    
    """
    function that cleans up any unused course and user objects, to streamline the scraping process
    """
    def clean_data(self):
        print("starting clean up process")
        '''
        print("raw user data __________________________")
        print(self.users)
        print("raw course data __________________________")
        print(self.watchlist)
        print("___________________________________________")
        '''
        
        # makes a list of users that still have classes tracked
        cleanUsers = []
        for user in self.users:
            if len(user.watchlist) > 0:
                print(f"user {user.username} has classes watched, keeping them")
                cleanUsers.append(user)
            else:
                print(f"user {user.username} has classes no classes watched, removing them")
        self.users = cleanUsers

        watched_crns = {c.crn for u in self.users for c in u.watchlist}
        if not watched_crns:
            print("no watched CRNs; clearing watchlist")
            self.watchlist = []
            print("finished cleanup")
            return
        
        # for each course, check if there is a user watching that course
        cleanCourses = []
        for course in self.watchlist:
            print(f"checking course: {course.course}, crn {course.crn}")
            # loop thru all the users
            # if it is in a watchlist, move on
            if course.crn in watched_crns:
                print(f"{course.course} {course.crn} is in someones watchlist, moving to next course")
                cleanCourses.append(course)
            else:
                print(f"{course.course} {course.crn}, not on any list, removing")
            # if it wasnt found in any watch list, remove it

            # this is to fix any issues with capacity
            if course.capacity <= 0:
                print(f"course {course.course} (crn {course.crn}) found with bad capacity, refreshing course")
                tempCRN = course.crn
                print("removing course")
                self.removeCourse(course)
                print("readding course")
                self.add_course(tempCRN)


        self.watchlist = cleanCourses

        print("finished cleanup")
            
    
    # User commands
    """
    checks if there is a user with the ID in the user list
    
    Returns:
        the user, if found, None if no user exists
    """
    def contains_user(self, id):
        for user in self.users:
            if user.id == int(id):
                return user
        return None
    
    """
    Adds a new user to the list using the username and id
    """
    def new_user(self, username, id):
        newUser = User(username=username, id=id)
        self.users.append(newUser)
    
    """
     checks if there is a course with the crn
    
    Returns:
        the course, if found, None if no course exists
    """
    def contains_course(self, crn):
        for course in self.watchlist:
            if course.crn == crn:
                return course
        return None
    
    """
    add the course to the watchlist using CRN
    
    Returns:
        the course object it just created, if it did. None if it didnt
    """
    async def add_course(self, crn):
        print(f"searching for course crn {crn} to add")
        course = await self.scraper.findCourse(crn) # TODO add error exception handling hree
        if course:
            print(f"course crn {crn} found, adding to list with data")
            print(course.toDict())
            self.watchlist.append(course)
            return course
        
        print(f"course crn {crn} not found, cannot add")
        return None
              
    def removeCourse(self, course):
        print(f"searching for {course.course} {course.title} crn {course.crn} to remove")
        if course in self.watchlist:
            print(f"course {course.course} {course.title} crn {course.crn} found, removing...")
            self.watchlist.remove(course)
            return True
        print(f"course {course.course} {course.title} crn {course.crn} not found found")
        return False
    
    """
    creates a file to save users previous data, in case the bot shuts down
    """
    def save_data(self):
        print("\n saving timetable data...")
        # save the users data
        userData = [user.toDict() for user in self.users]
        # save the course data
        courseData = [course.toDict() for course in self.watchlist]
        data = {"users" : userData,
                "courses" : courseData}
           
        with open("timetableData.json", "w") as f:
            json.dump(data, f, indent=4)
            
    """
    reads the previously saved data, and creates users/timetables based on that
    """
    def read_data(self):
        # check if the file exists
        try:
            with open("timetableData.json", "r") as f:
                data = json.load(f)
            
            for course in data["courses"]:
                self.watchlist.append(Course(**course))
            
            course_map = {course.crn: course for course in self.watchlist}

            self.users = []
            for user_data in data.get("users", []):
                # pull out the list of saved CRNs
                crn_list = user_data.pop("watchlist", [])
                user = User(**user_data)

                # attach the actual Course objects
                for crn in crn_list:
                    course = course_map.get(crn)
                    if course:
                        user.watchlist.append(course)
                    else:
                        print(f"Course with CRN {crn} not found for user {user.id}")

                self.users.append(user)
        except:
            print("no save file found")
            
    """
    returns a data dump, basically just return how the json would look like
    """
    def dump(self):
        print("\n retriving timetable data for dump...")
        # save the users data
        userData = [user.toDict() for user in self.users]
        # save the course data
        courseData = [course.toDict() for course in self.watchlist]
        data = {"users" : userData,
                "courses" : courseData}
        
        return data
    
    async def save_html(self, filename="debug"):
        os.makedirs(DEBUG_PATH, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(DEBUG_PATH, f"{filename}_{timestamp}.html")

        html = await self.scraper.page.content()

        with open(path, "w", encoding="utf-8") as f:
            f.write(html)

        print(f"HTML saved to {path}")


    async def save_screenshot(self, filename="debug"):
        os.makedirs(DEBUG_PATH, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = os.path.join(DEBUG_PATH, f"{filename}_{timestamp}.png")

        await self.scraper.page.screenshot(path=path, full_page=True)

        print(f"Screenshot saved to {path}")