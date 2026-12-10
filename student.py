# Target class to store the target data
class Target:
    def __init__(self, concept, rubrics_group, target_text, full_score,match_result, comments,timestamp=None):
        self.concept = concept
        self.rubrics_group = rubrics_group
        self.target_text = target_text
        self.full_score = full_score
        self.match_result = match_result # 0, 0.5, 1 present as not matched, partially matched, fully matched
        self.timestamp = timestamp
        self.comments = comments

    def calculate_score(self):
        """
        Calculates and returns the score of the target.
        """
        if isinstance(self.full_score, (int, float)) and isinstance(self.match_result, (int, float)):
            return self.full_score * self.match_result
        return "X"

    def __str__(self):
        return f"Concept: {self.concept}, Target Text: {self.target_text}, Score: {self.score}, Match Result: {self.match_result}, Timestamp: {self.timestamp}, Comments: {self.comments}"

# Create a class to store the student objects
class Student:
    def __init__(self, student_id=None,student_name=None, video_total_length=0, targets=None,video_path=None):
        self.student_id = student_id
        self.student_name = student_name
        self.video_total_length = video_total_length
        self.targets = targets if targets is not None else []
        self.video_path = video_path

    def add_target(self, target):
        """
        Adds a new target and score to the targets list.
        """
        self.targets.append(target)

    def calculate_total_marks(self):
        """
        Calculates and returns the total marks of targets.
        """
        if not self.targets:
            return 0
        total_score = 0
        for target in self.targets:
            total_score += target.calculate_score()
        return total_score

    def __str__(self):
        return f"Student ID: {self.student_id}, Student Name: {self.student_name}, Video Total Length: {self.video_total_length}, Total Marks: {self.calculate_total_marks}, Targets: {self.targets}"

