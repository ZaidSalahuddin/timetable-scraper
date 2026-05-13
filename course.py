from dataclasses import dataclass, field

@dataclass
class Course:
    crn: str = ""
    course: str = "" # Course name, eg CS-2505
    title: str = "" # Course title, eg Intro Computer Organization
    schedule_type: str = ""
    modality: str = ""
    credit_hrs: str = ""
    seatsLeft: int = 0
    capacity: int = 0
    instructor: str = ""
    days: str = ""
    begin: str = ""
    end: str = ""
    location: str = ""
    exam: str = ""
    spotOpened: bool = False # boolean indicating wheather the class went from zero to not zero last time the thing checked
        
    '''
    fix string being like other shit error for some reason
    if capacity is bad, js set it to zero and the timetable manager will catch it
    '''
    def __post_init__(self):
        try:
            self.seatsLeft = int(self.seatsLeft)
        except:
            self.seatsLeft = 0

        try:
            self.capacity = int(self.capacity)
        except:
            self.capacity = 0

    def __eq__(self, other):
        if isinstance(other, Course):
            return self.crn == other.crn
        return False
    
    def isFull(self):
        return self.seatsLeft == 0

    def updateSeats(self, updatedSeats):
        print(f"SEATS FOR {self.crn} ({self.course}) CHANGED FROM {self.seatsLeft} TO {updatedSeats}")
        # quick fix to try and prevent a situation where a stirng somehow ends up in here
        try:
            new_seats = int(updatedSeats)
        except (TypeError, ValueError):
            print(f"Invalid updatedSeats '{updatedSeats}' for {self.crn}, skipping update")
            return 1
        
        # should use the webscraper to get data on the status of the class
        if new_seats > 0 and int(self.seatsLeft) <= 0:
            # if the number of seats increased from zero to not zero, then change the status

            # HOWEVER, I am putting an additional check here because of a bug where it misreads the thing
            # this is assuming that there is no way for the capacity of a class to jump from completly full to completly empty
            # might cause problems but should prolly still be fine overall
            if int(self.capacity) <= new_seats:
                print("UNREASONABLE, cancelling the spot opened thing")
                return 1
            
            print("REASONABLE, spot opend is now true")
            self.spotOpened = True
        self.seatsLeft = updatedSeats
        return 0
        
    """
    converts the thing into a dictionary 
    """
    def toDict(self):
        return {"crn": self.crn,
                "course": self.course,
                "title": self.title,
                "schedule_type": self.schedule_type,
                "modality": self.modality,
                "credit_hrs": self.credit_hrs,
                "seatsLeft": self.seatsLeft,
                "capacity": self.capacity,
                "instructor": self.instructor,
                "days": self.days,
                "begin": self.begin,
                "end": self.end,
                "location": self.location,
                "exam": self.exam,
                "spotOpened": False}