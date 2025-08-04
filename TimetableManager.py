from scraper import Scraper
from user import User
from course import Course
import json

class TimetableManager:
    TERM_YEAR = "202509" # change this as needed
    TERM_YEAR_NAME = "Fall 2025" # change this as needed too
    
    def __init__(self):
        self.scraper = Scraper()
        self.users = [] # list of current users
        self.watchlist = [] # list of courses being watched
    
    def main(self):
        # have a loop here that keeps the scraper open, but like loops or smth idk
        pass
    
    """
    General process that runs every interval
    
    Returns:
        list of people to notify, as well as the class that they are being notified for
    """
    async def refreshData(self):
        # check if there is even anything to watch
        if len(self.watchlist) <= 0:
            return
        self.cleanUpData() # clean up information before running scraper
        await self.scraper.runScraper(self.watchlist, TimetableManager.TERM_YEAR) # run the scraper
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
        self.saveData()
        return notifyList
    
    """
    function that cleans up any unused course and user objects, to streamline the scraping process
    """
    def cleanUpData(self):
        for user in self.users:
            if len(user.watchlist) <= 0:
                self.users.remove(user)
        # for each course, check if there is a user watching that course
        for course in self.watchlist:
            # loop thru all the users
            for user in self.users:
                # if it is in a watchlist, move on
                if course in user.watchlist:
                    break
            else:
                self.watchlist.remove(course)
            # if it wasnt found in any watch list, remove it
            
    
    # User commands
    """
    checks if there is a user with the ID in the user list
    
    Returns:
        the user, if found, None if no user exists
    """
    def containsUser(self, id):
        for user in self.users:
            if user.id == int(id):
                return user
        return None
    
    """
    Adds a new user to the list using the username and id
    """
    def newUser(self, username, id):
        newUser = User(username=username, id=id)
        self.users.append(newUser)
    
    """
     checks if there is a course with the crn
    
    Returns:
        the course, if found, None if no course exists
    """
    def containsCourse(self, crn):
        for course in self.watchlist:
            if course.crn == crn:
                return course
        return None
    
    """
    add the course to the watchlist using CRN
    
    Returns:
        the course object it just created, if it did. None if it didnt
    """
    async def addCourse(self, crn):
        course = await self.scraper.findCourse(crn)
        if course:
            self.watchlist.append(course)
            return course

        return None
              
    def removeCourse(self, course):
        if course in self.watchlist:
            self.watchlist.remove(course)
            return True
        return False
    
    """
    creates a file to save users previous data, in case the bot shuts down
    """
    def saveData(self):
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
    def readData(self):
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