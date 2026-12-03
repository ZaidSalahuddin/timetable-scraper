from dataclasses import dataclass, field
from course import Course

@dataclass
class User:
    username: str
    id: int
    watchlist: [] = field(default_factory=list) # should be a list of tuples, with Course Objects then trhesholds
    notifChannel: bool = True
    notifDM: bool = False
    
    def __eq__(self, target):
        if isinstance(target, User):
            return self.id == target.id
        return False
    
    def add_course(self, target, threshold=1): # what the fuck is a theshhold??
        # i am guessing it is minimum number of seats open to notify user, so set it to 1
        # honestly could be removed probably later i am lazy right now
        if target not in self.watchlist:
            # add it to the list
            listItem = (target, threshold) # create the tuple to add to the list
            self.watchlist.append(listItem)
    
    """
    remove course using the target crn
    """
    def remove_course(self, crn):
        for course in self.watchlist:
            if course.crn == crn:
                self.watchlist.remove(course)
                return course
        return None
    
    """
    converts the object into a dictionary
    """
    def toDict(self):
        return {"username":self.username,
                "id":self.id,
                "watchlist": [course.crn for course in self.watchlist],
                "notifChannel":self.notifChannel,
                "notifDM": self.notifDM}
        

@dataclass
class watchlistItem:
    course: Course
    