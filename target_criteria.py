# This file contains the object which is used to store the data from the keyword file.
class TargetCriteria:
    def __init__(self, concept, rubrics_group, target_text, full_match_pattern, partial_match_pattern, is_regrex, mark,comment_no_found='', comment_full_match='', comment_partial_match=''):
        self.concept = concept
        self.rubrics_group = rubrics_group
        self.target_text = target_text
        self.full_match_pattern = full_match_pattern
        self.partial_match_pattern = partial_match_pattern
        self.is_regrex = is_regrex
        self.mark = mark
        self.comment_no_found = comment_no_found
        self.comment_full_match = comment_full_match
        self.comment_partial_match = comment_partial_match

