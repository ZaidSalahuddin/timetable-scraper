from dataclasses import dataclass, field


@dataclass
class User:
    username: str
    id: int
    watchlist: [] = field(default_factory=list) # should be a list of Course Objects
    notifChannel: bool = True
    notifDM: bool = False
    
    def __eq__(self, target):
        if isinstance(target, User):
            return self.id == target.id
        return False
    
    def addCourse(self, target):
        if target not in self.watchlist:
            # add it to the list
            self.watchlist.append(target)
    
    """
    remove course using the target crn
    """
    def removeCourse(self, crn):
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