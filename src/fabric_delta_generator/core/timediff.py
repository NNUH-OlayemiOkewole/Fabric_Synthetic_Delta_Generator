import pandas as pd
import datetime
import random


"""Class to define to generate random time for our inserts and updates"""

class Timediff:
    def __init__(self, start_time, min_seconds=10, max_seconds=2400):
        self.start_time = pd.to_datetime(start_time)
        self.time_list = []
        self.current_time = self.start_time
        self.min_seconds = min_seconds
        self.max_seconds = max_seconds

    def random_time_interval(self):
        return datetime.timedelta(seconds=random.randint(self.min_seconds, self.max_seconds))

    def generate_time_list(self, num_entries):
        while len(self.time_list) < num_entries:
            timeinstance = datetime.datetime.now()

            if self.current_time < timeinstance:
                self.time_list.append(self.current_time)
                self.current_time += self.random_time_interval()
            else:
                # If current_time exceeds the current datetime, adjust it to be just before now
                self.current_time = datetime.datetime.now() - datetime.timedelta(seconds=1)
                self.time_list.append(self.current_time)

        return self.time_list